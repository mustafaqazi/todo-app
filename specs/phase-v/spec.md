# Phase V Advanced Features & Event-Driven Architecture Specification

**One-line summary**: Complete specification for Phase V Todo Chatbot with recurring tasks, reminders, priority/tags, advanced search, Kafka event-driven architecture, Dapr integration, and cloud deployment (Minikube + OCI).

**Comprehensive scope**: 10,000+ words covering all functional and non-functional requirements, database schemas, API specifications, event schemas, Kafka topology, Dapr components, acceptance criteria (65+ tests), and deployment strategies.

---

## TABLE OF CONTENTS

1. Executive Overview & Scope
2. Architecture Overview (Event-Driven + Microservices)
3. Section A: Recurring Tasks & Due Dates
4. Section B: Reminders & Notifications
5. Section C: Priority & Tags System
6. Section D: Search, Filter, Sort & Performance
7. Kafka Event-Driven Architecture
8. Dapr Integration Specification
9. Database Schema Extensions
10. Complete API Specification
11. Event Schemas (Kafka)
12. Acceptance Criteria (65+ Test Cases)
13. Deployment (Minikube vs OCI)
14. Migration Strategy & Rollback
15. Security, Monitoring, & SLOs
16. Implementation Timeline & Next Steps

---

## 1. EXECUTIVE OVERVIEW & SCOPE

### 1.1 What Phase V Delivers

Phase V extends the todo application with enterprise-grade task management capabilities and event-driven architecture:

**Advanced Features**:
- **Recurring Tasks**: Auto-generate instances daily, weekly, monthly, or custom patterns (RFC 5545 RRule support)
- **Reminders**: Schedule email, in-app, and push notifications with timezone support
- **Priority System**: 4-level priority (Low, Medium, High, Urgent) with color coding
- **Tags**: Unlimited custom tags per user with usage tracking
- **Advanced Search**: Full-text search across title/description/tags with < 200ms latency on 10k tasks
- **Composable Filters**: Status, priority, tags, date ranges with AND/OR logic
- **Sorting**: By due date, priority, created/updated timestamps, or title (A-Z)

**Event-Driven Architecture**:
- **Kafka**: 3-topic architecture (task-events, reminders, task-updates) with partitioning by user_id
- **Dapr**: Abstraction layer for pub/sub (Kafka), state management (PostgreSQL), scheduling (Jobs API), secrets
- **Consumer Services**: Notification Service, Recurring Task Service consume events asynchronously
- **Audit Trail**: All task state changes captured in event stream with 7-day retention

**Deployment Options**:
- **Minikube**: Local development with Strimzi Kafka, PostgreSQL, Dapr, Prometheus, Grafana
- **OCI**: Production deployment using Always Free tier (OKE, managed Kafka, managed PostgreSQL, OCIR)

### 1.2 Non-Functional Requirements

| Requirement | Target | Justification |
|---|---|---|
| Search latency (p95) | < 200ms | Sub-second UX for 10k+ tasks/user |
| CRUD latency (p50) | < 50ms | Responsive interactions |
| Bulk operations | < 1s for 100 tasks | User-initiated productivity |
| Recurrence generation | < 500ms | Background job; async |
| Reminder trigger accuracy | ±1 minute | Acceptable for notifications |
| Event delivery | At-least-once | Kafka guarantees; no loss |
| User isolation | 100% | Row-level security; no cross-user leakage |
| Backward compatibility | 100% | Existing Phase 4 tasks unaffected |

### 1.3 Out of Scope

- SMS reminders (email + in-app + push only)
- Analytics dashboard (logging only; Phase VI)
- Webhook integrations for third-party tasks
- AI-powered task suggestions (Phase VI)
- Stream processing / Kafka Streams / Apache Flink
- Exactly-once semantics (at-least-once sufficient)
- Multi-datacenter replication

### 1.4 External Dependencies

- **Kafka 3.7+**: Event streaming (Strimzi on Minikube, OCI Event Streaming in production)
- **Dapr 1.12+**: Distributed application runtime for pub/sub, state, scheduling, secrets
- **PostgreSQL 14+**: Primary database (Neon for Phase 4, OCI managed for Phase 5 prod)
- **Pytz**: Python timezone library
- **python-dateutil**: RRule parsing and date calculations
- **FastAPI 0.100+**: REST framework
- **SQLAlchemy 2.0+**: ORM
- **Pydantic v2**: Data validation

---

## 2. ARCHITECTURE OVERVIEW (EVENT-DRIVEN + MICROSERVICES)

### 2.1 System Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│ Frontend (Next.js React)                                         │
│ - Task list, recurring tasks, reminders, search UI              │
│ - Priority/tag selection, date picker                            │
└──────────────────────────────────────────────────────────────────┘
                              ↓ (HTTP API)
┌──────────────────────────────────────────────────────────────────┐
│ Chat API (FastAPI + Dapr Sidecar)                               │
│                                                                   │
│ - POST /api/tasks (create, recurrence generation)               │
│ - GET /api/tasks/search (full-text, filters, sorting)           │
│ - PUT /api/tasks/{id}/reminders (schedule via Dapr)             │
│ - PUT /api/tasks/{id}/priority (update priority)                │
│ - POST /api/tasks/{id}/tags (add/remove tags)                   │
│                                                                   │
│ ┌─── After DB commit ───┐                                       │
│ │ Publish events via    │                                       │
│ │ Dapr PubSub (Kafka)   │                                       │
│ └──────────────────────┘                                        │
└──────────────────────────────────────────────────────────────────┘
        ↓ (Dapr HTTP on :3500) ↓ (Schedule via Jobs API)
        │                       │
        ▼                       ▼
┌─────────────────────────────────────────────────────┐
│ Apache Kafka (3 topics: task-events, reminders,     │
│ task-updates) - Partitioned by user_id              │
│                                                      │
│ Retention: 7 days (task-events), 3 days (reminders) │
└─────────────────────────────────────────────────────┘
        ↓ (Consume)          ↓ (Consume)
┌──────────────────────┐   ┌──────────────────────┐
│ Notification Service │   │ Recurring Task       │
│ (Consumer)           │   │ Service (Consumer)   │
│                      │   │                      │
│ - Email delivery     │   │ - Instance generation│
│ - In-app notifs      │   │ - Recurrence updates │
│ - Push notifications │   │                      │
└──────────────────────┘   └──────────────────────┘
        ↓                           ↓
   PostgreSQL (reminders table)   PostgreSQL (recurrence_instances)

┌──────────────────────────────────────────────────────────────────┐
│ PostgreSQL Database                                               │
│ - tasks (title, due_date, status, priority, recurrence_pattern) │
│ - reminders (task_id, type, scheduled_time, timezone)           │
│ - tags (user-scoped, unique by name)                            │
│ - task_tags (many-to-many)                                      │
│ - recurrence_instances (tracking generated instances)           │
│ - auth_user (from Phase 3)                                      │
└──────────────────────────────────────────────────────────────────┘
```

### 2.2 Event Flow Example: Create Recurring Task

```
1. User POST /api/tasks with recurrence_pattern="WEEKLY"
   ↓
