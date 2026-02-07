# Phase 3 Quick Reference: API Endpoints & Kafka Integration

## Project Structure

```
backend/
├── src/
│   ├── routes/
│   │   ├── recurring.py       - Recurring task endpoints (T016)
│   │   ├── reminders.py       - Reminder endpoints (T019)
│   │   ├── tags.py            - Tags & priority endpoints (T022)
│   │   └── search.py          - Search endpoint (T025)
│   ├── schemas/
│   │   ├── recurring.py       - Recurring task models (T017)
│   │   ├── reminders.py       - Reminder models (T020)
│   │   ├── tags.py            - Tag models (T023)
│   │   └── search.py          - Search models (T026)
│   ├── kafka/
│   │   ├── schemas.py         - Event types (T030)
│   │   └── publisher.py       - Kafka publisher (T011)
│   └── dapr/
│       └── client.py          - Dapr integration (T012)
├── main.py                    - Updated with Phase 3 routes (T028)
└── services/
    ├── recurring_tasks.py     - Recurring task service (Phase 2)
    ├── reminders.py           - Reminders service (Phase 2)
    ├── tags_service.py        - Tags service (Phase 2)
    └── search_service.py      - Search service (Phase 2)
```

## API Endpoints

### Recurring Tasks
```
POST   /api/tasks/recurring
GET    /api/tasks/{id}/instances
PATCH  /api/tasks/{id}/recurrence
DELETE /api/tasks/{id}/occurrences/{date}
```

### Reminders
```
POST   /api/tasks/{id}/reminders
GET    /api/tasks/{id}/reminders
PUT    /api/reminders/{reminder_id}
DELETE /api/reminders/{reminder_id}
```

### Tags & Priority
```
POST   /api/tags
GET    /api/tags
POST   /api/tasks/{id}/tags
DELETE /api/tasks/{id}/tags/{tag_id}
PUT    /api/tasks/{id}/priority
```

### Search
```
GET    /api/tasks/search?q=term&status=pending&priority=3&sort=due_date&limit=20&offset=0
```

## Kafka Topics

| Topic | Events |
|-------|--------|
| task-events | task.created, task.updated, task.completed, task.deleted, task.recurrence.created, task.priority.changed, task.tags.modified |
| reminders | task.reminder.scheduled, task.reminder.executed |

## Event Types

```python
from src.kafka.schemas import EventType

# Available event types
EventType.TASK_CREATED           # "task.created"
EventType.TASK_UPDATED           # "task.updated"
EventType.TASK_COMPLETED         # "task.completed"
EventType.TASK_DELETED           # "task.deleted"
EventType.RECURRENCE_CREATED     # "task.recurrence.created"
EventType.REMINDER_SCHEDULED     # "task.reminder.scheduled"
EventType.PRIORITY_CHANGED       # "task.priority.changed"
EventType.TAGS_MODIFIED          # "task.tags.modified"
```

## Using the Kafka Publisher

```python
from src.kafka import KafkaPublisher

# Initialize (done in main.py)
publisher = KafkaPublisher(brokers="localhost:9092")
await publisher.connect()

# Publish task created event
await publisher.publish_task_created(
    user_id="user-123",
    task_id=42,
    title="Team meeting",
    description="Weekly sync"
)

# Publish priority changed event
await publisher.publish_priority_changed(
    user_id="user-123",
    task_id=42,
    old_priority=2,
    new_priority=3
)

# Generic publish
await publisher.publish_event(
    topic="task-events",
    event_type="task.custom",
    user_id="user-123",
    task_id=42,
    data={"custom_field": "value"}
)
```

## Using Dapr Client

```python
from src.dapr import AsyncDaprClient

dapr = AsyncDaprClient(dapr_host="localhost", dapr_port=3500)

# Publish to Dapr Pub/Sub
await dapr.publish_event(
    pubsub_name="kafka",
    topic="task-events",
    data={"event_type": "task.created", "task_id": 42}
)

# Save state for idempotency
await dapr.save_state(
    store_name="postgres",
    key="event-123",
    value="processed",
    ttl_seconds=86400
)

# Schedule a job (reminder)
from datetime import datetime, timedelta
trigger_time = datetime.utcnow() + timedelta(minutes=30)
await dapr.invoke_job(
    job_name="send-reminder",
    trigger_time=trigger_time,
    payload={"task_id": 42, "reminder_type": "email"}
)
```

## Pydantic Models

### Recurring Tasks
```python
from src.schemas.recurring import (
    RecurringTaskCreate,
    RecurringTaskUpdate,
    RecurrenceResponse,
)

# Create recurring task
task = RecurringTaskCreate(
    title="Weekly meeting",
    description="Team sync",
    due_at=datetime.now(),
    timezone="America/New_York",
    recurrence_pattern="weekly",
    recurrence_config={
        "interval": 1,
        "days_of_week": [0, 2, 4]  # Mon, Wed, Fri
    }
)

# Response
response: RecurrenceResponse
```

### Reminders
```python
from src.schemas.reminders import (
    ReminderCreate,
    ReminderUpdate,
    ReminderResponse,
    ReminderType,
)

# Create reminder
reminder = ReminderCreate(
    type=ReminderType.EMAIL,
    notify_before_minutes=30,
    timezone="America/New_York"
)

# Response
response: ReminderResponse
```

### Tags
```python
from src.schemas.tags import (
    TagCreate,
    TagResponse,
    PriorityRequest,
    PriorityResponse,
    TagAssignmentRequest,
)

# Create tag
tag = TagCreate(
    name="urgent",
    color="#FF5733"  # Must be valid hex
)

# Set priority (1-4)
priority = PriorityRequest(priority=3)

# Assign tags to task
assignment = TagAssignmentRequest(tag_ids=[1, 2, 3])

# Response
response: PriorityResponse
```

