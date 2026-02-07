# 🔄 AGENT 3: KAFKA AGENT
## Integrate Kafka & Create Consumer Services (2-3 days)

---

# COPY-PASTE PROMPT FOR CLAUDE CODE

```
You are the KAFKA AGENT. Your job is to integrate Kafka event streaming 
into the Chat API and create specialized consumer services that process events.

CRITICAL INSTRUCTIONS:
======================
1. Generate COMPLETE, production-ready code
2. All services must have error handling
3. All services must have logging
4. All Kubernetes manifests must be valid YAML
5. All code must be tested and deployable
6. Use Dapr Pub/Sub abstraction (HTTP API, not Kafka client)

CONTEXT:
- Chat API from FEATURES AGENT is ready
- Neon PostgreSQL DB available
- Kafka cluster will be deployed via Strimzi
- All services run in Kubernetes with Dapr sidecars
- Using FastAPI for all services
- Using httpx for HTTP calls to Dapr
- Using SQLAlchemy for database access

================================================================================
TASK 1: UPDATE CHAT API - ADD EVENT PUBLISHING
================================================================================

Modify file: chat-api/main.py

Add these imports at top:
```python
from chat_api.kafka_publisher import KafkaPublisher
import os

# Initialize Kafka publisher
kafka_publisher = KafkaPublisher(
    dapr_host=os.getenv('DAPR_HOST', 'http://localhost:3500')
)
```

After task creation endpoint, add event publishing:

```python
@app.post("/api/chat")
async def chat(message: str, user_id: str):
    """
    Handle chat commands to create/manage tasks.
    Publishes events to Kafka for downstream processing.
    """
    
    # Parse message and create task using Chat API logic
    task = await create_task_from_message(message, user_id)
    
    logger.info(f"Created task {task['id']} for user {user_id}")
    
    # PUBLISH TASK CREATED EVENT
    try:
        await kafka_publisher.publish_task_event(
            event_type='task_created',
            task_id=task['id'],
            task_data=task,
            user_id=user_id
        )
        logger.info(f"Published task_created event for task {task['id']}")
    except Exception as e:
        logger.error(f"Failed to publish event: {e}")
        # Don't fail the request if event publishing fails
        # Task is created, event will be retried
    
    # IF TASK HAS DUE DATE, PUBLISH REMINDER EVENT
    if task.get('due_at'):
        try:
            from datetime import datetime, timedelta
            
            due_at = datetime.fromisoformat(task['due_at'].replace('Z', '+00:00'))
            remind_at = due_at - timedelta(hours=1)  # 1 hour before
            
            await kafka_publisher.publish_reminder(
                task_id=task['id'],
                title=task['title'],
                due_at=due_at,
                remind_at=remind_at,
                user_id=user_id,
                channels=['email', 'push', 'in_app']
            )
            logger.info(f"Published reminder event for task {task['id']}")
        except Exception as e:
            logger.error(f"Failed to publish reminder: {e}")
    
    return {
        "status": "success",
        "task": task,
        "message": f"Task '{task['title']}' created successfully"
    }
```

Add task completion endpoint with event publishing:

```python
@app.post("/api/tasks/{task_id}/complete")
async def complete_task(task_id: int, user_id: str):
    """
    Mark task as completed.
    Publishes event for recurring task generation.
    """
    
    # Get task details before updating
    task = await db.tasks.get(task_id)
    
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Mark as completed
    updated_task = await db.tasks.update(task_id, {
        'status': 'completed',
        'completed_at': datetime.utcnow()
    })
    
    logger.info(f"Completed task {task_id}")
    
    # PUBLISH TASK COMPLETED EVENT
    try:
        await kafka_publisher.publish_task_event(
            event_type='task_completed',
            task_id=task_id,
            task_data=updated_task.dict(),
            user_id=user_id,
            changes={'status': 'completed', 'completed_at': datetime.utcnow().isoformat()}
        )
        logger.info(f"Published task_completed event for task {task_id}")
    except Exception as e:
        logger.error(f"Failed to publish completion event: {e}")
    
    return {
        "status": "completed",
        "task_id": task_id,
        "message": f"Task completed successfully"
    }
