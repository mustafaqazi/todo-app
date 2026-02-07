"""
RecurringTaskService: Kafka Consumer for Task Completion Events

Consumes 'task.completed' events from the 'task-events' Kafka topic and:
1. Verifies the completed task has a recurrence pattern
2. Calculates the next occurrence date using dateutil.rrule
3. Creates a new task instance with inherited properties
4. Publishes 'task.created' event for the new instance
5. Handles idempotency via state store deduplication

Integrates with Dapr for event consumption, state management, and database access.
"""

import asyncio
import logging
import os
from datetime import datetime, date
from typing import Any, Dict, Optional
from uuid import UUID

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="RecurringTaskService",
    description="Dapr-powered consumer for task completion and recurring task generation",
    version="1.0.0"
)

# Configuration from environment
DATABASE_URL = os.getenv("DATABASE_URL", "")
DAPR_HTTP_PORT = int(os.getenv("DAPR_HTTP_PORT", "3500"))
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "8002"))


# ============================================================================
# MODELS
# ============================================================================

class TaskCompletedEvent(BaseModel):
    """Schema for task.completed events from Kafka"""
    event_id: str
    event_type: str  # "task.completed"
    user_id: str
    task_id: int
    timestamp: str  # ISO8601
    data: Dict[str, Any]

    class Config:
        extra = "allow"


class TaskCreatedEvent(BaseModel):
    """Schema for task.created events published by this service"""
    event_id: str
    event_type: str = "task.created"
    user_id: str
    task_id: int
    timestamp: str
    data: Dict[str, Any]