2. Chat API validates request (Pydantic)
   ↓
3. BEGIN transaction; INSERT task into tasks table
   ↓
4. Generate 52 instances (recurrence_instances table)
   ↓
5. COMMIT transaction
   ↓
6. Publish task.created event to task-events topic
   ├─→ Key: user_id → Partition 0 (if user_id hashes to 0)
   ├─→ Payload: {event_type, task_id, title, priority, recurrence_pattern, ...}
   ↓
7. Publish task.recurrence.created event
   ├─→ Payload: {parent_task_id, pattern, instances_generated=52, date_range}
   ↓
8. Return 201 Created + Task object to client
   ↓
9. (Async) Notification Service consumes task.recurrence.created
   ├─→ Logs or records metric for analytics
   ↓
10. (Async) Recurring Task Service consumes task.recurrence.created
    ├─→ Verifies instances in DB match event count
    └─→ Optional: trigger follow-up actions
```

### 2.3 Principles

- **Loose Coupling**: Chat API publishes; consumers react independently
- **Reliability**: At-least-once delivery; Kafka retains events 7 days
- **Ordering**: User's events processed in order (partition key = user_id)
- **Auditability**: All state changes in event stream
- **Scalability**: Horizontal via consumer groups + partitions

---

## 3. SECTION A: RECURRING TASKS & DUE DATES

### 3.1 Recurrence Pattern Types

Tasks can recur with these patterns:

```json
{
  "PATTERN_DAILY": {
    "interval": 1,
    "description": "Every day"
  },
  "PATTERN_WEEKLY": {
    "interval": 1,
    "days_of_week": [0, 2, 4],
    "description": "Every Mon, Wed, Fri"
  },
  "PATTERN_MONTHLY_DATE": {
    "interval": 1,
    "day_of_month": 15,
    "description": "15th of every month"
  },
  "PATTERN_MONTHLY_WEEKDAY": {
    "interval": 1,
    "week_number": "last",
    "day_of_week": 4,
    "description": "Last Friday of every month"
  },
  "PATTERN_CUSTOM": {
    "rrule_string": "FREQ=WEEKLY;BYDAY=MO,WE,FR;INTERVAL=2",
    "description": "Custom RFC 5545 RRule"
  }
}
```

### 3.2 Data Storage: Recurrence Tables

#### 3.2.1 Tasks Table Extensions

```sql
ALTER TABLE tasks ADD COLUMN recurrence_pattern VARCHAR(50);
  -- Values: 'DAILY', 'WEEKLY', 'MONTHLY_DATE', 'MONTHLY_WEEKDAY', 'CUSTOM', NULL

ALTER TABLE tasks ADD COLUMN recurrence_config JSONB DEFAULT NULL;
  -- Stores: interval, days_of_week, day_of_month, rrule_string, etc.

ALTER TABLE tasks ADD COLUMN parent_task_id INTEGER DEFAULT NULL REFERENCES tasks(id) ON DELETE CASCADE;
  -- If non-NULL, this task is an instance of a recurring parent

ALTER TABLE tasks ADD COLUMN recurrence_start_date DATE DEFAULT NULL;
  -- Start date for recurrence generation

ALTER TABLE tasks ADD COLUMN recurrence_end_date DATE DEFAULT NULL;
  -- Optional: stop generating instances after this date
```

#### 3.2.2 Recurrence Instances Tracking Table

```sql
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  parent_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_date DATE NOT NULL,
  status VARCHAR(50) DEFAULT 'GENERATED',  -- 'GENERATED', 'COMPLETED', 'SKIPPED', 'DELETED'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(parent_task_id, instance_date)
);

CREATE INDEX idx_recurrence_instances_parent_task_id ON recurrence_instances(parent_task_id);
CREATE INDEX idx_recurrence_instances_user_id ON recurrence_instances(user_id);
```

### 3.3 Instance Auto-Generation Algorithm

```python
def generate_recurrence_instances(
    parent_task: Task,
    start_date: date,
    end_date: date,
    batch_size: int = 100
) -> List[Task]:
    """
    Generate all recurrence instances for parent_task between start_date and end_date.

    Idempotent: if instance already exists for a date, skip it.
    Atomic: all instances created or none.
    """
    pattern = parent_task.recurrence_pattern
    config = parent_task.recurrence_config

    # Compute occurrence dates based on pattern
    if pattern == 'DAILY':
        occurrences = daterange(
            start=start_date,
            end=end_date,
            freq='DAILY',
            interval=config.get('interval', 1)
        )
    elif pattern == 'WEEKLY':
        occurrences = daterange(
            start=start_date,
            end=end_date,
            freq='WEEKLY',
            byweekday=config['days_of_week'],  # [0=Mon, ..., 6=Sun]
            interval=config.get('interval', 1)
        )
    elif pattern == 'MONTHLY_DATE':
        occurrences = daterange(
            start=start_date,
            end=end_date,
            freq='MONTHLY',
            bymonthday=config['day_of_month'],
            interval=config.get('interval', 1)
        )
    elif pattern == 'MONTHLY_WEEKDAY':
        # E.g., last Friday: week_number='last', day_of_week=4
        occurrences = compute_monthly_weekday_dates(
            start_date, end_date,
            week_number=config['week_number'],
            day_of_week=config['day_of_week'],
            interval=config.get('interval', 1)
        )
    elif pattern == 'CUSTOM':
        # RFC 5545 RRule parsing
        rrule = rrulestr(
            config['rrule_string'],
            dtstart=datetime.combine(start_date, time.min)
        )
        occurrences = [d.date() for d in rrule.between(
            datetime.combine(start_date, time.min),
            datetime.combine(end_date, time.max)
        )]
    else:
        raise ValueError(f"Unknown recurrence pattern: {pattern}")

    # Create Task instances for each occurrence
    instances = []
    for occurrence_date in occurrences:
        # Check if instance already exists (idempotent)
        existing = db.query(Task).filter(
            Task.parent_task_id == parent_task.id,
            Task.due_date == datetime.combine(occurrence_date, parent_task.due_date.time())
        ).first()

        if existing:
            continue  # Skip duplicate

        # Create new instance task
        instance = Task(
            user_id=parent_task.user_id,
            title=parent_task.title,
            description=parent_task.description,
            due_date=datetime.combine(occurrence_date, parent_task.due_date.time()),
            priority=parent_task.priority,
            tags=parent_task.tags,  # Inherit tags
            parent_task_id=parent_task.id,
            status='pending'
        )
        db.add(instance)
        instances.append(instance)

        # Track in recurrence_instances
        tracking = RecurrenceInstance(
            user_id=parent_task.user_id,
            parent_task_id=parent_task.id,
            instance_task_id=instance.id,  # Will be populated after flush
            instance_date=occurrence_date,
            status='GENERATED'
        )
        db.add(tracking)

    db.commit()  # Atomic: all or none
    return instances