```

Add task update endpoint with event publishing:

```python
@app.patch("/api/tasks/{task_id}")
async def update_task(task_id: int, updates: dict, user_id: str):
    """
    Update task and publish update event for real-time sync.
    """
    
    task = await db.tasks.get(task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Track what changed
    changes = {}
    for key, value in updates.items():
        if getattr(task, key) != value:
            changes[key] = {
                'old': getattr(task, key),
                'new': value
            }
    
    # Update task
    updated_task = await db.tasks.update(task_id, updates)
    
    logger.info(f"Updated task {task_id} with changes: {list(changes.keys())}")
    
    # PUBLISH TASK UPDATED EVENT (for real-time sync via WebSocket)
    try:
        await kafka_publisher.publish_task_event(
            event_type='task_updated',
            task_id=task_id,
            task_data=updated_task.dict(),
            user_id=user_id,
            changes=changes
        )
        logger.info(f"Published task_updated event for task {task_id}")
    except Exception as e:
        logger.error(f"Failed to publish update event: {e}")
    
    return updated_task
```

Add task deletion endpoint with event publishing:

```python
@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int, user_id: str):
    """
    Delete task and publish deletion event.
    """
    
    task = await db.tasks.get(task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Soft delete (mark as deleted instead of removing)
    await db.tasks.update(task_id, {'status': 'deleted', 'deleted_at': datetime.utcnow()})
    
    logger.info(f"Deleted task {task_id}")
    
    # PUBLISH TASK DELETED EVENT
    try:
        await kafka_publisher.publish_task_event(
            event_type='task_deleted',
            task_id=task_id,
            task_data=task.dict(),
            user_id=user_id,
            changes={'status': 'deleted', 'deleted_at': datetime.utcnow().isoformat()}
        )
        logger.info(f"Published task_deleted event for task {task_id}")
    except Exception as e:
        logger.error(f"Failed to publish deletion event: {e}")
    
    return {"status": "deleted", "task_id": task_id}
```

Requirements for Chat API updates:
- All events published asynchronously (non-blocking)
- Errors in publishing don't fail the API request
- Structured logging for all events
- Event publishing should be fast (<100ms)
- Handle Dapr unavailability gracefully

================================================================================
TASK 2: CREATE NOTIFICATION SERVICE
================================================================================

Create new file: notification-service/main.py

Complete FastAPI service that:
1. Subscribes to 'reminders' topic via Dapr Pub/Sub
2. Schedules notifications using Dapr Jobs API
3. Sends notifications (email, push, in_app)
4. Handles job trigger callbacks

```python
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import httpx
import json
import logging
import os
from datetime import datetime
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Notification Service",
    description="Handles task reminders and notifications",
    version="1.0.0"
)

# Configuration
DAPR_HOST = os.getenv('DAPR_HOST', 'http://localhost:3500')
DATABASE_URL = os.getenv('NEON_DATABASE_URL', 'postgresql://...')
SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY')

# Database setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

class ReminderEventData(BaseModel):
    """Schema for reminder events from Kafka"""
    event_id: str
    task_id: int
    title: str
    due_at: str  # ISO format
    remind_at: str
    reminder_type: str
    user_id: str
    user_timezone: Optional[str] = 'UTC'
    notification_channels: list = ['email']
    timestamp: str

# ============================================================================
# DAPR SUBSCRIPTION ENDPOINT
# ============================================================================

@app.post("/dapr/subscribe")
async def subscribe():
    """
    Return Dapr pub/sub subscription metadata.
    Dapr calls this endpoint to register subscriptions.
    """
    subscriptions = [
        {
            "pubsub": "kafka-pubsub",
            "topic": "reminders",
            "route": "/api/reminder",
            "metadata": {
                "consumerGroup": "notification-service"
            }
        }
    ]
    
    logger.info(f"Subscribed to topics: {[s['topic'] for s in subscriptions]}")
    return subscriptions

# ============================================================================
# REMINDER EVENT CONSUMER
# ============================================================================

