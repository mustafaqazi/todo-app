# Phase V Kafka Architecture Specification

**One-line summary**: Complete event-driven architecture using Apache Kafka with 3 core topics, consumer groups, event schemas, partitioning strategy, and error handling for task lifecycle events.

---

## TABLE OF CONTENTS

1. Overview & Principles
2. Kafka Topology Design
3. Topic Specifications
4. Event Schemas & Versioning
5. Producer Implementation (Chat API)
6. Consumer Implementation (Services)
7. Partitioning & Ordering
8. Error Handling & Dead-Letter Queue
9. Consumer Groups & Lag Monitoring
10. Event Flow Diagrams
11. Deployment Targets (Minikube vs OCI)
12. Monitoring & Observability
13. Acceptance Criteria & Testing
14. Troubleshooting Runbook

---

## 1. OVERVIEW & PRINCIPLES

### 1.1 Event-Driven Architecture Goals

This specification implements event-driven architecture to decouple the Chat API from downstream services (Notification Service, Recurring Task Service) and ensure reliable event processing with audit trail.

**Principles**:
- **Loose coupling**: Chat API publishes events; consumers react independently
- **Reliability**: At-least-once delivery semantics; no event loss
- **Ordering**: User's events processed in order (by partition key = user_id)
- **Auditability**: All task state changes captured in event stream
- **Scalability**: Horizontal scaling via consumer groups and partitions

### 1.2 Kafka vs Alternatives

| Aspect | Kafka | RabbitMQ | Cloud Pub/Sub |
|--------|-------|----------|---------------|
| Event retention | Months | Hours | Hours |
| Throughput | 1M+ msgs/sec | 100k msgs/sec | High |
| Ordering guarantees | Per partition | Per queue | No |
| Cost (self-hosted) | Low | Low | Medium-High |
| Kubernetes support | Strimzi Operator | Helm | Managed service |
| Phase V fit | **Excellent** | Good | Good |

**Decision**: Kafka chosen for event replay, ordering guarantees, and local development ease (Strimzi on Minikube).

### 1.3 Out of Scope

- Stream processing (Apache Flink / Kafka Streams)
- Exactly-once semantics (at-least-once is sufficient)
- Multi-datacenter replication
- Kafka Connect / external data sync

---

## 2. KAFKA TOPOLOGY DESIGN

### 2.1 Core Topics

Three topics cover all Phase V requirements:

```yaml
Topics:
  task-events:
    description: "All task lifecycle events (create, update, complete, delete, recurrence)"
    partitions: 3
    replication_factor: 3 (production), 1 (Minikube)
    retention_ms: 604800000  # 7 days
    log_compaction: disabled
    producers:
      - Chat API (after DB commit)
    consumers:
      - Notification Service (optional async processing)
      - Analytics Service (future)

  reminders:
    description: "Reminder scheduling and trigger events"
    partitions: 2
    replication_factor: 3 (production), 1 (Minikube)
    retention_ms: 259200000  # 3 days
    log_compaction: disabled
    producers:
      - Chat API (when reminder created/modified)
    consumers:
      - Notification Service (sends emails/push)

  task-updates:
    description: "Async task mutations (priority, tags, status) for eventual consistency"
    partitions: 2
    replication_factor: 3 (production), 1 (Minikube)
    retention_ms: 86400000  # 1 day
    log_compaction: disabled
    producers:
      - Chat API
    consumers:
      - Search Index Service (future)
      - Analytics Service (future)
```

### 2.2 Topic Configuration (Kafka CLI)

```bash
# Create task-events topic
kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic task-events \
  --partitions 3 \
  --replication-factor 1 \
  --config retention.ms=604800000 \
  --config min.insync.replicas=2

# Create reminders topic
kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic reminders \
  --partitions 2 \
  --replication-factor 1 \
  --config retention.ms=259200000

# Create task-updates topic
kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic task-updates \
  --partitions 2 \
  --replication-factor 1 \
  --config retention.ms=86400000

# Verify topics
kafka-topics --list --bootstrap-server localhost:9092
kafka-topics --describe --topic task-events --bootstrap-server localhost:9092
```

---

## 3. TOPIC SPECIFICATIONS

### 3.1 task-events Topic

**Purpose**: Primary event stream for all task lifecycle changes.

**Event Types**:
- `task.created` → Task created (recurring or non-recurring)
- `task.updated` → Task title/description/due_date changed
- `task.completed` → Task marked complete
- `task.deleted` → Task deleted
- `task.recurrence.created` → Recurrence instances auto-generated
- `task.recurrence.modified` → Recurrence rule changed
- `task.recurrence.stopped` → Recurrence stopped (no new instances)