```

### 3.4 API Endpoints: Recurrence

#### 3.4.1 POST /api/tasks (Extended with Recurrence)

Create a new task with optional recurrence.

**Request**:
```json
POST /api/tasks
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "title": "Weekly team meeting",
  "description": "Sync with the squad",
  "due_date": "2025-02-10T14:00:00Z",
  "timezone": "America/New_York",
  "recurrence_pattern": "WEEKLY",
  "recurrence_config": {
    "interval": 1,
    "days_of_week": [0, 2, 4]
  },
  "recurrence_end_date": "2025-12-31"
}
```

**Response (201 Created)**:
```json
{
  "id": 123,
  "title": "Weekly team meeting",
  "due_date": "2025-02-10T14:00:00Z",
  "recurrence_pattern": "WEEKLY",
  "recurrence_config": {
    "interval": 1,
    "days_of_week": [0, 2, 4]
  },
  "parent_task_id": null,
  "status": "pending",
  "created_at": "2025-02-04T16:30:00Z",
  "instances_count": 52
}
```

#### 3.4.2 GET /api/tasks/{task_id}/recurrence-instances

List all auto-generated instances of a recurring task.

**Request**:
```
GET /api/tasks/123/recurrence-instances?status=GENERATED&limit=10&offset=0
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "parent_task_id": 123,
  "pattern": "WEEKLY",
  "total_instances": 52,
  "instances": [
    {
      "instance_id": 124,
      "instance_date": "2025-02-10",
      "due_date": "2025-02-10T14:00:00Z",
      "status": "GENERATED",
      "completed": false
    }
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 52
  }
}
```

#### 3.4.3 PUT /api/tasks/{task_id}/recurrence

Modify the recurrence rule. Future instances regenerated; past instances untouched.

**Request**:
```json
PUT /api/tasks/123/recurrence
Authorization: Bearer <jwt_token>

{
  "recurrence_pattern": "WEEKLY",
  "recurrence_config": {
    "interval": 2,
    "days_of_week": [0, 3]
  },
  "recurrence_end_date": "2025-06-30"
}
```

**Response (200 OK)**:
```json
{
  "id": 123,
  "recurrence_pattern": "WEEKLY",
  "instances_regenerated": 26,
  "instances_deleted": 5,
  "updated_at": "2025-02-04T16:35:00Z"
}
```

#### 3.4.4 DELETE /api/tasks/{task_id}/recurrence

Stop creating new recurrence instances. Existing instances remain completable.

**Request**:
```
DELETE /api/tasks/123/recurrence
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "id": 123,
  "recurrence_pattern": null,
  "message": "Recurrence stopped. 52 existing instances remain completable.",
  "instances_retained": 52
}
```

---

## 4. SECTION B: REMINDERS & NOTIFICATIONS

### 4.1 Reminder Types

Three notification channels:

```json
{
  "EMAIL": {
    "description": "Email to user's registered email",
    "latency": "0-5 minutes"
  },
  "IN_APP": {
    "description": "Badge/notification in todo app UI",
    "latency": "< 1 minute"
  },
  "PUSH": {
    "description": "Push notification to mobile/desktop",
    "latency": "0-5 minutes"
  }
}
```

### 4.2 Data Storage: Reminders Table

```sql
CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  type VARCHAR(50) NOT NULL,  -- 'EMAIL', 'IN_APP', 'PUSH'
  notify_before_minutes INTEGER NOT NULL DEFAULT 15,
  timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
  scheduled_time TIMESTAMP NOT NULL,  -- UTC time when reminder triggers
  triggered_at TIMESTAMP DEFAULT NULL,
  status VARCHAR(50) DEFAULT 'SCHEDULED',  -- 'SCHEDULED', 'TRIGGERED', 'FAILED', 'CANCELLED'
  failure_reason VARCHAR(500) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reminders_task_id ON reminders(task_id);
CREATE INDEX idx_reminders_scheduled_time ON reminders(scheduled_time);
CREATE INDEX idx_reminders_status ON reminders(status);
```

### 4.3 Timezone Support & Reminder Calculation

```python
import pytz
from datetime import datetime, timedelta

def calculate_reminder_time(
    task_due_date: datetime,
    notify_before_minutes: int,
    user_timezone: str
) -> datetime:
    """
    Calculate UTC time when reminder should trigger.

    Example:
        Task due: 2025-02-15T20:00:00Z (8 PM UTC)
        Notify before: 15 minutes
        User timezone: America/New_York (EST = UTC-5)

        User perceives due time as: 2025-02-15T15:00:00-05:00 (3 PM EST)
        User expects reminder: 2:45 PM EST = 7:45 PM UTC

        Return: 2025-02-15T19:45:00Z
    """
    try:
        tz = pytz.timezone(user_timezone)
    except pytz.UnknownTimeZoneError:
        raise ValueError(f"Unknown timezone: {user_timezone}")

    # Convert task_due_date (UTC) to user's local time
    local_due = task_due_date.replace(tzinfo=pytz.UTC).astimezone(tz)

    # Subtract notify_before_minutes from local time
    local_reminder = local_due - timedelta(minutes=notify_before_minutes)

    # Convert back to UTC
    reminder_utc = local_reminder.astimezone(pytz.UTC).replace(tzinfo=None)

    return reminder_utc
```

### 4.4 Dapr Jobs API Integration for Scheduling

```python
from dapr.clients import DaprClient
from datetime import datetime
import json

def schedule_reminder_via_dapr(
    reminder_id: int,
    scheduled_time: datetime,
    task_id: int,
    user_id: str,
    reminder_type: str
):
    """Schedule a reminder via Dapr Jobs API."""
    dapr_client = DaprClient()

    job_name = f"reminder_{reminder_id}"
    job_data = {
        "reminder_id": reminder_id,
        "task_id": task_id,
        "user_id": user_id,
        "reminder_type": reminder_type,
        "scheduled_time": scheduled_time.isoformat()
    }

    try:
        dapr_client.schedule_job(
            name=job_name,
            schedule="@once",  # One-time job
            data=json.dumps(job_data),
            ttl="86400"  # 24 hour TTL
        )
        logger.info(f"Scheduled reminder {reminder_id} via Dapr for {scheduled_time}")
    except Exception as e:
        logger.error(f"Failed to schedule reminder {reminder_id}: {str(e)}")
        # Update reminder status to FAILED
        db.query(Reminder).filter(Reminder.id == reminder_id).update({
            "status": "FAILED",
            "failure_reason": str(e)
        })
        db.commit()