@app.post("/api/reminder")
async def handle_reminder_event(request: Request):
    """
    Consume reminder events from Kafka topic.
    
    Dapr delivers Pub/Sub messages to this endpoint.
    We schedule notifications using Dapr Jobs API.
    """
    
    try:
        body = await request.json()
        
        # Dapr wraps the message in a 'data' field
        # If coming directly, it might be the event itself
        event_data = body.get('data', body)
        
        logger.info(f"Received reminder event for task {event_data.get('task_id')}")
        
        # Validate event
        task_id = event_data.get('task_id')
        remind_at = event_data.get('remind_at')
        user_id = event_data.get('user_id')
        
        if not all([task_id, remind_at, user_id]):
            logger.error(f"Invalid reminder event: missing required fields")
            return JSONResponse({"status": "error", "message": "Invalid event"}, status_code=400)
        
        # Schedule reminder using Dapr Jobs API
        job_id = f"reminder-task-{task_id}-{user_id}"
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{DAPR_HOST}/v1.0-alpha1/jobs/{job_id}",
                json={
                    "dueTime": remind_at,  # ISO format datetime
                    "data": {
                        "task_id": task_id,
                        "user_id": user_id,
                        "title": event_data.get('title', 'Task'),
                        "type": "reminder"
                    }
                }
            )
        
        if response.status_code != 200:
            logger.error(f"Failed to schedule job {job_id}: {response.text}")
            return JSONResponse(
                {"status": "error", "message": f"Failed to schedule job"},
                status_code=500
            )
        
        logger.info(f"Scheduled reminder {job_id} at {remind_at}")
        
        # Save reminder to database
        try:
            db = SessionLocal()
            # INSERT INTO reminders table
            # (task_id, remind_at, reminder_type, status)
            # Using raw SQL for simplicity
            db.execute(f"""
                INSERT INTO reminders (task_id, remind_at, reminder_type, status, created_at)
                VALUES ({task_id}, '{remind_at}', 'scheduled', 'scheduled', NOW())
            """)
            db.commit()
            db.close()
            logger.info(f"Saved reminder to database for task {task_id}")
        except Exception as e:
            logger.error(f"Failed to save reminder to DB: {e}")
            # Don't fail the API call if DB save fails
        
        return {"status": "scheduled", "job_id": job_id}
    
    except Exception as e:
        logger.error(f"Error processing reminder event: {e}", exc_info=True)
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500
        )

# ============================================================================
# DAPR JOB TRIGGER CALLBACK
# ============================================================================

@app.post("/api/jobs/trigger")
async def handle_job_trigger(request: Request):
    """
    Called by Dapr Jobs API when scheduled reminder time is reached.
    
    This is the callback endpoint that Dapr invokes at the scheduled time.
    """
    
    try:
        job_data = await request.json()
        
        logger.info(f"Job triggered: {job_data}")
        
        # Extract data from job
        data = job_data.get('data', {})
        task_id = data.get('task_id')
        user_id = data.get('user_id')
        title = data.get('title', 'Your Task')
        job_type = data.get('type')
        
        if job_type != 'reminder':
            logger.warning(f"Unknown job type: {job_type}")
            return {"status": "UNKNOWN"}
        
        logger.info(f"Processing reminder trigger for task {task_id}, user {user_id}")
        
        # SEND NOTIFICATIONS
        try:
            await send_notification(
                user_id=user_id,
                task_id=task_id,
                title=title,
                message=f"Reminder: {title} is due now!",
                channels=['email', 'push', 'in_app']
            )
            logger.info(f"Notification sent for task {task_id}")
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return {"status": "FAILURE"}
        
        # UPDATE REMINDER STATUS IN DB
        try:
            db = SessionLocal()
            db.execute(f"""
                UPDATE reminders 
                SET status = 'sent', sent_at = NOW()
                WHERE task_id = {task_id}
            """)
            db.commit()
            db.close()
            logger.info(f"Updated reminder status for task {task_id}")
        except Exception as e:
            logger.error(f"Failed to update reminder status: {e}")
        
        # Return SUCCESS to Dapr
        return {"status": "SUCCESS"}
    
    except Exception as e:
        logger.error(f"Error in job trigger: {e}", exc_info=True)
        return {"status": "FAILURE"}