### Search
```python
from src.schemas.search import (
    SearchRequest,
    FilterConfig,
    SortOption,
    SortOrder,
    SearchResponse,
)

# Build search request
search = SearchRequest(
    q="meeting",
    filters=FilterConfig(
        status="pending",
        priority=3,
        tags=[1, 2],
        due_date_from=date(2026, 2, 1),
        due_date_to=date(2026, 2, 28)
    ),
    sort=SortOption.DUE_DATE,
    sort_order=SortOrder.ASC,
    limit=20,
    offset=0
)

# Response
response: SearchResponse
```

## Event Schemas

```python
from src.kafka.schemas import (
    TaskCreatedEvent,
    TaskUpdatedEvent,
    TaskCompletedEvent,
    RecurrenceCreatedEvent,
    ReminderScheduledEvent,
    PriorityChangedEvent,
    TagsModifiedEvent,
)

# Create event
event = TaskCreatedEvent(
    event_id="evt-123e4567-e89b-12d3-a456-426614174000",
    timestamp=datetime.utcnow(),
    user_id="user-123",
    task_id=42,
    title="Team meeting",
    description="Weekly sync",
    completed=False
)

# Serialize to JSON
json_str = event.to_json()

# Deserialize from JSON
event = TaskCreatedEvent.from_json(json_str)

# Get as dict
data_dict = event.to_dict()
```

## Error Handling

All endpoints return standard error responses:

```json
{
    "detail": "Error description"
}
```

HTTP Status Codes:
- `200 OK` - Success
- `201 Created` - Resource created
- `204 No Content` - Success (no body)
- `400 Bad Request` - Invalid input
- `401 Unauthorized` - Missing/invalid JWT
- `403 Forbidden` - Access denied (not owner)
- `404 Not Found` - Resource not found
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

## Authentication

All endpoints require JWT in Authorization header:

```bash
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

User ID is extracted from JWT and used for:
- User isolation (WHERE user_id = :user_id)
- Event publishing (event.user_id = jwt.user_id)
- Ownership validation (403 if not owner)

## Performance Tips

### Search Performance
- Use `limit` to control result size (default 20, max 100)
- Use `offset` for pagination
- Search is optimized for <200ms on 10k tasks
- Index on (user_id, status), (user_id, priority), (user_id, due_at)

### Recurring Task Performance
- Pattern generation uses dateutil.rrule (efficient)
- Instances are generated on-demand for large date ranges
- Store generation is transactional

### Event Publishing Performance
- Events published non-blocking (don't wait for Kafka)
- Retry logic with exponential backoff (up to 3x)
- Failed events logged but don't block response

## Testing

### Unit Tests
```bash
pytest tests/unit/test_recurring_tasks.py
pytest tests/unit/test_reminders.py
pytest tests/unit/test_tags.py
pytest tests/unit/test_search.py
```

### Integration Tests
```bash
pytest tests/integration/test_kafka_flow.py
pytest tests/integration/test_recurring_flow.py
pytest tests/integration/test_reminder_flow.py
```

### Manual Testing with curl
```bash
# Create recurring task
curl -X POST http://localhost:8000/api/tasks/recurring \
  -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" \
  -d '{"title":"Meeting","recurrence_pattern":"weekly",...}'

# Search tasks
curl "http://localhost:8000/api/tasks/search?q=meeting&limit=20" \
  -H "Authorization: Bearer $JWT"

# Create tag
curl -X POST http://localhost:8000/api/tags \
  -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" \
  -d '{"name":"urgent","color":"#FF5733"}'
```

## Configuration

### Environment Variables (optional)
```bash
KAFKA_BROKERS=localhost:9092        # Kafka brokers (default: localhost:9092)
DAPR_HOST=localhost                 # Dapr host (default: localhost)
DAPR_PORT=3500                      # Dapr port (default: 3500)
```

### In code (main.py)
```python
# Kafka Publisher
kafka_publisher = KafkaPublisher(brokers="localhost:9092")

# Dapr Client
dapr_client = AsyncDaprClient(dapr_host="localhost", dapr_port=3500)
```

## Common Issues

### Kafka Connection Failed
- Check brokers are running: `kafka-broker-api-versions --bootstrap-server localhost:9092`
- Check PORT in environment (default 9092)
- App starts in degraded mode if Kafka unavailable

### Dapr Connection Failed
- Check Dapr sidecar running: `dapr --version`
- Check port 3500 is open
- Dapr is optional (graceful degradation)

### 404 on Endpoints
- Make sure routes are registered in main.py (lines 114-118)
- Check prefix in router includes
- Verify JWT is valid and user_id in token

### 403 Forbidden
- Verify you're accessing your own resource (user_id in JWT)
- Check resource ownership in database

### 422 Validation Error
- Check request body matches Pydantic schema
- Common: invalid hex color, priority not 1-4, invalid timezone
- Check error detail message for specific field

## Useful Shortcuts

```python
# Get all event types
from src.kafka.schemas import EventType
all_events = [e.value for e in EventType]

# Validate hex color
import re
def validate_hex(color: str) -> bool:
    return bool(re.match(r"^#[0-9a-fA-F]{6}$", color))

# Validate timezone
import pytz
def validate_tz(tz: str) -> bool:
    try:
        pytz.timezone(tz)
        return True
    except:
        return False

# Validate priority
def validate_priority(p: int) -> bool:
    return 1 <= p <= 4
```

## Next Steps

1. Run tests: `pytest tests/unit/ tests/integration/`
2. Load test: `k6 run tests/load/test_load.py`
3. Deploy to Minikube: `scripts/deploy-minikube.sh`
4. Verify features in Kubernetes

---

**Phase 3 Complete**: 15 API endpoints + Kafka integration ready for testing!