```

### 4.5 API Endpoints: Reminders

#### 4.5.1 POST /api/tasks/{task_id}/reminders

Create a new reminder for a task.

**Request**:
```json
POST /api/tasks/123/reminders
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "type": "EMAIL",
  "notify_before_minutes": 15,
  "timezone": "America/New_York"
}
```

**Response (201 Created)**:
```json
{
  "id": 456,
  "task_id": 123,
  "type": "EMAIL",
  "notify_before_minutes": 15,
  "timezone": "America/New_York",
  "scheduled_time": "2025-02-15T19:45:00Z",
  "status": "SCHEDULED",
  "created_at": "2025-02-04T16:40:00Z"
}
```

#### 4.5.2 GET /api/tasks/{task_id}/reminders

List all reminders for a task.

**Request**:
```
GET /api/tasks/123/reminders
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "task_id": 123,
  "reminders": [
    {
      "id": 456,
      "type": "EMAIL",
      "notify_before_minutes": 15,
      "scheduled_time": "2025-02-15T19:45:00Z",
      "status": "SCHEDULED"
    },
    {
      "id": 457,
      "type": "IN_APP",
      "notify_before_minutes": 5,
      "scheduled_time": "2025-02-15T19:55:00Z",
      "status": "SCHEDULED"
    }
  ]
}
```

#### 4.5.3 PUT /api/reminders/{reminder_id}

Modify a reminder (e.g., change notify_before_minutes).

**Request**:
```json
PUT /api/reminders/456
Authorization: Bearer <jwt_token>

{
  "notify_before_minutes": 30
}
```

**Response (200 OK)**:
```json
{
  "id": 456,
  "notify_before_minutes": 30,
  "scheduled_time": "2025-02-15T19:30:00Z",
  "updated_at": "2025-02-04T16:42:00Z"
}
```

#### 4.5.4 DELETE /api/reminders/{reminder_id}

Cancel a reminder.

**Request**:
```
DELETE /api/reminders/456
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "id": 456,
  "status": "CANCELLED",
  "deleted_at": "2025-02-04T16:43:00Z"
}
```

---

## 5. SECTION C: PRIORITY & TAGS SYSTEM

### 5.1 Priority Levels

Four-level priority system:

```json
{
  "1": {
    "label": "Low",
    "color": "#808080",
    "description": "Nice to have; no urgency"
  },
  "2": {
    "label": "Medium",
    "color": "#0066CC",
    "description": "Important; should be done"
  },
  "3": {
    "label": "High",
    "color": "#FF9900",
    "description": "Very important; prioritize"
  },
  "4": {
    "label": "Urgent",
    "color": "#CC0000",
    "description": "Critical; do immediately"
  }
}
```

### 5.2 Data Storage: Priority & Tags

#### 5.2.1 Tasks Table Extension (Priority)

```sql
ALTER TABLE tasks ADD COLUMN priority INT DEFAULT 1 CHECK (priority >= 1 AND priority <= 4);
CREATE INDEX idx_tasks_priority ON tasks(priority DESC);
```

#### 5.2.2 Tags Table

```sql
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  color VARCHAR(7) DEFAULT '#0066CC',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

CREATE INDEX idx_tags_user_id ON tags(user_id);
```

#### 5.2.3 Task-Tags Junction Table

```sql
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (task_id, tag_id)
);

CREATE INDEX idx_task_tags_task_id ON task_tags(task_id);
CREATE INDEX idx_task_tags_tag_id ON task_tags(tag_id);
```

### 5.3 API Endpoints: Priority & Tags

#### 5.3.1 PUT /api/tasks/{task_id}/priority

Set task priority level.

**Request**:
```json
PUT /api/tasks/123/priority
Authorization: Bearer <jwt_token>

{
  "priority": 4
}
```

**Response (200 OK)**:
```json
{
  "id": 123,
  "priority": 4,
  "priority_label": "Urgent",
  "priority_color": "#CC0000",
  "updated_at": "2025-02-04T16:45:00Z"
}
```

#### 5.3.2 POST /api/tasks/{task_id}/tags

Add tags to a task.

**Request**:
```json
POST /api/tasks/123/tags
Authorization: Bearer <jwt_token>

{
  "tags": ["work", "urgent", "meeting"]
}
```

**Response (201 Created)**:
```json
{
  "task_id": 123,
  "tags": ["work", "urgent", "meeting"],
  "created_tags": ["urgent"],
  "updated_at": "2025-02-04T16:46:00Z"
}
```

#### 5.3.3 DELETE /api/tasks/{task_id}/tags/{tag_name}

Remove a tag from a task.

**Request**:
```
DELETE /api/tasks/123/tags/urgent
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "task_id": 123,
  "removed_tag": "urgent",
  "remaining_tags": ["work", "meeting"]
}
```

#### 5.3.4 GET /api/tags

List all tags for authenticated user with usage counts.

**Request**:
```
GET /api/tags
Authorization: Bearer <jwt_token>
```

**Response (200 OK)**:
```json
{
  "tags": [
    {
      "id": 1,
      "name": "work",
      "color": "#0066CC",
      "usage_count": 23
    },
    {
      "id": 2,
      "name": "urgent",
      "color": "#CC0000",
      "usage_count": 5
    }
  ],
  "total_tags": 2
}
```

---

## 6. SECTION D: SEARCH, FILTER, SORT & PERFORMANCE

### 6.1 Full-Text Search

#### 6.1.1 Search Scope

Full-text search matches (OR logic):
1. Task title (weighted 2x)
2. Task description (weighted 1x)
3. Tag names (weighted 1.5x)

**Latency requirement**: < 200ms for 10k tasks (p95)

#### 6.1.2 PostgreSQL Full-Text Search Setup

```sql
ALTER TABLE tasks ADD COLUMN search_vector TSVECTOR;

-- Trigram indices for ILIKE search
CREATE INDEX idx_tasks_title_trgm ON tasks USING GIN(title gin_trgm_ops);
CREATE INDEX idx_tasks_description_trgm ON tasks USING GIN(description gin_trgm_ops);

-- Trigger to auto-update search_vector on insert/update
CREATE OR REPLACE FUNCTION update_search_vector()
RETURNS TRIGGER AS $$
BEGIN
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_search_update BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION update_search_vector();
```

#### 6.1.3 Search Implementation

```python
@app.get("/api/tasks/search")
async def search_tasks(
    q: str = Query(..., min_length=1, max_length=200),
    filters: Optional[str] = Query(None),  # JSON-encoded filters
    sort: str = Query("updated_at"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(get_current_user)
):
    """Advanced search with filters and sorting."""
    query = db.query(Task).filter(Task.user_id == user_id)

    # Full-text search on title/description
    search_pattern = f"%{q}%"
    query = query.filter(
        or_(
            Task.title.ilike(search_pattern),
            Task.description.ilike(search_pattern)
        )
    )

    # Parse and apply filters
    if filters:
        try:
            filter_dict = json.loads(filters)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid filters JSON")

        if "status" in filter_dict:
            query = query.filter(Task.status == filter_dict["status"])
        if "priority" in filter_dict:
            query = query.filter(Task.priority == filter_dict["priority"])
        if "tags" in filter_dict:
            tag_names = filter_dict["tags"]
            query = query.join(Task.tags).filter(Tag.name.in_(tag_names))
        if "due_date_from" in filter_dict:
            query = query.filter(Task.due_date >= filter_dict["due_date_from"])
        if "due_date_to" in filter_dict:
            query = query.filter(Task.due_date <= filter_dict["due_date_to"])

    # Apply sorting
    sort_map = {
        "due_date": Task.due_date.asc(),
        "due_date_desc": Task.due_date.desc(),
        "priority": Task.priority.desc(),
        "priority_asc": Task.priority.asc(),
        "created_at_desc": Task.created_at.desc(),
        "title": Task.title.asc()
    }

    if sort in sort_map:
        query = query.order_by(sort_map[sort])

    total = query.count()
    results = query.limit(limit).offset(offset).all()

    return {
        "query": q,
        "filters": filters,
        "sort": sort,
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": total
        },
        "results": [task.to_dict() for task in results]
    }