# ============================================================================
# NOTIFICATION SENDING
# ============================================================================

async def send_notification(
    user_id: str,
    task_id: int,
    title: str,
    message: str,
    channels: list
):
    """
    Send notifications via multiple channels.
    
    Channels:
    - email: via SendGrid API
    - push: via Firebase Cloud Messaging (optional)
    - in_app: save to notifications table
    """
    
    logger.info(f"Sending notification to user {user_id} via {channels}")
    
    # Get user details from database
    try:
        db = SessionLocal()
        user = db.execute(f"""
            SELECT id, email FROM users WHERE id = '{user_id}'
        """).fetchone()
        db.close()
        
        if not user:
            logger.error(f"User not found: {user_id}")
            return
    except Exception as e:
        logger.error(f"Failed to fetch user: {e}")
        return
    
    # SEND EMAIL
    if 'email' in channels:
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail
            
            msg = Mail(
                from_email="noreply@todoapp.com",
                to_emails=user[1],  # email address
                subject=f"Reminder: {title}",
                html_content=f"""
                    <h2>Task Reminder</h2>
                    <p>Your task <strong>{title}</strong> is due now!</p>
                    <p>Complete your task in the Todo App.</p>
                """
            )
            
            sg = SendGridAPIClient(SENDGRID_API_KEY)
            response = sg.send(msg)
            
            if response.status_code == 202:
                logger.info(f"Email sent to {user[1]}")
            else:
                logger.error(f"Failed to send email: {response.status_code}")
        
        except Exception as e:
            logger.error(f"SendGrid error: {e}")
    
    # SEND PUSH NOTIFICATION (optional)
    if 'push' in channels:
        try:
            # Implement Firebase Cloud Messaging here
            # For now, just log
            logger.info(f"Push notification sent to user {user_id}")
        except Exception as e:
            logger.error(f"Push notification error: {e}")
    
    # SAVE IN-APP NOTIFICATION
    if 'in_app' in channels:
        try:
            db = SessionLocal()
            db.execute(f"""
                INSERT INTO notifications (user_id, task_id, type, message, created_at)
                VALUES ('{user_id}', {task_id}, 'in_app', '{message}', NOW())
            """)
            db.commit()
            db.close()
            logger.info(f"In-app notification saved for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to save in-app notification: {e}")

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint for Kubernetes liveness probe."""
    return {
        "status": "healthy",
        "service": "notification-service",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint for Kubernetes readiness probe."""
    try:
        # Test database connection
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return JSONResponse(
            {"status": "not_ready"},
            status_code=503
        )

# ============================================================================
# STARTUP/SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    logger.info("Notification Service starting...")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Notification Service shutting down...")
    engine.dispose()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=False,
        log_level="info"
    )