**Partition Key**: `user_id` (ensures user's events processed in order)

**Event Frequency** (typical user):
- 5-10 task.created events/day
- 2-5 task.updated events/day
- 5-10 task.completed events/day
- 0-1 task.deleted events/day
- 1 task.recurrence.created event/month
- Total: ~15-30 events/day/user

**Sizing** (10k concurrent users):
- Daily events: 150k-300k
- Throughput: 2-3 events/second average, 5-10 events/sec spike
- Storage: 7 days × 3KB/event avg = ~6GB retention

### 3.2 reminders Topic

**Purpose**: Dedicated event stream for reminder scheduling and delivery.

**Event Types**:
- `task.reminder.scheduled` → Reminder created and scheduled
- `task.reminder.triggered` → Reminder sent to user
- `task.reminder.failed` → Reminder delivery failed

**Partition Key**: `reminder_id` (ensures reminder state ordering)

**Event Frequency** (typical user):
- 1-2 reminder.scheduled events/day
- 1-2 reminder.triggered events/day
- 0-1 reminder.failed events/week

**Sizing** (10k concurrent users):
- Daily events: 10k-20k
- Throughput: 0.1-0.2 events/second average
- Storage: 3 days × 2KB/event avg = ~200MB retention

### 3.3 task-updates Topic

**Purpose**: Async-first topic for eventual-consistency updates (priority, tags, status changes).

**Event Types**:
- `task.priority.changed` → Task priority updated
- `task.tags.modified` → Tags added/removed

**Partition Key**: `task_id` (ensures task updates ordered)

**Event Frequency** (typical user):
- 1-2 priority.changed events/week
- 2-5 tags.modified events/week

**Sizing** (10k concurrent users):
- Daily events: 5k-10k
- Throughput: 0.05-0.1 events/second average
- Storage: 1 day × 2KB/event avg = ~200MB retention

---

## 4. EVENT SCHEMAS & VERSIONING

### 4.1 Base Event Schema (Version 1)

All events inherit base schema:

```json
{
  "event_type": "task.created",
  "version": 1,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_abc123def456",
  "user_id": "user_uuid_here",
  "task_id": 123,
  "data": {}
}
```

**Field Definitions**:
- `event_type` (string, required): Fully qualified event name (e.g., "task.created")
- `version` (integer, required): Schema version for backward compatibility
- `timestamp` (ISO8601 UTC, required): When event occurred
- `event_id` (string, required): Globally unique event ID (evt_<random>) for deduplication
- `user_id` (UUID, required): User who triggered the event (for partitioning)
- `task_id` (integer, optional): Task ID (required for task.* events)
- `data` (object, required): Event-specific payload

### 4.2 Event Schema: task.created

```json
{
  "event_type": "task.created",
  "version": 1,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_newt1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "title": "Weekly team meeting",
    "description": "Sync with the squad",
    "due_date": "2025-02-10T14:00:00Z",
    "priority": 2,
    "status": "pending",
    "tags": ["work", "meetings"],
    "recurrence_pattern": "WEEKLY",
    "recurrence_config": {
      "interval": 1,
      "days_of_week": [0, 2, 4]
    }
  }
}
```

### 4.3 Event Schema: task.recurrence.created

```json
{
  "event_type": "task.recurrence.created",
  "version": 1,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_rec1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "parent_task_id": 123,
    "pattern": "WEEKLY",
    "config": {
      "interval": 1,
      "days_of_week": [0, 2, 4]
    },
    "instances_generated": 52,
    "date_range": {
      "start": "2025-02-10",
      "end": "2025-12-31"
    },
    "instance_details": [
      {
        "instance_id": 124,
        "instance_date": "2025-02-10",
        "due_date": "2025-02-10T14:00:00Z"
      },
      {
        "instance_id": 125,
        "instance_date": "2025-02-12",
        "due_date": "2025-02-12T14:00:00Z"
      }
    ]
  }
}
```

### 4.4 Event Schema: task.reminder.scheduled

```json
{
  "event_type": "task.reminder.scheduled",
  "version": 1,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_rem1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "reminder_id": 456,
    "type": "EMAIL",
    "notify_before_minutes": 15,
    "timezone": "America/New_York",
    "scheduled_time": "2025-02-10T19:45:00Z"
  }
}
```

### 4.5 Event Schema: task.reminder.triggered

```json
{
  "event_type": "task.reminder.triggered",
  "version": 1,
  "timestamp": "2025-02-10T19:45:02.123Z",
  "event_id": "evt_trig1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "reminder_id": 456,
    "type": "EMAIL",
    "scheduled_time": "2025-02-10T19:45:00Z",
    "triggered_at": "2025-02-10T19:45:02.123Z",
    "delivery_status": "SENT",
    "delivery_latency_ms": 2123
  }
}
```

### 4.6 Event Schema: task.completed

```json
{
  "event_type": "task.completed",
  "version": 1,
  "timestamp": "2025-02-10T14:30:00.000Z",
  "event_id": "evt_comp1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "status": "completed",
    "completed_at": "2025-02-10T14:30:00Z",
    "is_recurrence_instance": false,
    "parent_task_id": null
  }
}
```

### 4.7 Event Schema: task.priority.changed

```json
{
  "event_type": "task.priority.changed",
  "version": 1,
  "timestamp": "2025-02-04T16:50:00.000Z",
  "event_id": "evt_pri1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "old_priority": 2,
    "new_priority": 4,
    "priority_label": "Urgent",
    "priority_color": "#CC0000"
  }
}
```

### 4.8 Event Schema: task.tags.modified

```json
{
  "event_type": "task.tags.modified",
  "version": 1,
  "timestamp": "2025-02-04T16:55:00.000Z",
  "event_id": "evt_tag1",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    "added_tags": ["work", "urgent"],
    "removed_tags": [],
    "current_tags": ["work", "urgent", "meeting"]
  }
}
```

### 4.9 Versioning & Backward Compatibility

**Strategy**: Additive-only schema changes; never remove fields.

**Version 1 → Version 2 example**:
```json
{
  "event_type": "task.created",
  "version": 2,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_newt2",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {
    // ... existing v1 fields ...
    "estimated_minutes": 30  // NEW in v2
  }
}
```

**Consumer Compatibility**:
- v1 consumer receiving v2 event: Ignores unknown fields, processes successfully
- v2 consumer receiving v1 event: Treats missing fields as null/default, processes successfully

---

## 5. PRODUCER IMPLEMENTATION (Chat API)

### 5.1 Event Publishing Flow

```
User Action (HTTP POST /api/tasks)
  ↓
FastAPI Route Handler
  ↓
Database Transaction (INSERT task)
  ↓
COMMIT (transaction successful)
  ↓
Publish Event to Kafka ← (after DB commit, not before)
  ↓
Return HTTP 201 Response to Client
```

**Key**: Event published AFTER database commit to prevent double-publishing if publish fails.

### 5.2 Kafka Producer Configuration (FastAPI)

```python
from kafka import KafkaProducer
from kafka.errors import KafkaError
import json
import logging

logger = logging.getLogger(__name__)

# Global Kafka producer instance
_kafka_producer: Optional[KafkaProducer] = None

def get_kafka_producer() -> KafkaProducer:
    """
    Get or create Kafka producer with retries and async publishing.
    """
    global _kafka_producer
    if _kafka_producer is None:
        _kafka_producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],  # Minikube
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            acks='all',  # Wait for all in-sync replicas
            retries=3,
            max_in_flight_requests_per_connection=1,  # Maintain order
            compression_type='snappy'
        )
    return _kafka_producer

def close_kafka_producer():
    """Close producer on app shutdown."""
    global _kafka_producer
    if _kafka_producer:
        _kafka_producer.flush(timeout_ms=10000)
        _kafka_producer.close()
        _kafka_producer = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage Kafka producer lifecycle with app."""
    logger.info("Initializing Kafka producer")
    yield
    logger.info("Closing Kafka producer")
    close_kafka_producer()
```

### 5.3 Event Publishing Helper

```python
import uuid
from datetime import datetime, timezone

def publish_event(
    event_type: str,
    user_id: str,
    task_id: Optional[int],
    data: dict,
    topic: str = "task-events"
) -> str:
    """
    Publish event to Kafka topic.

    Args:
        event_type: Event type (e.g., "task.created")
        user_id: User UUID
        task_id: Task ID (optional, required for task.* events)
        data: Event-specific payload
        topic: Kafka topic name

    Returns:
        Event ID (evt_*)

    Raises:
        KafkaError: If publishing fails after retries
    """
    event_id = f"evt_{uuid.uuid4().hex[:16]}"
    timestamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')

    event = {
        "event_type": event_type,
        "version": 1,
        "timestamp": timestamp,
        "event_id": event_id,
        "user_id": user_id,
        "task_id": task_id,
        "data": data
    }

    producer = get_kafka_producer()

    try:
        # Publish with partition key = user_id (ensures ordering)
        future = producer.send(
            topic=topic,
            value=event,
            key=user_id.encode('utf-8'),
            partition=None  # Partitioner will use key
        )

        # Wait for confirmation (synchronous)
        record_metadata = future.get(timeout_ms=10000)
        logger.info(f"Event published: type={event_type}, topic={topic}, partition={record_metadata.partition}, offset={record_metadata.offset}")
        return event_id

    except KafkaError as e:
        logger.error(f"Failed to publish event: {event_type}, error={e}")
        # Don't retry here; caller decides retry strategy
        raise
```

### 5.4 Task Creation Endpoint with Event Publishing

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_create: TaskCreate,
    session: Session = Depends(get_session),
    user_id: str = Depends(get_current_user)
) -> TaskResponse:
    """
    Create a new task (with optional recurrence).
    Publishes task.created event after successful DB commit.
    """
    try:
        # Create task in database
        db_task = Task(
            user_id=user_id,
            title=task_create.title,
            description=task_create.description,
            due_date=task_create.due_date,
            priority=task_create.priority or 1,
            recurrence_pattern=task_create.recurrence_pattern,
            recurrence_config=task_create.recurrence_config,
            status="pending"
        )
        session.add(db_task)
        session.commit()  # MUST commit before publishing
        session.refresh(db_task)

        # Publish task.created event
        try:
            publish_event(
                event_type="task.created",
                user_id=user_id,
                task_id=db_task.id,
                data={
                    "title": db_task.title,
                    "description": db_task.description,
                    "due_date": db_task.due_date.isoformat() if db_task.due_date else None,
                    "priority": db_task.priority,
                    "recurrence_pattern": db_task.recurrence_pattern,
                    "recurrence_config": db_task.recurrence_config
                },
                topic="task-events"
            )
        except KafkaError as e:
            # Log but don't fail the request; event will be published by retry mechanism
            logger.error(f"Failed to publish task.created event for task_id={db_task.id}: {e}")

        # If task is recurring, generate instances and publish task.recurrence.created
        if db_task.recurrence_pattern:
            instances = generate_recurrence_instances(
                parent_task=db_task,
                start_date=db_task.recurrence_start_date or db_task.due_date.date(),
                end_date=db_task.recurrence_end_date or (db_task.due_date.date() + timedelta(days=365))
            )
            try:
                publish_event(
                    event_type="task.recurrence.created",
                    user_id=user_id,
                    task_id=db_task.id,
                    data={
                        "parent_task_id": db_task.id,
                        "pattern": db_task.recurrence_pattern,
                        "config": db_task.recurrence_config,
                        "instances_generated": len(instances)
                    },
                    topic="task-events"
                )
            except KafkaError as e:
                logger.error(f"Failed to publish task.recurrence.created event: {e}")

        return TaskResponse.from_orm(db_task)

    except IntegrityError as e:
        session.rollback()
        logger.error(f"Database constraint violation: {e}")
        raise HTTPException(status_code=400, detail="Invalid task data")
    except Exception as e:
        session.rollback()
        logger.error(f"Unexpected error creating task: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

### 5.5 Idempotency & Deduplication

Event IDs are unique and used to detect duplicates:

```python
def is_event_duplicate(event_id: str, session: Session) -> bool:
    """
    Check if event already processed (idempotency).
    Stored in processed_events table with TTL.
    """
    existing = session.query(ProcessedEvent).filter_by(event_id=event_id).first()
    return existing is not None

def mark_event_processed(event_id: str, session: Session):
    """Record that event has been processed."""
    processed = ProcessedEvent(
        event_id=event_id,
        processed_at=datetime.utcnow(),
        ttl_seconds=86400  # 24 hour TTL
    )
    session.add(processed)
    session.commit()
```

---

## 6. CONSUMER IMPLEMENTATION (SERVICES)

### 6.1 Notification Service Consumer (Reminders)

```python
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import json
import logging

logger = logging.getLogger(__name__)

class NotificationServiceConsumer:
    """
    Consumes reminder.scheduled and reminder.triggered events.
    Sends email/in-app/push notifications.
    """

    def __init__(self, bootstrap_servers, group_id, topic):
        self.consumer = KafkaConsumer(
            topic,
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            auto_offset_reset='earliest',  # Start from beginning on first run
            enable_auto_commit=False,  # Manual commit after processing
            max_poll_records=100,  # Batch size
            session_timeout_ms=30000  # 30 second timeout
        )

    def process_reminder_scheduled(self, event: dict):
        """Handle task.reminder.scheduled event."""
        reminder_id = event['data']['reminder_id']
        task_id = event['data']['task_id']
        user_id = event['user_id']
        reminder_type = event['data']['type']
        scheduled_time = event['data']['scheduled_time']

        logger.info(f"Reminder scheduled: id={reminder_id}, type={reminder_type}, scheduled={scheduled_time}")

        # Verify reminder exists and status is SCHEDULED
        reminder = db.query(Reminder).filter_by(id=reminder_id).first()
        if not reminder:
            logger.warning(f"Reminder {reminder_id} not found in DB")
            return True  # Skip this event

        if reminder.status != 'SCHEDULED':
            logger.info(f"Reminder {reminder_id} not in SCHEDULED state; skipping")
            return True

        # Store for later processing (Dapr Jobs API will trigger)
        # This is informational; actual scheduling done in chat-api
        logger.info(f"Reminder {reminder_id} will be triggered at {scheduled_time}")
        return True

    def process_reminder_triggered(self, event: dict):
        """Handle task.reminder.triggered event."""
        reminder_id = event['data']['reminder_id']
        user_id = event['user_id']
        reminder_type = event['data']['type']
        delivery_status = event['data'].get('delivery_status', 'SENT')

        logger.info(f"Reminder triggered: id={reminder_id}, type={reminder_type}, status={delivery_status}")

        # Update reminder status in database
        reminder = db.query(Reminder).filter_by(id=reminder_id).first()
        if reminder:
            reminder.status = 'TRIGGERED'
            reminder.triggered_at = datetime.fromisoformat(event['data']['triggered_at'])
            db.commit()

        # Send notification based on type
        if reminder_type == 'EMAIL':
            self.send_email_notification(event)
        elif reminder_type == 'IN_APP':
            self.send_in_app_notification(event)
        elif reminder_type == 'PUSH':
            self.send_push_notification(event)

        return True

    def send_email_notification(self, event: dict):
        """Send email reminder notification."""
        user_id = event['user_id']
        task_id = event['task_id']

        # Fetch task details
        task = db.query(Task).filter_by(id=task_id, user_id=user_id).first()
        if not task:
            logger.warning(f"Task {task_id} not found")
            return

        # Fetch user email from auth_user table
        user = db.query(AuthUser).filter_by(id=user_id).first()
        if not user or not user.email:
            logger.warning(f"User {user_id} has no email")
            return

        # Send email (using FastMail or similar)
        try:
            send_email(
                to=user.email,
                subject=f"Reminder: {task.title}",
                body=f"Your task '{task.title}' is due at {task.due_date}",
                html=f"<p>Your task '<strong>{task.title}</strong>' is due at <strong>{task.due_date}</strong></p>"
            )
            logger.info(f"Email sent to {user.email} for task {task_id}")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")

    def send_in_app_notification(self, event: dict):
        """Store in-app notification for UI display."""
        user_id = event['user_id']
        task_id = event['task_id']
        reminder_id = event['data']['reminder_id']

        notification = InAppNotification(
            user_id=user_id,
            task_id=task_id,
            reminder_id=reminder_id,
            message=f"Task reminder: {task.title}",
            read=False,
            created_at=datetime.utcnow()
        )
        db.add(notification)
        db.commit()
        logger.info(f"In-app notification created for user {user_id}")

    def send_push_notification(self, event: dict):
        """Send push notification to mobile/desktop."""
        # Implementation depends on push service (Firebase Cloud Messaging, OneSignal, etc.)
        logger.info(f"Push notification: {event}")

    def run(self):
        """Main consumer loop."""
        logger.info("Notification service consumer started")
        try:
            for message in self.consumer:
                event = message.value
                event_type = event.get('event_type')

                try:
                    # Check idempotency
                    if is_event_duplicate(event['event_id']):
                        logger.info(f"Duplicate event: {event['event_id']}")
                        self.consumer.commit()
                        continue

                    # Route by event type
                    if event_type == 'task.reminder.scheduled':
                        success = self.process_reminder_scheduled(event)
                    elif event_type == 'task.reminder.triggered':
                        success = self.process_reminder_triggered(event)
                    else:
                        logger.info(f"Ignoring event type: {event_type}")
                        success = True

                    if success:
                        mark_event_processed(event['event_id'])
                        self.consumer.commit()
                    else:
                        logger.error(f"Failed to process event: {event['event_id']}")
                        # Don't commit; will retry on next run

                except Exception as e:
                    logger.error(f"Error processing event: {e}", exc_info=True)
                    # Don't commit; let offset stay for retry

        except KeyboardInterrupt:
            logger.info("Consumer interrupted")
        finally:
            self.consumer.close()
            logger.info("Consumer closed")
```

### 6.2 Recurring Task Service Consumer

```python
class RecurringTaskServiceConsumer:
    """
    Consumes task.recurrence.* events.
    Regenerates instances when parent recurrence rule changes.
    """

    def __init__(self, bootstrap_servers, group_id):
        self.consumer = KafkaConsumer(
            'task-events',
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            auto_offset_reset='earliest',
            enable_auto_commit=False
        )

    def process_recurrence_created(self, event: dict):
        """Handle task.recurrence.created event."""
        parent_task_id = event['data']['parent_task_id']
        instances_generated = event['data']['instances_generated']
        logger.info(f"Recurrence created: parent={parent_task_id}, instances={instances_generated}")
        return True

    def process_recurrence_modified(self, event: dict):
        """Handle task.recurrence.modified event."""
        parent_task_id = event['data']['parent_task_id']
        instances_regenerated = event['data']['instances_regenerated']
        logger.info(f"Recurrence modified: parent={parent_task_id}, regenerated={instances_regenerated}")
        return True

    def run(self):
        """Main consumer loop."""
        logger.info("Recurring task service consumer started")
        try:
            for message in self.consumer:
                event = message.value
                event_type = event.get('event_type')

                try:
                    if event_type == 'task.recurrence.created':
                        self.process_recurrence_created(event)
                    elif event_type == 'task.recurrence.modified':
                        self.process_recurrence_modified(event)
                    else:
                        # Ignore other event types
                        pass

                    self.consumer.commit()

                except Exception as e:
                    logger.error(f"Error processing event: {e}", exc_info=True)

        finally:
            self.consumer.close()
```

---

## 7. PARTITIONING & ORDERING

### 7.1 Partition Key Selection

**Partition Key**: User ID (ensures all user's events on same partition)

```
User A → Partition 0
  - task.created (offset 0)
  - task.updated (offset 1)
  - task.recurrence.created (offset 2)
  - task.completed (offset 3)

User B → Partition 1
  - task.created (offset 0)
  - task.updated (offset 1)

User C → Partition 2
  - task.created (offset 0)
  - task.deleted (offset 1)
```

**Benefits**:
- All user's events processed in order (important for state consistency)
- Horizontal scaling via partitions (more users → more partitions)
- Consumer group can handle failures per partition

### 7.2 Offset Management

```python
def get_consumer_offset(topic: str, partition: int, group_id: str) -> int:
    """Get current offset for consumer group."""
    admin = AdminClient({'bootstrap.servers': 'localhost:9092'})
    offsets = admin.list_consumer_groups()
    # Implementation depends on Kafka admin API
    return current_offset

def reset_consumer_offset(topic: str, partition: int, group_id: str, offset: int):
    """Reset consumer group offset (for replay/debugging)."""
    consumer = KafkaConsumer(
        bootstrap_servers='localhost:9092',
        group_id=group_id,
        auto_offset_reset='earliest'
    )
    tp = TopicPartition(topic, partition)
    consumer.assign([tp])
    consumer.seek(tp, offset)
```

---

## 8. ERROR HANDLING & DEAD-LETTER QUEUE

### 8.1 Dead-Letter Queue (DLQ) Topic

```bash
kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic task-events-dlq \
  --partitions 1 \
  --replication-factor 1 \
  --config retention.ms=2592000000  # 30 days
```

### 8.2 Error Handling Strategy

```python
class ConsumerWithDLQ:
    def __init__(self, bootstrap_servers, topic, dlq_topic):
        self.topic = topic
        self.dlq_topic = dlq_topic
        self.consumer = KafkaConsumer(topic, bootstrap_servers=bootstrap_servers)
        self.producer = KafkaProducer(bootstrap_servers=bootstrap_servers)

    def process_event_with_retry(self, event: dict, max_retries: int = 3) -> bool:
        """
        Process event with exponential backoff retry.
        On failure after max_retries, send to DLQ.
        """
        for attempt in range(max_retries):
            try:
                # Attempt to process
                if self.process_event(event):
                    return True
            except Exception as e:
                logger.warning(f"Attempt {attempt+1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s

        # All retries exhausted; send to DLQ
        self.send_to_dlq(event, f"Failed after {max_retries} attempts")
        return False

    def send_to_dlq(self, event: dict, reason: str):
        """Send failed event to dead-letter queue."""
        dlq_event = {
            "original_event": event,
            "dlq_timestamp": datetime.utcnow().isoformat(),
            "failure_reason": reason,
            "consumer_group": self.consumer_group
        }
        self.producer.send(self.dlq_topic, json.dumps(dlq_event).encode())
        logger.error(f"Event sent to DLQ: {event['event_id']}, reason={reason}")
```

### 8.3 DLQ Monitoring

```python
def monitor_dlq():
    """Alert if DLQ has messages."""
    dlq_consumer = KafkaConsumer('task-events-dlq', auto_offset_reset='earliest')
    partition = TopicPartition('task-events-dlq', 0)
    dlq_consumer.assign([partition])
    dlq_consumer.seek_to_end(partition)
    dlq_offset = dlq_consumer.position(partition)

    if dlq_offset > 0:
        logger.error(f"DLQ has {dlq_offset} messages; requires manual intervention")
        send_alert("task-events-dlq has messages")
```

---

## 9. CONSUMER GROUPS & LAG MONITORING

### 9.1 Consumer Groups

```yaml
Consumer Groups:
  notification-service-group:
    topic: reminders
    members:
      - notification-service-pod-1
      - notification-service-pod-2
    lag_threshold: 60 seconds (Minikube), 300 seconds (prod)

  recurring-task-service-group:
    topic: task-events
    members:
      - recurring-task-service-pod-1
    lag_threshold: 300 seconds
```

### 9.2 Lag Monitoring

```python
def get_consumer_lag(topic: str, group_id: str) -> dict:
    """
    Calculate consumer lag (distance between latest offset and consumer offset).
    """
    admin = AdminClient({'bootstrap.servers': 'localhost:9092'})
    consumer = KafkaConsumer(group_id=group_id)

    total_lag = 0
    total_messages = 0

    for partition in admin.list_topic_partitions(topic):
        # Get latest offset (end of log)
        consumer.assign([TopicPartition(topic, partition)])
        consumer.seek_to_end(TopicPartition(topic, partition))
        latest_offset = consumer.position(TopicPartition(topic, partition))

        # Get consumer offset
        committed = consumer.committed(TopicPartition(topic, partition))
        consumer_offset = committed if committed else 0

        # Calculate lag
        lag = latest_offset - consumer_offset
        total_lag += lag
        total_messages += latest_offset

        logger.info(f"Topic {topic}, partition {partition}: lag={lag}, latest={latest_offset}, consumer={consumer_offset}")

    return {
        "topic": topic,
        "group_id": group_id,
        "total_lag": total_lag,
        "total_messages": total_messages,
        "lag_percentage": (total_lag / total_messages * 100) if total_messages > 0 else 0
    }

# Alert if lag > threshold
lag = get_consumer_lag('reminders', 'notification-service-group')
if lag['total_lag'] > 60:  # 60 seconds threshold
    logger.warning(f"Consumer lag exceeding threshold: {lag}")
    send_alert(f"notification-service-group lag: {lag['total_lag']}s")
```

---

## 10. EVENT FLOW DIAGRAMS

### 10.1 Task Creation Flow

```
User
  │
  └─→ POST /api/tasks
        │
        └─→ Chat API (FastAPI)
              │
              ├─→ Validate request (Pydantic)
              │
              ├─→ BEGIN transaction
              │
              ├─→ INSERT into tasks table
              │
              ├─→ COMMIT transaction
              │
              ├─→ Publish to task-events topic
              │   └─→ Key: user_id → Partition
              │
              └─→ Return 201 Created + Task ID

task-events topic (task.created event)
  │
  ├─→ Notification Service Consumer (reminders)
  │     └─→ Ignores (not a reminder event)
  │
  └─→ Recurring Task Service Consumer
        └─→ Ignores (not a recurrence event)
```

### 10.2 Reminder Trigger Flow

```
Scheduled Time Arrives
  │
  └─→ Dapr Jobs API triggers scheduled job
        │
        └─→ POST /api/reminders/{reminder_id}/trigger
              │
              ├─→ Chat API (FastAPI)
              │     │
              │     ├─→ Update reminder status → TRIGGERED
              │     │
              │     └─→ Publish task.reminder.triggered to 'reminders' topic
              │
              └─→ Notification Service Consumer
                    │
                    ├─→ Receives task.reminder.triggered event
                    │
                    ├─→ Check reminder type (EMAIL, IN_APP, PUSH)
                    │
                    ├─→ Send notification (async)
                    │
                    └─→ Commit offset
```

---

## 11. DEPLOYMENT TARGETS (MINIKUBE VS OCI)

### 11.1 Minikube Kafka (Strimzi)

See [04-minikube-deployment.spec.md] for full Kubernetes manifests.

```bash
# Install Strimzi operator
kubectl create namespace kafka
kubectl apply -f https://strimzi.io/install/latest?namespace=kafka

# Deploy Kafka cluster (1 broker, 3 replicas config)
kubectl apply -f - <<EOF
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: todo-kafka
  namespace: kafka
spec:
  kafka:
    version: 3.7.0
    replicas: 1
    resources:
      requests:
        memory: 512Mi
        cpu: 250m
      limits:
        memory: 1Gi
        cpu: 500m
    storage:
      type: ephemeral
    config:
      auto.create.topics.enable: false
      log.retention.hours: 168
      num.partitions: 3
      default.replication.factor: 1
  zookeeper:
    replicas: 1
    resources:
      requests:
        memory: 256Mi
        cpu: 100m
      limits:
        memory: 512Mi
        cpu: 200m
    storage:
      type: ephemeral
  entityOperator:
    topicOperator: {}
    userOperator: {}
EOF

# Deploy topics
kubectl apply -f - <<EOF
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-events
  namespace: kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000
EOF
```

### 11.2 OCI Kafka (Event Streaming Service)

See [05-oci-deployment.spec.md] for full infrastructure setup.

```bash
# Create managed Kafka instance via OCI CLI
oci streaming admin stream create \
  --compartment-id <COMPARTMENT_ID> \
  --name todo-kafka-stream \
  --partitions 3

# Get connection details
oci streaming admin stream get \
  --stream-id <STREAM_ID> \
  --query 'data."message-endpoint"'
```

---

## 12. MONITORING & OBSERVABILITY

### 12.1 Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# Metrics
events_published_total = Counter(
    'kafka_events_published_total',
    'Total events published to Kafka',
    ['event_type', 'topic']
)

events_consumed_total = Counter(
    'kafka_events_consumed_total',
    'Total events consumed from Kafka',
    ['event_type', 'topic', 'consumer_group']
)

consumer_lag = Gauge(
    'kafka_consumer_lag_seconds',
    'Consumer lag in seconds',
    ['topic', 'consumer_group']
)

event_processing_time = Histogram(
    'kafka_event_processing_seconds',
    'Time to process event',
    ['event_type', 'consumer_group']
)

# Usage
events_published_total.labels(event_type='task.created', topic='task-events').inc()

with event_processing_time.labels(
    event_type='task.reminder.triggered',
    consumer_group='notification-service-group'
).time():
    process_reminder_triggered(event)
```

### 12.2 Log Aggregation

```python
# Structured logging for ELK/Loki
logger.info(
    "Event published",
    extra={
        "event_type": "task.created",
        "event_id": event_id,
        "user_id": user_id,
        "task_id": task_id,
        "topic": "task-events",
        "partition": 0,
        "offset": 12345
    }
)
```

---

## 13. ACCEPTANCE CRITERIA & TESTING

### 13.1 Happy Path Tests

- **T001**: Create task; verify task.created event published to task-events topic
- **T002**: Verify event contains all required fields: event_type, timestamp, event_id, user_id, task_id, data
- **T003**: Consume task.created event in test consumer; verify message deserialized correctly
- **T004**: Create 10 tasks; verify all 10 events published (no loss)
- **T005**: Partition key = user_id; verify User A's events on Partition 0, User B's on Partition 1

### 13.2 Ordering Tests

- **T006**: User creates 3 tasks (T1, T2, T3) in sequence; verify consumed in same order
- **T007**: Concurrent creates by User A and User B; verify each user's events ordered correctly

### 13.3 Error Handling Tests

- **T008**: Kafka broker unavailable; verify producer retries 3x with exponential backoff
- **T009**: Failed consumer processing; verify event moved to DLQ after max_retries
- **T010**: Consumer lag exceeds threshold; verify alert triggered

### 13.4 Integration Tests

- **T011**: Reminder scheduled event published; verify Notification Service consumer processes it
- **T012**: Recurrence event published; verify Recurring Task Service consumer processes it
- **T013**: End-to-end: Create task → publish event → consume in service → verify state updated in DB

### 13.5 Performance Tests

- **T014**: Publish 1000 events/sec for 10 seconds; verify 10k events delivered
- **T015**: Consumer lag under 5 seconds at 1000 events/sec throughput
- **T016**: Event processing latency < 1 second (p95) for Notification Service

---

## 14. TROUBLESHOOTING RUNBOOK

### 14.1 Producer Issues

**Problem**: Events not published to Kafka

```bash
# Check Kafka cluster health
kubectl get pods -n kafka
kubectl describe pod todo-kafka-0 -n kafka

# Check producer logs
kubectl logs <chat-api-pod> | grep "Kafka"

# Verify bootstrap servers
kafka-broker-api-versions --bootstrap-server localhost:9092

# Test producer
kafka-console-producer --broker-list localhost:9092 --topic task-events
> {"event_type": "test"}
```

### 14.2 Consumer Issues

**Problem**: Consumer lag increasing; messages not consumed

```bash
# Check consumer group status
kafka-consumer-groups --bootstrap-server localhost:9092 --group notification-service-group --describe

# Check consumer logs
kubectl logs -l app=notification-service | grep -i error

# Manually commit offset (if stuck)
kafka-consumer-groups --bootstrap-server localhost:9092 --group notification-service-group --reset-offsets --to-earliest --execute

# Consume messages manually for debugging
kafka-console-consumer --bootstrap-server localhost:9092 --topic reminders --from-beginning
```

### 14.3 Event Loss

**Problem**: Events published but not appearing in topic

```bash
# Check topic retention
kafka-configs --bootstrap-server localhost:9092 --entity-type topics --entity-name task-events --describe

# Check if topic exists
kafka-topics --list --bootstrap-server localhost:9092

# Check message count
kafka-run-class kafka.tools.JmxTool --object-name kafka.server:type=ReplicaManager,name=UnderReplicatedPartitions
```

### 14.4 DLQ Monitoring

```bash
# Check DLQ messages
kafka-console-consumer --bootstrap-server localhost:9092 --topic task-events-dlq --from-beginning

# Count DLQ messages
kafka-run-class kafka.tools.GetOffsetShell --broker-list localhost:9092 --topic task-events-dlq
```

---

**Document Version**: 1.0
**Last Updated**: 2025-02-04
**Status**: Ready for Implementation

---

**References**:
- [01-advanced-features.spec.md] - Feature schemas and API endpoints
- [03-dapr-integration.spec.md] - Dapr Jobs API scheduling
- [04-minikube-deployment.spec.md] - Kubernetes/Strimzi setup
- [05-oci-deployment.spec.md] - OCI Event Streaming setup