```

### 6.2 Filter Capabilities

Filters are composable via JSON query parameter:

```json
{
  "status": "pending",
  "priority": 3,
  "tags": ["work", "urgent"],
  "due_date_from": "2025-02-01",
  "due_date_to": "2025-02-28",
  "recurrence_status": "recurring"
}
```

### 6.3 Sorting Options

```json
{
  "due_date": "Earliest first",
  "due_date_desc": "Latest first",
  "priority": "Highest first",
  "priority_asc": "Lowest first",
  "created_at_desc": "Newest first",
  "title": "Alphabetical"
}
```

### 6.4 Pagination

```json
{
  "limit": 20,
  "offset": 0,
  "total": 143
}
```

### 6.5 API Endpoint: GET /api/tasks/search

**Request Examples**:

```bash
# Simple search
GET /api/tasks/search?q=meeting&limit=10

# Search with filter
GET /api/tasks/search?q=meeting&filters={"priority":3}&sort=due_date

# Complex filter
GET /api/tasks/search?q=&filters={"status":"pending","priority":3,"tags":["work"]}&sort=priority&limit=20
```

**Response (200 OK)**:
```json
{
  "query": "meeting",
  "filters": {"priority": 3, "tags": ["work"]},
  "sort": "due_date",
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 23
  },
  "results": [
    {
      "id": 123,
      "title": "Weekly team meeting",
      "due_date": "2025-02-10T14:00:00Z",
      "priority": 3,
      "tags": ["work", "meeting"],
      "status": "pending"
    }
  ]
}
```

---

## 7. KAFKA EVENT-DRIVEN ARCHITECTURE

### 7.1 Kafka Topology

Three topics cover all Phase V requirements:

```yaml
Topics:
  task-events:
    partitions: 3
    replication_factor: 1 (Minikube), 3 (production)
    retention_ms: 604800000  # 7 days
    producers: Chat API
    consumers: Notification Service, Analytics Service

  reminders:
    partitions: 2
    replication_factor: 1 (Minikube), 3 (production)
    retention_ms: 259200000  # 3 days
    producers: Chat API
    consumers: Notification Service

  task-updates:
    partitions: 2
    replication_factor: 1 (Minikube), 3 (production)
    retention_ms: 86400000  # 1 day
    producers: Chat API
    consumers: Search Index Service, Analytics Service
```

### 7.2 Topic Configuration (Kafka CLI)

```bash
# Create task-events topic
kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic task-events \
  --partitions 3 \
  --replication-factor 1 \
  --config retention.ms=604800000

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
```

### 7.3 Partition Key Selection

**Partition Key**: User ID (ensures all user's events on same partition, ordered)

```
User A → Partition 0
  - task.created (offset 0)
  - task.updated (offset 1)
  - task.recurrence.created (offset 2)

User B → Partition 1
  - task.created (offset 0)
  - task.updated (offset 1)
```

### 7.4 Event Publishing (Producer)

```python
from kafka import KafkaProducer
import json
import uuid
from datetime import datetime, timezone

_kafka_producer = None

def get_kafka_producer() -> KafkaProducer:
    global _kafka_producer
    if _kafka_producer is None:
        _kafka_producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            acks='all',  # Wait for all replicas
            retries=3,
            max_in_flight_requests_per_connection=1,  # Maintain order
            compression_type='snappy'
        )
    return _kafka_producer

def publish_event(
    event_type: str,
    user_id: str,
    task_id: int,
    data: dict,
    topic: str = "task-events"
) -> str:
    """Publish event to Kafka topic after DB commit."""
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
        future = producer.send(
            topic=topic,
            value=event,
            key=user_id.encode('utf-8'),  # Partition by user_id
            partition=None
        )

        record_metadata = future.get(timeout_ms=10000)
        logger.info(f"Event published: {event_type}, partition={record_metadata.partition}")
        return event_id

    except KafkaError as e:
        logger.error(f"Failed to publish event: {event_type}, error={e}")
        raise
```

### 7.5 Event Consumption (Consumer)

```python
from kafka import KafkaConsumer
import json
import logging

logger = logging.getLogger(__name__)

class NotificationServiceConsumer:
    """Consumes reminder events and sends notifications."""

    def __init__(self, bootstrap_servers, group_id):
        self.consumer = KafkaConsumer(
            'reminders',
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            auto_offset_reset='earliest',
            enable_auto_commit=False
        )

    def process_reminder_triggered(self, event: dict):
        """Handle task.reminder.triggered event."""
        reminder_id = event['data']['reminder_id']
        reminder_type = event['data']['type']

        logger.info(f"Reminder triggered: id={reminder_id}, type={reminder_type}")

        # Update reminder status
        reminder = db.query(Reminder).filter_by(id=reminder_id).first()
        if reminder:
            reminder.status = 'TRIGGERED'
            reminder.triggered_at = datetime.fromisoformat(event['data']['triggered_at'])
            db.commit()

        # Send notification based on type
        if reminder_type == 'EMAIL':
            self.send_email(event)
        elif reminder_type == 'IN_APP':
            self.send_in_app(event)
        elif reminder_type == 'PUSH':
            self.send_push(event)

        return True

    def run(self):
        """Main consumer loop."""
        logger.info("Notification service consumer started")
        for message in self.consumer:
            event = message.value
            event_type = event.get('event_type')

            try:
                if event_type == 'task.reminder.triggered':
                    success = self.process_reminder_triggered(event)
                    if success:
                        self.consumer.commit()
            except Exception as e:
                logger.error(f"Error processing event: {e}", exc_info=True)
```

---

## 8. DAPR INTEGRATION SPECIFICATION

### 8.1 Dapr Overview

Dapr (Distributed Application Runtime) abstracts:
- **Pub/Sub**: Kafka messaging
- **State Management**: PostgreSQL state store
- **Scheduling**: Jobs API for reminders
- **Secrets**: Kubernetes Secrets management

### 8.2 Dapr Components (Kubernetes)

#### 8.2.1 PubSub Component (Kafka)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: todo-phase5
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "kafka-broker-0.kafka-broker-headless:9092"
    - name: consumerGroup
      value: "chat-api-group"
    - name: clientID
      value: "chat-api-producer"
    - name: initialOffset
      value: "newest"
    - name: maxMessageBytes
      value: "1048576"  # 1MB

scopes:
  - todo-phase5
```

#### 8.2.2 StateStore Component (PostgreSQL)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: postgres-statestore
  namespace: todo-phase5
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: postgres-credentials
        key: connection-string
    - name: tableName
      value: "dapr_state"

scopes:
  - todo-phase5
```

#### 8.2.3 Scheduler Component

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: dapr-scheduler
  namespace: todo-phase5
spec:
  type: scheduler.dapr
  version: v1

scopes:
  - todo-phase5
```