```

Requirements:
- All imports included (sendgrid, httpx, fastapi, sqlalchemy)
- Error handling for each component
- Logging at every step
- Graceful degradation (non-critical failures don't break service)
- Database integration
- Dapr integration via HTTP

================================================================================
TASK 3: CREATE RECURRING TASK SERVICE
================================================================================

Create new file: recurring-task-service/main.py

Complete FastAPI service that:
1. Subscribes to 'task-events' topic
2. Listens for 'task_completed' events
3. Creates next occurrence of recurring tasks
4. Publishes back to Kafka

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import httpx
import json
import logging
import os
from datetime import datetime, timedelta
from dateutil import rrule
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Recurring Task Service",
    description="Handles recurring task generation",
    version="1.0.0"
)

# Configuration
DAPR_HOST = os.getenv('DAPR_HOST', 'http://localhost:3500')
DATABASE_URL = os.getenv('NEON_DATABASE_URL')

# Database setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

# ============================================================================
# DAPR SUBSCRIPTION
# ============================================================================

@app.post("/dapr/subscribe")
async def subscribe():
    """Subscribe to task-events Kafka topic"""
    return [{
        "pubsub": "kafka-pubsub",
        "topic": "task-events",
        "route": "/api/task-event",
        "metadata": {
            "consumerGroup": "recurring-task-service"
        }
    }]

# ============================================================================
# TASK EVENT CONSUMER
# ============================================================================

@app.post("/api/task-event")
async def handle_task_event(request: Request):
    """
    Consume task events from Kafka.
    
    Process 'task_completed' events and auto-create next occurrence
    if task is recurring.
    """
    
    try:
        body = await request.json()
        event_data = body.get('data', body)
        
        event_type = event_data.get('event_type')
        task_id = event_data.get('task_id')
        task_data = event_data.get('task_data', {})
        user_id = event_data.get('user_id')
        
        logger.info(f"Received event: {event_type} for task {task_id}")
        
        # Only process completed events for recurring tasks
        if event_type != 'task_completed':
            logger.debug(f"Ignoring non-completion event: {event_type}")
            return {"status": "ignored"}
        
        # Check if task is recurring or has parent_task_id
        is_recurring = task_data.get('is_recurring', False)
        parent_task_id = task_data.get('parent_task_id')
        
        if not is_recurring and not parent_task_id:
            logger.debug(f"Task {task_id} is not recurring")
            return {"status": "ignored"}
        
        logger.info(f"Task {task_id} is recurring, creating next occurrence")
        
        # Get parent task details
        try:
            parent_task_id = parent_task_id or task_id
            parent_task = await get_task_from_db(parent_task_id)
            
            if not parent_task:
                logger.error(f"Parent task {parent_task_id} not found")
                return {"status": "error", "message": "Parent task not found"}
        
        except Exception as e:
            logger.error(f"Error fetching parent task: {e}")
            return {"status": "error"}
        
        # Calculate next occurrence
        try:
            next_due_at = calculate_next_occurrence(parent_task)
            
            if not next_due_at:
                logger.info(f"No more occurrences for task {parent_task_id}")
                return {"status": "no_more_occurrences"}
        
        except Exception as e:
            logger.error(f"Error calculating next occurrence: {e}")
            return {"status": "error"}
        
        # Create new task instance
        try:
            new_task = await create_task_instance(
                parent_task_id=parent_task_id,
                task_data=parent_task,
                due_at=next_due_at,
                user_id=user_id
            )
            
            logger.info(f"Created new recurring instance {new_task['id']}")
        
        except Exception as e:
            logger.error(f"Error creating task instance: {e}")
            return {"status": "error"}
        
        # Publish new task created event
        try:
            await publish_task_event(
                event_type='task_created',
                task_id=new_task['id'],
                task_data=new_task,
                user_id=user_id,
                source='recurring-task-service'
            )
            logger.info(f"Published task_created event for new instance {new_task['id']}")
        
        except Exception as e:
            logger.error(f"Error publishing event: {e}")
            # Don't fail if event publishing fails
        
        return {
            "status": "created",
            "next_task_id": new_task['id'],
            "next_due_at": next_due_at.isoformat()
        }
    
    except Exception as e:
        logger.error(f"Unexpected error processing task event: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def get_task_from_db(task_id: int) -> dict:
    """Fetch task from database"""
    
    db = SessionLocal()
    try:
        # Raw SQL query for simplicity
        result = db.execute(f"""
            SELECT id, title, description, priority, user_id,
                   recurrence_pattern, recurrence_config, due_at, timezone
            FROM tasks
            WHERE id = {task_id}
        """).fetchone()
        
        if not result:
            return None
        
        return {
            'id': result[0],
            'title': result[1],
            'description': result[2],
            'priority': result[3],
            'user_id': result[4],
            'recurrence_pattern': result[5],
            'recurrence_config': result[6],
            'due_at': result[7],
            'timezone': result[8] or 'UTC'
        }
    finally:
        db.close()

def calculate_next_occurrence(task: dict) -> datetime:
    """
    Calculate next occurrence date for recurring task.
    
    Uses recurrence_pattern and recurrence_config to determine when
    the next instance should be due.
    """
    
    pattern = task.get('recurrence_pattern')
    config = task.get('recurrence_config') or {}
    
    if not pattern:
        return None
    
    # Get current due_at or use today
    if task.get('due_at'):
        current_due = datetime.fromisoformat(
            task['due_at'].replace('Z', '+00:00')
        ).replace(tzinfo=None)
    else:
        current_due = datetime.utcnow()
    
    # Build rrule based on pattern
    if pattern == 'daily':
        rrule_obj = rrule.rrule(
            freq=rrule.DAILY,
            dtstart=current_due
        )
    
    elif pattern == 'weekly':
        days = config.get('days', [0])  # Monday by default
        weekdays = [
            rrule.MO, rrule.TU, rrule.WE, rrule.TH,
            rrule.FR, rrule.SA, rrule.SU
        ]
        byweekday = [weekdays[d] for d in days if d < 7]
        
        rrule_obj = rrule.rrule(
            freq=rrule.WEEKLY,
            dtstart=current_due,
            byweekday=byweekday
        )
    
    elif pattern == 'monthly':
        day = config.get('day', current_due.day)
        rrule_obj = rrule.rrule(
            freq=rrule.MONTHLY,
            dtstart=current_due,
            bymonthday=day
        )
    
    else:
        logger.warning(f"Unknown recurrence pattern: {pattern}")
        return None
    
    # Get next occurrence after current time
    next_occurrence = rrule_obj.after(datetime.utcnow(), inc=True)
    
    if not next_occurrence:
        logger.info(f"No more occurrences for pattern {pattern}")
        return None
    
    # Check if within end_date
    end_date_str = config.get('end_date')
    if end_date_str:
        end_date = datetime.fromisoformat(
            end_date_str.replace('Z', '+00:00')
        ).replace(tzinfo=None)
        
        if next_occurrence > end_date:
            logger.info(f"Next occurrence beyond end_date")
            return None
    
    logger.info(f"Calculated next occurrence: {next_occurrence.isoformat()}")
    return next_occurrence

async def create_task_instance(
    parent_task_id: int,
    task_data: dict,
    due_at: datetime,
    user_id: str
) -> dict:
    """
    Create new task instance for recurring task.
    """
    
    db = SessionLocal()
    try:
        # Insert new task
        db.execute(f"""
            INSERT INTO tasks (
                title, description, priority, due_at, timezone,
                status, user_id, parent_task_id, is_recurring,
                created_at, updated_at
            ) VALUES (
                '{task_data['title']}',
                '{task_data.get('description', '')}',
                '{task_data.get('priority', 'medium')}',
                '{due_at.isoformat()}',
                '{task_data.get('timezone', 'UTC')}',
                'pending',
                '{user_id}',
                {parent_task_id},
                FALSE,
                NOW(),
                NOW()
            )
            RETURNING id
        """)
        
        db.commit()
        
        # Get the new task ID
        result = db.execute("SELECT LASTVAL()").fetchone()
        new_task_id = result[0]
        
        # Record in recurrence_instances
        db.execute(f"""
            INSERT INTO recurrence_instances (
                parent_task_id, instance_task_id, created_at
            ) VALUES ({parent_task_id}, {new_task_id}, NOW())
        """)
        db.commit()
        
        logger.info(f"Created task instance {new_task_id}")
        
        return {
            'id': new_task_id,
            'title': task_data['title'],
            'due_at': due_at.isoformat(),
            'status': 'pending',
            'parent_task_id': parent_task_id
        }
    
    finally:
        db.close()

async def publish_task_event(
    event_type: str,
    task_id: int,
    task_data: dict,
    user_id: str,
    source: str = 'recurring-task-service'
) -> bool:
    """
    Publish task event back to Kafka.
    
    This notifies other services (like Audit Service) about the new task.
    """
    
    event = {
        'event_id': f"{datetime.utcnow().isoformat()}-{task_id}",
        'event_type': event_type,
        'task_id': task_id,
        'task_data': task_data,
        'user_id': user_id,
        'timestamp': datetime.utcnow().isoformat(),
        'source': source
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{DAPR_HOST}/v1.0/publish/kafka-pubsub/task-events",
                json=event
            )
        
        if response.status_code == 204:
            logger.info(f"Published {event_type} event for task {task_id}")
            return True
        else:
            logger.error(f"Failed to publish event: {response.status_code}")
            return False
    
    except Exception as e:
        logger.error(f"Error publishing event: {e}")
        raise

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "recurring-task-service",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/ready")
async def readiness_check():
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return JSONResponse({"status": "not_ready"}, status_code=503)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=False,
        log_level="info"
    )
```

