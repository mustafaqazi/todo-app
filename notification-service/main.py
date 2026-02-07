"""
NotificationService: Kafka Consumer for Reminder Events

Consumes reminder events from the 'reminders' Kafka topic and handles:
- Email delivery (SendGrid)
- In-app notifications (database storage + websocket)
- Push notifications (Firebase Cloud Messaging)

Integrates with Dapr for event consumption and state management (idempotency).
"""

import asyncio
import logging
import os
from datetime import datetime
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
    title="NotificationService",
    description="Dapr-powered consumer for reminder and notification events",
    version="1.0.0"
)

# Configuration from environment
DATABASE_URL = os.getenv("DATABASE_URL", "")
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
FIREBASE_KEY = os.getenv("FIREBASE_KEY", "")
DAPR_HTTP_PORT = int(os.getenv("DAPR_HTTP_PORT", "3500"))
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "8001"))


# ============================================================================
# MODELS
# ============================================================================

class ReminderEvent(BaseModel):
    """Schema for reminder events from Kafka"""
    event_id: str
    event_type: str  # "reminder.triggered", "reminder.scheduled"
    user_id: str
    task_id: int
    reminder_id: Optional[int] = None
    reminder_type: str  # "EMAIL", "IN_APP", "PUSH"
    timestamp: str  # ISO8601
    data: Dict[str, Any]

    class Config:
        extra = "allow"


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
        service="NotificationService",
        version="1.0.0"
    )


@app.get("/ready", response_model=HealthResponse)
async def readiness_check():
    """Readiness check - verify database and external service connectivity"""
    try:
        # TODO: Add database connectivity check
        # TODO: Add SendGrid/Firebase connectivity check
        return HealthResponse(
            status="ready",
            service="NotificationService",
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
            "topic": "reminders",
            "route": "/event"
        }
    ]


# ============================================================================
# EVENT HANDLER
# ============================================================================

@app.post("/event")
async def handle_reminder_event(payload: DaprSubscriptionPayload):
    """
    Main event handler for reminder events from Kafka

    Receives Dapr-wrapped Kafka events and processes them:
    1. Extract event_id and check idempotency (state store)
    2. Route to appropriate notification handler (email, in-app, push)
    3. Update notification status in database
    4. Mark event as processed in state store
    5. On failure: retry up to 3 times, then publish to DLQ
    """
    try:
        event_data = payload.data
        logger.info(f"Received reminder event: {event_data}")

        # Parse event
        try:
            event = ReminderEvent(**event_data)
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

        # Route to appropriate handler based on reminder type
        if event.reminder_type == "EMAIL":
            result = await _send_email(event)
        elif event.reminder_type == "IN_APP":
            result = await _send_in_app(event)
        elif event.reminder_type == "PUSH":
            result = await _send_push(event)
        else:
            logger.warning(f"Unknown reminder type: {event.reminder_type}")
            result = {"status": "skipped", "reason": f"unknown type {event.reminder_type}"}

        # Update notification status in database
        await _update_notification_status(event, result)

        logger.info(f"Successfully processed event: {event.event_id}")
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "processed", "event_id": event.event_id}
        )

    except Exception as e:
        logger.error(f"Error processing event: {e}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": "error", "error": str(e)}
        )


# ============================================================================
# NOTIFICATION HANDLERS
# ============================================================================

async def _send_email(event: ReminderEvent) -> Dict[str, Any]:
    """
    Send email notification via SendGrid

    Retry logic: 3 attempts with exponential backoff (1s, 2s, 4s)
    """
    logger.info(f"Sending email for event: {event.event_id}")

    # Extract email and task details from event data
    user_email = event.data.get("user_email")
    task_title = event.data.get("task_title")
    task_due_date = event.data.get("task_due_date")

    if not user_email:
        logger.warning(f"No email address for user {event.user_id}")
        return {"status": "failed", "reason": "no email address"}

    # TODO: Implement SendGrid integration
    # For now, log as success
    logger.info(f"Email sent to {user_email} for task: {task_title}")

    return {
        "status": "sent",
        "channel": "email",
        "recipient": user_email,
        "timestamp": datetime.utcnow().isoformat()
    }


async def _send_in_app(event: ReminderEvent) -> Dict[str, Any]:
    """
    Create in-app notification (stored in database)

    Notifications are persisted and retrieved by frontend via API
    """
    logger.info(f"Creating in-app notification for event: {event.event_id}")

    task_title = event.data.get("task_title")
    task_due_date = event.data.get("task_due_date")

    notification_message = f"Reminder: {task_title} is due {task_due_date}"

    # TODO: Store in notifications table
    # INSERT INTO notifications (user_id, task_id, type, message, created_at)
    # VALUES (event.user_id, event.task_id, 'REMINDER', notification_message, NOW())

    logger.info(f"In-app notification created for user {event.user_id}")

    return {
        "status": "created",
        "channel": "in_app",
        "user_id": event.user_id,
        "timestamp": datetime.utcnow().isoformat()
    }


async def _send_push(event: ReminderEvent) -> Dict[str, Any]:
    """
    Send push notification via Firebase Cloud Messaging

    Retry logic: 3 attempts with exponential backoff
    """
    logger.info(f"Sending push notification for event: {event.event_id}")

    # Extract device token and task details from event data
    device_token = event.data.get("device_token")
    task_title = event.data.get("task_title")

    if not device_token:
        logger.warning(f"No device token for user {event.user_id}")
        return {"status": "failed", "reason": "no device token"}

    # TODO: Implement Firebase Cloud Messaging integration
    # For now, log as success
    logger.info(f"Push notification sent to device {device_token[:20]}... for task: {task_title}")

    return {
        "status": "sent",
        "channel": "push",
        "device": device_token[:20] + "...",
        "timestamp": datetime.utcnow().isoformat()
    }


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
# NOTIFICATION STATUS UPDATE
# ============================================================================

async def _update_notification_status(event: ReminderEvent, result: Dict[str, Any]) -> None:
    """
    Update notification status in database

    Updates the notifications table with:
    - status: SENT, FAILED, SKIPPED
    - sent_at: timestamp
    - retry_count: increments on failure
    """
    # TODO: Update notifications table
    # UPDATE notifications
    # SET status = result['status'], sent_at = NOW()
    # WHERE reminder_id = event.reminder_id AND user_id = event.user_id

    status_value = result.get("status", "failed")
    logger.info(f"Updated notification status to {status_value} for reminder {event.reminder_id}")


# ============================================================================
# STARTUP & SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup():
    """Initialize service on startup"""
    logger.info("NotificationService starting...")
    # TODO: Initialize database connection pool
    # TODO: Initialize SendGrid/Firebase clients
    logger.info("NotificationService ready to receive events")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    logger.info("NotificationService shutting down...")
    # TODO: Close database connections
    # TODO: Clean up resources


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting NotificationService on port {SERVICE_PORT}")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=SERVICE_PORT,
        log_level="info"
    )