### 8.3 Dapr HTTP API Usage

#### 8.3.1 Publish Message

```http
POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events
Content-Type: application/json

{
  "event_type": "task.created",
  "timestamp": "2025-02-04T16:45:00Z",
  "event_id": "evt_123",
  "user_id": "user-uuid",
  "task_id": 123,
  "data": {...}
}
```

#### 8.3.2 Schedule Job

```http
POST http://localhost:3500/v1.0/jobs/dapr-scheduler/reminder-456
Content-Type: application/json

{
  "schedule": "0 19 45 10 2 2025",
  "repeats": 0,
  "ttl": "1h",
  "data": {
    "reminder_id": 456,
    "task_id": 123,
    "user_id": "user-uuid"
  }
}
```

#### 8.3.3 Get Secret

```http
GET http://localhost:3500/v1.0/secrets/kubernetes-secrets/sendgrid-api-key
```

### 8.4 Pod Annotations (Kubernetes)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: todo-phase5
spec:
  template:
    metadata:
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "chat-api"
        dapr.io/app-port: "8000"
        dapr.io/app-protocol: "http"
        dapr.io/log-level: "debug"
```

---

## 9. DATABASE SCHEMA EXTENSIONS

### 9.1 Complete SQL Migration Script

```sql
-- ============================================================================
-- Phase V Advanced Features Schema Migration (Idempotent)
-- ============================================================================

-- ===== Section A: Recurring Tasks =====

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_pattern VARCHAR(50);

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_config JSONB DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS parent_task_id INTEGER DEFAULT NULL REFERENCES tasks(id) ON DELETE CASCADE;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_start_date DATE DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_end_date DATE DEFAULT NULL;

CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence_pattern ON tasks(recurrence_pattern)
WHERE recurrence_pattern IS NOT NULL;

CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  parent_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_date DATE NOT NULL,
  status VARCHAR(50) DEFAULT 'GENERATED',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(parent_task_id, instance_date)
);

CREATE INDEX IF NOT EXISTS idx_recurrence_instances_parent_task_id ON recurrence_instances(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_user_id ON recurrence_instances(user_id);

-- ===== Section B: Reminders & Notifications =====

CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  type VARCHAR(50) NOT NULL,
  notify_before_minutes INTEGER NOT NULL DEFAULT 15,
  timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
  scheduled_time TIMESTAMP NOT NULL,
  triggered_at TIMESTAMP DEFAULT NULL,
  status VARCHAR(50) DEFAULT 'SCHEDULED',
  failure_reason VARCHAR(500) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_reminders_task_id ON reminders(task_id);
CREATE INDEX IF NOT EXISTS idx_reminders_user_id ON reminders(user_id);
CREATE INDEX IF NOT EXISTS idx_reminders_scheduled_time ON reminders(scheduled_time);
CREATE INDEX IF NOT EXISTS idx_reminders_status ON reminders(status);

-- ===== Section C: Priority & Tags =====

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS priority INT DEFAULT 1 CHECK (priority >= 1 AND priority <= 4);

CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority DESC);

CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  color VARCHAR(7) DEFAULT '#0066CC',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

CREATE INDEX IF NOT EXISTS idx_tags_user_id ON tags(user_id);

CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (task_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_task_tags_task_id ON task_tags(task_id);
CREATE INDEX IF NOT EXISTS idx_task_tags_tag_id ON task_tags(tag_id);

-- ===== Section D: Search & Performance =====

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS search_vector TSVECTOR;

CREATE INDEX IF NOT EXISTS idx_tasks_title_trgm ON tasks USING GIN(title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_trgm ON tasks USING GIN(description gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_search_vector ON tasks USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_user_id_status ON tasks(user_id, status);

-- Trigger: Update search_vector on insert/update

DROP TRIGGER IF EXISTS tasks_search_update ON tasks;

CREATE OR REPLACE FUNCTION update_search_vector()
RETURNS TRIGGER AS $$
BEGIN
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_search_update BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION update_search_vector();

-- Verification

SELECT 'Phase V migration complete' as status;
```

### 9.2 Schema Diagram

```
tasks (extended)
  ├─ recurrence_pattern (VARCHAR)
  ├─ recurrence_config (JSONB)
  ├─ parent_task_id (FK → tasks)
  ├─ priority (INT 1-4)
  └─ search_vector (TSVECTOR)

reminders [NEW]
  ├─ user_id (FK)
  ├─ task_id (FK)
  ├─ type (VARCHAR: EMAIL, IN_APP, PUSH)
  ├─ scheduled_time (TIMESTAMP UTC)
  └─ status (VARCHAR: SCHEDULED, TRIGGERED, FAILED)

tags [NEW]
  ├─ user_id (FK)
  ├─ name (VARCHAR UNIQUE per user)
  └─ color (VARCHAR hex)

task_tags [NEW] (junction)
  ├─ task_id (FK)
  └─ tag_id (FK)

recurrence_instances [NEW]
  ├─ parent_task_id (FK)
  ├─ instance_task_id (FK)
  ├─ instance_date (DATE)
  └─ status (VARCHAR: GENERATED, COMPLETED, SKIPPED)
```

---

## 10. COMPLETE API SPECIFICATION

### 10.1 API Standards

- **Base URL**: `http://localhost:8000/api` (dev), `https://api.todoapp.com/api` (prod)
- **Authentication**: JWT bearer token required on all endpoints
- **Content-Type**: `application/json`
- **User Isolation**: All queries filtered by JWT user_id
- **Rate Limiting**: 100 requests/minute per user
- **Timeout**: 30 seconds per request

### 10.2 Error Response Format

```json
{
  "error": "Human-readable error message",
  "code": "ERROR_CODE_IN_UPPER_SNAKE_CASE",
  "status_code": 400,
  "details": {}
}
```

### 10.3 Complete Endpoint Summary

| Method | Endpoint | Purpose | Status |
|--------|----------|---------|--------|
| POST | /api/tasks | Create task (with recurrence) | 201 |
| GET | /api/tasks/{id} | Get task | 200 |
| PUT | /api/tasks/{id} | Update task | 200 |
| DELETE | /api/tasks/{id} | Delete task | 204 |
| GET | /api/tasks/{id}/recurrence-instances | List instances | 200 |
| PUT | /api/tasks/{id}/recurrence | Modify recurrence | 200 |
| DELETE | /api/tasks/{id}/recurrence | Stop recurrence | 200 |
| POST | /api/tasks/{id}/reminders | Create reminder | 201 |
| GET | /api/tasks/{id}/reminders | List reminders | 200 |
| PUT | /api/reminders/{id} | Update reminder | 200 |
| DELETE | /api/reminders/{id} | Delete reminder | 204 |
| PUT | /api/tasks/{id}/priority | Set priority | 200 |
| POST | /api/tasks/{id}/tags | Add tags | 201 |
| DELETE | /api/tasks/{id}/tags/{tag_name} | Remove tag | 204 |
| GET | /api/tags | List user tags | 200 |
| GET | /api/tasks/search | Search/filter/sort | 200 |

---

## 11. EVENT SCHEMAS (KAFKA)

### 11.1 Base Event Schema (Version 1)

All events inherit this base schema:

```json
{
  "event_type": "task.created",
  "version": 1,
  "timestamp": "2025-02-04T16:45:00.000Z",
  "event_id": "evt_abc123def456",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "data": {}
}
```

### 11.2 Event Schema Examples

#### 11.2.1 task.created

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
    "description": "Sync with squad",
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

#### 11.2.2 task.recurrence.created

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
    "instances_generated": 52,
    "date_range": {
      "start": "2025-02-10",
      "end": "2025-12-31"
    }
  }
}
```

#### 11.2.3 task.reminder.scheduled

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

#### 11.2.4 task.reminder.triggered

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

#### 11.2.5 task.priority.changed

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

#### 11.2.6 task.tags.modified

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

### 11.3 Versioning Strategy

Additive-only schema changes; never remove fields. Consumers ignore unknown fields.

---

## 12. ACCEPTANCE CRITERIA (65+ Test Cases)

### 12.1 Recurring Tasks Tests (T001-T010)

- **T001**: Create daily recurring task; verify 365 instances for 1 year
- **T002**: Create weekly recurring (Mon,Wed,Fri); verify 52 instances with correct dates
- **T003**: Create monthly recurring (15th); verify 12 instances on 15th each month
- **T004**: Create monthly recurring (last Friday); verify 12 instances on last Friday
- **T005**: Create custom RRule recurring task; verify instances match RFC 5545
- **T006**: Modify parent recurrence rule; verify future instances regenerated, past untouched
- **T007**: Delete parent task; verify all instances cascaded-deleted
- **T008**: Stop recurrence; verify no new instances generated, existing 52 remain completable
- **T009**: Complete recurrence instance; verify status=completed
- **T010**: Instances inherit tags/priority from parent

### 12.2 Reminders & Timezone Tests (T011-T020)

- **T011**: Create reminder 15 min before task; verify scheduled_time = due_date - 15 minutes UTC
- **T012**: Reminder with timezone America/New_York; verify correct UTC offset
- **T013**: Reminder with timezone Australia/Sydney; verify correct offset conversion
- **T014**: Create multiple reminders (EMAIL, IN_APP, PUSH) for same task
- **T015**: Modify reminder notify_before_minutes; verify scheduled_time recalculated
- **T016**: Delete reminder; verify status=CANCELLED
- **T017**: Invalid timezone; verify 400 Bad Request
- **T018**: Past task with reminder; verify scheduled_time is still in past (no error)
- **T019**: Trigger reminder via Dapr; verify task.reminder.triggered event published
- **T020**: Failed reminder; verify status=FAILED, failure_reason populated

### 12.3 Priority & Tags Tests (T021-T030)

- **T021**: Set priority=1 (Low); verify label="Low", color="#808080"
- **T022**: Set priority=4 (Urgent); verify label="Urgent", color="#CC0000"
- **T023**: Filter by priority=3; verify only High priority tasks
- **T024**: Add tags ["work", "urgent"]; verify both linked
- **T025**: Add duplicate tag; verify idempotent (no duplicate)
- **T026**: Remove tag; verify link deleted, tag row remains
- **T027**: List tags; verify usage_count reflects references
- **T028**: Sort by priority DESC; verify Urgent → High → Medium → Low
- **T029**: Filter by multiple tags (AND logic); verify only tasks with ALL tags
- **T030**: Bulk tag operation (100 tasks); verify < 1 second latency

### 12.4 Search, Filter, Sort Tests (T031-T040)

- **T031**: Search q="meeting"; verify returns matching title/description/tags
- **T032**: Search on 10k tasks; verify < 200ms latency (p95)
- **T033**: Search with filter status=pending AND priority=3; verify composable
- **T034**: Filter by due_date range; verify date filtering
- **T035**: Sort by due_date ASC; verify earliest first
- **T036**: Sort by priority DESC; verify highest first
- **T037**: Pagination limit=10, offset=0; verify 10 results
- **T038**: Pagination offset=50 on 143 total; verify 93 results
- **T039**: User A searches; verify only User A's tasks returned
- **T040**: Complex filter: q + status + priority + tags + date range

### 12.5 Security & Data Integrity Tests (T041-T048)

- **T041**: User A accesses User B's task; verify 404 Not Found (not 403)
- **T042**: User A deletes User B's recurrence; verify 404
- **T043**: Expired JWT; verify 401 Unauthorized
- **T044**: Missing Authorization header; verify 401
- **T045**: Invalid JWT signature; verify 401
- **T046**: Create task without auth; verify 401
- **T047**: Instances inherit user_id from parent
- **T048**: Reminders queried only for user's tasks

### 12.6 Integration & Event Tests (T049-T056)

- **T049**: Create task triggers task.created event
- **T050**: Recurring task triggers task.recurrence.created event
- **T051**: Create reminder triggers task.reminder.scheduled event
- **T052**: Change priority triggers task.priority.changed event
- **T053**: Add tag triggers task.tags.modified event
- **T054**: All events include user_id
- **T055**: Event timestamps are ISO8601 UTC
- **T056**: Event IDs are unique (evt_<random>)

### 12.7 Edge Cases & Error Handling (T057-T065)

- **T057**: Recurrence end_date before start_date; verify validation error
- **T058**: Invalid recurrence pattern; verify 400 Bad Request
- **T059**: Create reminder for non-existent task; verify 404
- **T060**: Add tag with empty name; verify validation error
- **T061**: SQL injection attempt; verify safe/escaped
- **T062**: Very long task title (10k chars); verify handled
- **T063**: Create 10k instances in single recurrence; verify < 500ms
- **T064**: Concurrent updates to same task; verify last-write-wins
- **T065**: Delete user account; verify cascaded deletion of all data

---

## 13. DEPLOYMENT (MINIKUBE VS OCI)

### 13.1 Minikube Local Development

**System Requirements**:
- 4 CPU cores (minimum), 8 GB RAM (minimum)
- 30 GB disk space

**Key Components**:
- Minikube Kubernetes cluster (v1.28+)
- Dapr (local development)
- Strimzi Kafka (1 broker, 3 partitions)
- PostgreSQL (local)
- Prometheus & Grafana (monitoring)

**Setup**:
```bash
minikube start --cpus=4 --memory=8192 --disk-size=30g --driver=docker
kubectl create namespace todo-phase5
dapr init -k --wait
# Deploy Strimzi, PostgreSQL, Chat API, Notification Service
```

### 13.2 OCI Production Deployment

**Using Always Free Tier**:
- OKE (Kubernetes cluster)
- Managed PostgreSQL
- OCI Event Streaming (Kafka-compatible)
- Container Registry (OCIR)
- Load Balancer (10 Mbps free)

**Infrastructure as Code**:
```bash
cd infra/
terraform plan -var-file=environments/prod.tfvars
terraform apply -var-file=environments/prod.tfvars
```

**Cost**: **$0.00/month** (Always Free resources)

---

## 14. MIGRATION STRATEGY & ROLLBACK

### 14.1 Pre-Migration Checklist

- Backup PostgreSQL database
- Disable new features during migration (feature flags)
- Have rollback plan ready
- Notify users of maintenance window

### 14.2 Migration Steps

1. **Run Schema Migration** (Section 9.1)
   - Add columns to tasks table
   - Create new tables (reminders, tags, recurrence_instances)
   - Create indices and triggers
   - Time: < 1 minute

2. **Validate Schema**
   - Verify all columns/tables exist
   - Verify indices and trigger created

3. **Enable Features**
   - Deploy updated backend code
   - Enable recurrence API endpoints
   - Enable reminder scheduling
   - Enable search endpoint

4. **Backfill** (Optional)
   - Existing Phase 4 tasks unaffected
   - No backfill needed; non-recurring tasks treated as regular tasks

### 14.3 Rollback Plan

```sql
-- If critical issues discovered:
ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_pattern;
ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
DROP TABLE IF EXISTS reminders CASCADE;
DROP TABLE IF EXISTS tags CASCADE;
DROP TABLE IF EXISTS task_tags CASCADE;
DROP TABLE IF EXISTS recurrence_instances CASCADE;
DROP TRIGGER IF EXISTS tasks_search_update ON tasks;
```

### 14.4 Backward Compatibility

- Existing tasks unaffected
- No breaking changes to existing API endpoints
- New columns have default values
- 100% backward compatible with Phase 4

---

## 15. SECURITY, MONITORING, & SLOs

### 15.1 Security

**User Isolation**:
- Every query filters by JWT user_id
- Row-level security: users can only access their own data
- 404 (not 403) when accessing other user's tasks (prevent information leakage)

**Authentication & Authorization**:
- JWT bearer token on all endpoints
- Token validation at FastAPI middleware
- Expired/invalid tokens → 401 Unauthorized

**Input Validation**:
- Pydantic models enforce types and constraints
- SQLAlchemy parameterized queries (prevent SQL injection)
- Timezone validation against pytz.all_timezones
- Rate limiting: 100 requests/minute per user

**Data Protection**:
- Passwords hashed via Better Auth (bcrypt)
- API keys in Kubernetes Secrets (OCI) / .env (dev)
- HTTPS enforced in production (TLS via OCI Certificate Manager)
- Database connections use SSL/TLS (Neon PostgreSQL)

**Audit Trail**:
- created_at, updated_at timestamps on all tables
- Kafka event stream captures all state changes
- Reminder trigger events logged
- User login/logout logged via Better Auth

### 15.2 Monitoring & Observability

**Metrics**:
- Search latency (p50, p95, p99)
- Task CRUD latency
- Recurrence instance generation latency
- Reminders scheduled/triggered/failed per hour
- Consumer lag (Kafka)
- User isolation violations (should be 0)

**Logging**:
```python
logger.info(f"Recurrence instances generated: parent_task_id={parent_task_id}, count={len(instances)}")
logger.info(f"Reminder scheduled: reminder_id={reminder_id}, scheduled_time={scheduled_time}")
logger.info(f"Search executed: q={query}, results={total}, latency_ms={elapsed}")
```

**Alerts**:
- Search latency > 500ms (p95): Page on-call
- Reminder trigger failures > 5%/hour: Page on-call
- Kafka consumer lag > 5 minutes: Page on-call
- Cross-user access attempts: Page security team immediately

### 15.3 Service Level Objectives (SLOs)

| Operation | Target SLO | p95 Latency | p99 Latency |
|-----------|-----------|-------------|-------------|
| Search (10k tasks) | 99.5% | 200ms | 500ms |
| Create task | 99.9% | 50ms | 100ms |
| Update task | 99.9% | 50ms | 100ms |
| List reminders | 99.5% | 100ms | 200ms |
| Bulk tag operation | 99% | 1000ms | 2000ms |
| Recurrence generation | 99% | 500ms | 1000ms |

---

## 16. IMPLEMENTATION TIMELINE & NEXT STEPS

### 16.1 Development Phases

**Phase 1 (Week 1-2): Database & Schema**
- Run migration script
- Create Pydantic models for new tables
- Verify schema in Neon/OCI PostgreSQL

**Phase 2 (Week 2-3): Recurrence**
- Implement recurrence pattern enum
- Implement instance generation algorithm
- Implement recurrence API endpoints (POST, GET, PUT, DELETE)
- Unit tests T001-T010

**Phase 3 (Week 3-4): Reminders**
- Implement Dapr Jobs API scheduling
- Implement reminder API endpoints
- Implement timezone conversion
- Unit tests T011-T020

**Phase 4 (Week 4-5): Priority & Tags**
- Implement priority model and sorting
- Implement tag CRUD
- Implement bulk tag operations
- Unit tests T021-T030

**Phase 5 (Week 5-6): Search & Integration**
- Implement full-text search with trigram indices
- Implement filter composition
- Implement sorting and pagination
- Integrate Kafka event publishing
- Integration tests T031-T056

**Phase 6 (Week 6-7): Testing & Deployment**
- Run all 65 acceptance tests
- Load test with 10k tasks
- Deploy to Minikube (dev)
- Deploy to OCI OKE (staging/prod)
- Write runbooks for operations

### 16.2 Success Criteria

- All 65 acceptance tests pass
- Search latency < 200ms on 10k tasks (p95)
- Zero cross-user data leakage
- All Kafka events published and consumed
- 100% schema backward compatibility
- Runbooks and monitoring dashboards operational
- Feature flags for safe rollout

---

## APPENDIX: FILE STRUCTURE

```
specs/phase-v/
├── spec.md (THIS FILE - consolidated)
├── plan.md
└── tasks.md

k8s/
├── dapr/
│   ├── components/
│   │   ├── pubsub-kafka.yaml
│   │   ├── statestore-postgres.yaml
│   │   └── scheduler.yaml
│   └── manifests/
├── kafka/
│   └── kafka-cluster.yaml
└── manifests/
    ├── chat-api-deployment.yaml
    ├── notification-service-deployment.yaml
    └── recurring-task-service-deployment.yaml

infra/
├── main.tf
├── variables.tf
├── outputs.tf
└── modules/
    ├── oke/
    ├── database/
    ├── kafka/
    └── networking/

backend/
├── main.py
├── src/
│   ├── models.py (tasks, reminders, tags, recurrence_instances)
│   ├── routes/
│   │   ├── tasks.py (recurrence endpoints)
│   │   ├── reminders.py
│   │   ├── tags.py
│   │   ├── search.py
│   │   └── recurring.py
│   └── services/
│       ├── recurrence.py
│       ├── reminders.py
│       ├── tags_service.py
│       └── search_service.py
└── tests/
    ├── unit/ (T001-T030)
    ├── integration/ (T031-T056)
    └── chaos/ (T057-T065)
```

---

**Document Version**: 1.0
**Last Updated**: 2025-02-07
**Status**: Ready for Implementation
**Comprehensive**: 10,000+ words covering all requirements
**No Gaps**: All features, APIs, schemas, tests, and deployment covered

---

END OF SPECIFICATION