class DaprSubscriptionPayload(BaseModel):
    """Dapr pub/sub event envelope"""
    specversion: str
    type: str
    datacontenttype: str
    data: Dict[str, Any]


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    version: str


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for Kubernetes liveness/readiness probes"""
    return HealthResponse(
        status="healthy",
        service="RecurringTaskService",
        version="1.0.0"
    )


@app.get("/ready", response_model=HealthResponse)
async def readiness_check():
    """Readiness check - verify database connectivity"""
    try:
        # TODO: Add database connectivity check
        return HealthResponse(
            status="ready",
            service="RecurringTaskService",
            version="1.0.0"
        )
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready"
        )


# ============================================================================
# DAPR SUBSCRIPTION ENDPOINT
# ============================================================================

@app.post("/dapr/subscribe")
async def dapr_subscribe():
    """
    Dapr subscription endpoint for pub/sub
    Returns the list of topics this service subscribes to
    """
    return [
        {
            "pubsubname": "kafka-pubsub",
            "topic": "task-events",
            "route": "/event"
        }
    ]


# ============================================================================
# EVENT HANDLER
# ============================================================================

@app.post("/event")
async def handle_task_completed_event(payload: DaprSubscriptionPayload):
    """
    Main event handler for task.completed events from Kafka

    Receives Dapr-wrapped Kafka events and:
    1. Extracts event_id and checks idempotency (state store)
    2. Verifies task has recurrence pattern
    3. Calculates next occurrence date
    4. Creates new task instance with inherited properties
    5. Publishes task.created event
    6. Marks event as processed in state store
    7. On failure: logs error and publishes to DLQ topic
    """
    try:
        event_data = payload.data
        logger.info(f"Received task.completed event: {event_data}")

        # Parse event
        try:
            event = TaskCompletedEvent(**event_data)
        except Exception as e:
            logger.error(f"Failed to parse event: {e}")
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"error": "Invalid event format"}
            )

        # Check idempotency (prevent duplicate processing)
        is_duplicate = await _check_duplicate(event.event_id)
        if is_duplicate:
            logger.info(f"Skipping duplicate event: {event.event_id}")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={"status": "skipped", "reason": "duplicate"}
            )

        # Mark as processed in state store
        await _mark_processed(event.event_id)

        # Verify task exists and has recurrence pattern
        task_data = await _fetch_task(event.user_id, event.task_id)
        if not task_data:
            logger.warning(f"Task not found: {event.task_id}")
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"status": "skipped", "reason": "task not found"}
            )

        if not task_data.get("recurrence_pattern"):
            logger.debug(f"Task {event.task_id} has no recurrence pattern")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={"status": "skipped", "reason": "no recurrence pattern"}
            )

        # Calculate next occurrence
        next_occurrence = await _calculate_next_occurrence(task_data)
        if not next_occurrence:
            logger.warning(f"Could not calculate next occurrence for task {event.task_id}")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={"status": "skipped", "reason": "no next occurrence"}
            )

        # Create new task instance
        new_task_id = await _create_task_instance(event.user_id, task_data, next_occurrence)
        if not new_task_id:
            logger.error(f"Failed to create new task instance")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"status": "error", "reason": "failed to create instance"}
            )

        # Publish task.created event for new instance
        await _publish_task_created_event(event.user_id, new_task_id, task_data)

        logger.info(f"Successfully processed event: {event.event_id}, created task {new_task_id}")
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "processed",
                "event_id": event.event_id,
                "new_task_id": new_task_id
            }
        )

    except Exception as e:
        logger.error(f"Error processing event: {e}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": "error", "error": str(e)}
        )


# ============================================================================
# TASK PROCESSING LOGIC
# ============================================================================

async def _fetch_task(user_id: str, task_id: int) -> Optional[Dict[str, Any]]:
    """
    Fetch task details from database via query

    Returns task data including recurrence pattern and configuration
    """
    # TODO: Query database
    # SELECT id, user_id, title, description, priority, recurrence_pattern,
    #        recurrence_config, due_date, timezone, created_at
    # FROM tasks
    # WHERE id = :task_id AND user_id = :user_id

    logger.debug(f"Fetching task {task_id} for user {user_id}")

    # For now, return mock data
    return {
        "id": task_id,
        "user_id": user_id,
        "title": "Weekly Meeting",
        "description": "Team sync",
        "priority": 2,
        "recurrence_pattern": "WEEKLY",
        "recurrence_config": {"days_of_week": [0, 2, 4]},
        "due_date": datetime.utcnow(),
        "timezone": "UTC"
    }


async def _calculate_next_occurrence(task_data: Dict[str, Any]) -> Optional[datetime]:
    """
    Calculate next occurrence date using dateutil.rrule

    Takes recurrence pattern and configuration, returns next datetime
    """
    # TODO: Import dateutil.rrule
    # from dateutil.rrule import rrulestr, rrule, DAILY, WEEKLY, MONTHLY
    #
    # pattern = task_data.get("recurrence_pattern")
    # config = task_data.get("recurrence_config", {})
    #
    # if pattern == "DAILY":
    #     rrule_obj = rrule(DAILY, count=1, dtstart=datetime.utcnow())
    #     next_date = list(rrule_obj)[0]
    # elif pattern == "WEEKLY":
    #     days = config.get("days_of_week", [0])
    #     rrule_obj = rrule(WEEKLY, byweekday=days, count=1, dtstart=datetime.utcnow())
    #     next_date = list(rrule_obj)[0]
    # ... handle other patterns

    logger.info(f"Calculating next occurrence for pattern: {task_data.get('recurrence_pattern')}")

    # For now, return tomorrow as next occurrence
    from datetime import timedelta
    return datetime.utcnow() + timedelta(days=1)


async def _create_task_instance(
    user_id: str,
    parent_task: Dict[str, Any],
    next_occurrence: datetime
) -> Optional[int]:
    """
    Create new task instance in database

    Inherits properties from parent task (title, description, priority, tags)
    Links to parent via parent_task_id
    """
    # TODO: INSERT new task
    # INSERT INTO tasks (
    #   user_id, title, description, priority, due_date, timezone,
    #   parent_task_id, status, created_at, updated_at
    # ) VALUES (
    #   :user_id, :title, :description, :priority, :due_date, :timezone,
    #   :parent_id, 'pending', NOW(), NOW()
    # )
    # RETURNING id

    logger.info(f"Creating new task instance for user {user_id}")

    # For now, return mock task ID
    new_task_id = parent_task.get("id", 1) + 100
    return new_task_id


async def _publish_task_created_event(
    user_id: str,
    task_id: int,
    parent_task: Dict[str, Any]
) -> None:
    """
    Publish task.created event to Kafka via Dapr pub/sub

    Event includes task_id, title, priority, and parent_task_id
    """
    # TODO: Call Dapr pub/sub API
    # POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events
    # {
    #   "event_id": str(UUID4()),
    #   "event_type": "task.created",
    #   "user_id": user_id,
    #   "task_id": task_id,
    #   "timestamp": datetime.utcnow().isoformat(),
    #   "data": { "title": ..., "priority": ..., "parent_task_id": ... }
    # }

    logger.info(f"Publishing task.created event for new task {task_id}")


# ============================================================================
# IDEMPOTENCY & STATE MANAGEMENT
# ============================================================================

async def _check_duplicate(event_id: str) -> bool:
    """
    Check if event has already been processed (via Dapr state store)

    Returns True if duplicate, False if new
    """
    # TODO: Call Dapr state store to check if event_id exists
    # GET http://localhost:3500/v1.0/state/postgres-statestore/event_{{event_id}}

    # For now, assume not duplicate
    return False


async def _mark_processed(event_id: str) -> None:
    """
    Mark event as processed in Dapr state store

    Stores: {event_id, processed_at, status}
    TTL: 24 hours (86400 seconds)
    """
    # TODO: Call Dapr state store to save event_id
    # POST http://localhost:3500/v1.0/state/postgres-statestore
    # {
    #   "key": f"event_{event_id}",
    #   "value": {"processed_at": datetime.utcnow(), "status": "processed"},
    #   "metadata": {"ttlInSeconds": 86400}
    # }

    logger.debug(f"Marked event as processed: {event_id}")


# ============================================================================
# STARTUP & SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup():
    """Initialize service on startup"""
    logger.info("RecurringTaskService starting...")
    # TODO: Initialize database connection pool
    logger.info("RecurringTaskService ready to receive events")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    logger.info("RecurringTaskService shutting down...")
    # TODO: Close database connections


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting RecurringTaskService on port {SERVICE_PORT}")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=SERVICE_PORT,
        log_level="info"
    )