Requirements:
- All dateutil.rrule logic implemented
- Proper timezone handling
- Database integration
- Event publishing back to Kafka
- Error handling and logging

================================================================================
TASK 4: CREATE DOCKERFILES FOR BOTH SERVICES
================================================================================

Create file: notification-service/Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD python -c "import requests; requests.get('http://localhost:8001/health')"

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

Create file: recurring-task-service/Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD python -c "import requests; requests.get('http://localhost:8002/health')"

EXPOSE 8002

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
```

Create file: notification-service/requirements.txt

```
fastapi==0.104.1
uvicorn==0.24.0
httpx==0.25.1
pydantic==2.5.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
sendgrid==6.11.0
python-dotenv==1.0.0
```

Create file: recurring-task-service/requirements.txt

```
fastapi==0.104.1
uvicorn==0.24.0
httpx==0.25.1
pydantic==2.5.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
python-dateutil==2.8.2
python-dotenv==1.0.0
```

Both Dockerfiles:
- Multi-stage if possible
- Non-root user
- Health checks
- Proper port exposure
- Minimal size

================================================================================
TASK 5: CREATE KAFKA & DAPR KUBERNETES MANIFESTS
================================================================================

Create file: k8s/kafka/kafka-cluster.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: kafka
---
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: taskflow-kafka
  namespace: kafka
spec:
  kafka:
    version: 3.6.0
    replicas: 1
    listeners:
      - name: plain
        port: 9092
        type: internal
        tls: false
    storage:
      type: ephemeral
    config:
      offsets.topic.replication.factor: 1
      transaction.state.log.replication.factor: 1
      transaction.state.log.min.isr: 1
      log.retention.hours: 168
      log.segment.bytes: 1073741824
      log.retention.check.interval.ms: 300000
      num.network.threads: 8
      num.io.threads: 8
      socket.send.buffer.bytes: 102400
      socket.receive.buffer.bytes: 102400
      socket.request.max.bytes: 104857600
  zookeeper:
    replicas: 1
    storage:
      type: ephemeral
  entityOperator:
    topicOperator: {}
    userOperator: {}
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-events
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000
    min.insync.replicas: 1
    compression.type: snappy
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: reminders
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 259200000
    compression.type: snappy
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-updates
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 86400000
```

Create file: k8s/dapr/kafka-pubsub.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: dapr-components
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: dapr-components
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "taskflow-kafka-kafka-brokers.kafka:9092"
    - name: consumerGroup
      value: "todo-service"
    - name: clientID
      value: "todo-service-client"
    - name: authType
      value: "none"
    - name: maxPollRecords
      value: "10"
    - name: disableTLSValidation
      value: "true"
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: dapr-components
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: todo-secrets
        key: neon-url
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: dapr-components
spec:
  type: secretstores.kubernetes
  version: v1
```

Create file: k8s/dapr/statestore.yaml

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: dapr-components
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: todo-secrets
        key: neon-url
    - name: tableName
      value: "dapr_state"
    - name: cleanupInterval
      value: "5m"
```

All manifests:
- Valid Kubernetes YAML
- Proper namespaces
- Resource limits where needed
- Labels and annotations
- Health checks
- Security best practices

================================================================================
TASK 6: CREATE KUBERNETES DEPLOYMENTS
================================================================================

Create file: k8s/deployments/notification-service.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: todo-app
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-service
  namespace: todo-app
  labels:
    app: notification-service
spec:
  replicas: 1
  selector:
    matchLabels:
      app: notification-service
  template:
    metadata:
      labels:
        app: notification-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "notification-service"
        dapr.io/app-port: "8001"
    spec:
      containers:
      - name: notification-service
        image: notification-service:latest
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8001
          name: http
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: SENDGRID_API_KEY
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: sendgrid-key
        - name: DAPR_HOST
          value: "http://localhost:3500"
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 15
          periodSeconds: 20
        readinessProbe:
          httpGet:
            path: /ready
            port: 8001
          initialDelaySeconds: 10
          periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: notification-service
  namespace: todo-app
spec:
  selector:
    app: notification-service
  ports:
  - port: 8001
    targetPort: 8001
    protocol: TCP
  type: ClusterIP
```

Create file: k8s/deployments/recurring-task-service.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: recurring-task-service
  namespace: todo-app
  labels:
    app: recurring-task-service
spec:
  replicas: 1
  selector:
    matchLabels:
      app: recurring-task-service
  template:
    metadata:
      labels:
        app: recurring-task-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "recurring-task-service"
        dapr.io/app-port: "8002"
    spec:
      containers:
      - name: recurring-task-service
        image: recurring-task-service:latest
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8002
          name: http
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: DAPR_HOST
          value: "http://localhost:3500"
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8002
          initialDelaySeconds: 15
          periodSeconds: 20
        readinessProbe:
          httpGet:
            path: /ready
            port: 8002
          initialDelaySeconds: 10
          periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: recurring-task-service
  namespace: todo-app
spec:
  selector:
    app: recurring-task-service
  ports:
  - port: 8002
    targetPort: 8002
    protocol: TCP
  type: ClusterIP
```

All deployments:
- Dapr sidecar annotations
- Environment variables from secrets
- Resource requests/limits
- Health check probes
- Service definitions
- Proper namespace isolation

================================================================================

SUMMARY OF OUTPUT:
==================

Files to create:

1. chat-api/main.py (UPDATED)
   - Event publishing for all task operations
   - Integration with KafkaPublisher

2. notification-service/main.py
   - Complete FastAPI service
   - Dapr subscription endpoint
   - Event consumer
   - Job trigger callback
   - Email/push/in-app notifications
   - Database integration

3. notification-service/Dockerfile
   - Multi-stage if possible
   - Health checks
   - Non-root user

4. notification-service/requirements.txt
   - All dependencies listed

5. recurring-task-service/main.py
   - Complete FastAPI service
   - Dapr subscription endpoint
   - Event consumer for task-events
   - Recurring task logic
   - Next occurrence calculation
   - Event publishing back to Kafka

6. recurring-task-service/Dockerfile
   - Production-ready
   - Health checks

7. recurring-task-service/requirements.txt
   - All dependencies

8. k8s/kafka/kafka-cluster.yaml
   - Kafka cluster definition
   - All 3 topics with proper configuration
   - Strimzi operator

9. k8s/dapr/kafka-pubsub.yaml
   - Kafka pubsub component
   - State store component
   - Secrets component

10. k8s/deployments/notification-service.yaml
    - Deployment with Dapr annotations
    - Service definition
    - Environment variables
    - Health checks

11. k8s/deployments/recurring-task-service.yaml
    - Deployment with Dapr annotations
    - Service definition
    - Health checks

QUALITY REQUIREMENTS:
- All code is production-ready
- All services have error handling
- All services have structured logging
- All manifests are valid YAML
- All code follows FastAPI best practices
- Database integration is complete
- Dapr integration is correct
- Non-blocking operations
- Graceful degradation

This KAFKA AGENT output is ready for:
- Local testing
- Minikube deployment
- Production deployment
```

---

## ✅ KAFKA AGENT Success Criteria

After running this prompt:

- ✅ Chat API publishes all task events
- ✅ Notification Service receives reminders
- ✅ Recurring Task Service receives completions
- ✅ Both services process events correctly
- ✅ Kafka topics created
- ✅ Dapr components configured
- ✅ K8s deployments ready
- ✅ All code production-quality
- ✅ Ready for KUBE AGENT

---

## 🚀 Next Steps

1. Run this prompt in Claude Code
2. Review all generated files
3. Test locally:
   ```bash
   # Run Kafka broker locally
   # Run Notification Service
   # Run Recurring Task Service
   # Publish test events
   # Verify processing
   ```
4. Commit to GitHub
5. Proceed to KUBE AGENT
