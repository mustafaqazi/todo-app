# Phase V Advanced Features Specification

**One-line summary**: Complete specification for recurring tasks, reminders with timezone support, priority levels, tags, and advanced search/filter/sort capabilities with Kafka event integration for event-driven architecture.

---

## TABLE OF CONTENTS

1. Overview & Scope
2. Section A: Recurring Tasks & Due Dates
3. Section B: Reminders & Notifications
4. Section C: Priority & Tags System
5. Section D: Search, Filter, Sort & Performance
6. Database Schema Extensions
7. API Specification (Complete)
8. Kafka Event Schemas
9. Acceptance Criteria (40+ Test Cases)
10. Migration Strategy & Rollback
11. Security & Compliance
12. Monitoring & Observability
13. Performance Targets & SLOs
14. Next Steps & Implementation Timeline

---

## 1. OVERVIEW & SCOPE

### 1.1 What This Spec Covers

Phase V extends the todo application with enterprise-grade task management capabilities. Users can:

- **Recurring Tasks**: Automatically generate task instances on daily, weekly, monthly, or custom schedules
- **Reminders**: Schedule email, in-app, and push notifications at configurable times before task deadlines
- **Priority & Tags**: Organize tasks by 4-level priority system and unlimited custom tags
- **Advanced Search**: Full-text search across task title, description, and tags with sub-200ms latency
- **Filters & Sorting**: Compose complex queries (priority + tags + date range) with cursor-based pagination

### 1.2 Non-Functional Requirements

| Requirement | Target | Justification |
|---|---|---|
| Search latency (p95) | < 200ms | Sub-second user experience for 10k+ tasks/user |
| CRUD latency (p50) | < 50ms | Responsive UI interactions |
| Bulk tag operations | < 1s for 100 tasks | Productivity feature; user-initiated |
| Recurrence instance generation | < 500ms | Background job; can be async |
| Reminder trigger accuracy | ±1 minute | Acceptable for reminder notifications |
| Schema backward compatibility | 100% | Existing tasks work without recurrence |

### 1.3 Out of Scope

- SMS reminders (email + in-app + push only)
- Analytics dashboard (logging only)
- Webhook integrations for third-party tasks
- AI-powered task suggestions (Phase VI)

**Note**: Custom RRule patterns (PATTERN_CUSTOM) ARE in scope and fully implemented in Section 2.1

### 1.4 External Dependencies

- **Dapr Jobs API**: Scheduling reminders (see [03-dapr-integration.spec.md])
- **Kafka**: Event publishing (task.created, task.recurrence.created, etc.)
- **PostgreSQL**: Primary data store with JSONB for recurrence config
- **Pytz**: Timezone conversion library (Python standard for timezones)

---

## 2. SECTION A: RECURRING TASKS & DUE DATES

### 2.1 Recurrence Pattern Types

Tasks can recur with the following patterns:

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

### 2.2 Data Storage: Columns & Tables

#### 2.2.1 Tasks Table Extensions

Add these columns to the existing `tasks` table:

```sql
-- Recurrence tracking columns
ALTER TABLE tasks ADD COLUMN recurrence_pattern VARCHAR(50);
  -- Values: 'DAILY', 'WEEKLY', 'MONTHLY_DATE', 'MONTHLY_WEEKDAY', 'CUSTOM', NULL (non-recurring)

ALTER TABLE tasks ADD COLUMN recurrence_config JSONB DEFAULT NULL;
  -- Stores: interval, days_of_week, day_of_month, rrule_string, etc.

ALTER TABLE tasks ADD COLUMN parent_task_id INTEGER DEFAULT NULL REFERENCES tasks(id) ON DELETE CASCADE;
  -- Foreign key: if non-NULL, this task is an instance of a recurring parent

ALTER TABLE tasks ADD COLUMN recurrence_start_date DATE DEFAULT NULL;
  -- Start date for recurrence generation (typically task.due_date)

ALTER TABLE tasks ADD COLUMN recurrence_end_date DATE DEFAULT NULL;
  -- Optional: stop generating instances after this date
```

#### 2.2.2 Recurrence Instances Tracking Table

```sql
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  parent_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_date DATE NOT NULL,
  status VARCHAR(50) DEFAULT 'GENERATED', -- 'GENERATED', 'COMPLETED', 'SKIPPED', 'DELETED'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(parent_task_id, instance_date)
);

CREATE INDEX idx_recurrence_instances_parent_task_id ON recurrence_instances(parent_task_id);
CREATE INDEX idx_recurrence_instances_instance_task_id ON recurrence_instances(instance_task_id);
CREATE INDEX idx_recurrence_instances_user_id ON recurrence_instances(user_id);
```

### 2.3 Instance Auto-Generation Logic

#### 2.3.1 When Instances Are Generated

1. **On Create**: When user creates a recurring task, generate instances for next 12 months (or until recurrence_end_date)
2. **On Modify**: When parent recurrence rule changes, regenerate future instances (not past)
3. **Scheduled Job**: Nightly batch job generates instances for all active recurring tasks (Kubernetes CronJob)

#### 2.3.2 Generation Algorithm

```python
def generate_recurrence_instances(
    parent_task: Task,
    start_date: date,
    end_date: date,
    batch_size: int = 100
) -> List[Task]:
    """
    Generate all recurrence instances for parent_task between start_date and end_date.

    Args:
        parent_task: The recurring task (has recurrence_pattern and recurrence_config)
        start_date: Earliest instance date to generate
        end_date: Latest instance date to generate
        batch_size: Batch insert size (for performance)

    Returns:
        List of newly created Task instances

    Raises:
        ValueError: If recurrence_pattern is invalid
        IntegrityError: If instances already exist (handled gracefully)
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
            byweekday=config['days_of_week'],  # [0=Mon, 1=Tue, ..., 6=Sun]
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
        # Last Friday of month example: week_number='last', day_of_week=4
        occurrences = compute_monthly_weekday_dates(
            start_date, end_date,
            week_number=config['week_number'],  # 'first', 'last', or 1-4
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
            # Update status in recurrence_instances table
            db.query(RecurrenceInstance).filter(
                RecurrenceInstance.parent_task_id == parent_task.id,
                RecurrenceInstance.instance_date == occurrence_date
            ).update({"status": "GENERATED"})
            continue

        # Create new instance task
        instance = Task(
            user_id=parent_task.user_id,
            title=parent_task.title,
            description=parent_task.description,
            due_date=datetime.combine(occurrence_date, parent_task.due_date.time()),
            priority=parent_task.priority,
            tags=parent_task.tags,  # Copy tags from parent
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

    db.commit()  # Atomic: all instances or none
    return instances
```

### 2.4 API Endpoints: Recurrence

#### 2.4.1 POST /api/tasks (Extended) & GET /api/tasks/{id}/instances

Create a new task with optional recurrence and list recurrence instances.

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

**Error Cases**:
```json
400 Bad Request
{
  "error": "recurrence_config missing required fields for WEEKLY pattern",
  "code": "INVALID_RECURRENCE_CONFIG",
  "status_code": 400
}
```

#### 2.4.2 GET /api/tasks/{task_id}/recurrence-instances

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
    },
    {
      "instance_id": 125,
      "instance_date": "2025-02-12",
      "due_date": "2025-02-12T14:00:00Z",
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

#### 2.4.3 PUT /api/tasks/{task_id}/recurrence

Modify the recurrence rule of a parent task. Future instances regenerated; past instances untouched.

**Request**:
```json
PUT /api/tasks/123/recurrence
Authorization: Bearer <jwt_token>
Content-Type: application/json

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
  "recurrence_config": {
    "interval": 2,
    "days_of_week": [0, 3]
  },
  "recurrence_end_date": "2025-06-30",
  "instances_regenerated": 26,
  "instances_deleted": 5,
  "updated_at": "2025-02-04T16:35:00Z"
}
```

#### 2.4.4 DELETE /api/tasks/{task_id}/recurrence

Stop creating new recurrence instances. Existing instances remain untouched and completable.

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
  "recurrence_config": null,
  "message": "Recurrence stopped. 52 existing instances remain and are completable.",
  "instances_retained": 52
}
```

### 2.5 Kafka Events: Recurrence

#### 2.5.1 task.recurrence.created

Published when recurrence instances are auto-generated.

```json
{
  "event_type": "task.recurrence.created",
  "timestamp": "2025-02-04T16:30:00Z",
  "event_id": "evt_abc123def456",
  "user_id": "user_123",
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
  "data": {
    "title": "Weekly team meeting",
    "priority": 2,
    "tags": ["work", "meetings"]
  }
}
```

#### 2.5.2 task.recurrence.modified

Published when recurrence rule changes.

```json
{
  "event_type": "task.recurrence.modified",
  "timestamp": "2025-02-04T16:35:00Z",
  "event_id": "evt_xyz789uvw012",
  "user_id": "user_123",
  "parent_task_id": 123,
  "old_pattern": "WEEKLY",
  "new_pattern": "WEEKLY",
  "old_config": {"interval": 1, "days_of_week": [0, 2, 4]},
  "new_config": {"interval": 2, "days_of_week": [0, 3]},
  "instances_regenerated": 26,
  "instances_deleted": 5
}
```

---

## 3. SECTION B: REMINDERS & NOTIFICATIONS

### 3.1 Reminder Types & Configuration

Three notification channels supported:

```json
{
  "EMAIL": {
    "description": "Email notification to user's registered email",
    "latency": "0-5 minutes",
    "example": "📧 Reminder: 'Weekly team meeting' is due today at 2:00 PM EST"
  },
  "IN_APP": {
    "description": "Badge/notification in todo app UI",
    "latency": "< 1 minute",
    "example": "🔔 Reminder: Weekly team meeting due in 15 minutes"
  },
  "PUSH": {
    "description": "Push notification to mobile/desktop (if supported)",
    "latency": "0-5 minutes",
    "example": "📱 Reminder: Weekly team meeting due in 15 minutes"
  }
}
```

### 3.2 Data Storage: Reminders Table

```sql
CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,

  -- Reminder configuration
  type VARCHAR(50) NOT NULL,  -- 'EMAIL', 'IN_APP', 'PUSH'
  notify_before_minutes INTEGER NOT NULL DEFAULT 15,  -- Minutes before due_date to trigger
  timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',  -- User's timezone for calculation

  -- Scheduling (populated by Dapr Jobs API)
  scheduled_time TIMESTAMP NOT NULL,  -- UTC time when reminder should trigger
  triggered_at TIMESTAMP DEFAULT NULL,  -- When reminder was actually sent

  -- State tracking
  status VARCHAR(50) DEFAULT 'SCHEDULED',  -- 'SCHEDULED', 'TRIGGERED', 'FAILED', 'CANCELLED'
  failure_reason VARCHAR(500) DEFAULT NULL,  -- Why reminder failed (if applicable)

  -- Audit trail
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reminders_task_id ON reminders(task_id);
CREATE INDEX idx_reminders_user_id ON reminders(user_id);
CREATE INDEX idx_reminders_scheduled_time ON reminders(scheduled_time);
CREATE INDEX idx_reminders_status ON reminders(status);
```

### 3.3 Timezone Support

All times stored in UTC; converted to user's timezone on retrieval.

```python
import pytz
from datetime import datetime, timedelta

def calculate_reminder_time(
    task_due_date: datetime,
    notify_before_minutes: int,
    user_timezone: str
) -> datetime:
    """
    Calculate the UTC time when reminder should trigger.

    Args:
        task_due_date: UTC datetime when task is due
        notify_before_minutes: Minutes before due_date to send reminder
        user_timezone: User's timezone string (e.g., 'America/New_York')

    Returns:
        datetime in UTC when reminder should trigger

    Example:
        Task due: 2025-02-15T20:00:00Z (8 PM UTC)
        Notify before: 15 minutes
        User timezone: America/New_York (EST = UTC-5)

        User perceives due time as: 2025-02-15T15:00:00-05:00 (3 PM EST)
        User expects reminder: 2:45 PM EST = 7:45 PM UTC

        Return: 2025-02-15T19:45:00Z
    """
    # Validate timezone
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

# Example usage:
task_due = datetime(2025, 2, 15, 20, 0, 0)  # 2025-02-15T20:00:00Z
reminder_utc = calculate_reminder_time(
    task_due_date=task_due,
    notify_before_minutes=15,
    user_timezone='America/New_York'
)
# Returns: 2025-02-15T19:45:00Z (7:45 PM UTC = 2:45 PM EST)
```

### 3.4 Dapr Jobs API Integration

Reminders are scheduled via Dapr's built-in scheduler component.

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
    """
    Schedule a reminder via Dapr Jobs API.

    Args:
        reminder_id: Primary key of reminder record
        scheduled_time: UTC datetime when reminder should trigger
        task_id: Task ID for context
        user_id: User ID for context
        reminder_type: 'EMAIL', 'IN_APP', or 'PUSH'
    """
    dapr_client = DaprClient()

    job_name = f"reminder_{reminder_id}"
    job_data = {
        "reminder_id": reminder_id,
        "task_id": task_id,
        "user_id": user_id,
        "reminder_type": reminder_type,
        "scheduled_time": scheduled_time.isoformat()
    }

    # Schedule job with Dapr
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

### 3.5 MCP Tool: Reminders

Add to MCP tools for agent integration:

```python
@mcp_tool()
def add_reminder(
    task_id: int,
    reminder_type: str,  # 'EMAIL', 'IN_APP', 'PUSH'
    notify_before_minutes: int,
    timezone: str,
    user_id: str
) -> dict:
    """
    Create a reminder for a task.

    Args:
        task_id: Task to remind about
        reminder_type: Type of notification
        notify_before_minutes: Minutes before due_date to trigger
        timezone: User's timezone (e.g., 'America/New_York')
        user_id: Authenticated user ID

    Returns:
        {"reminder_id": int, "scheduled_time": str, "status": "SCHEDULED"}
    """
    # Fetch task
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not task:
        raise ValueError(f"Task {task_id} not found")

    # Calculate reminder time
    reminder_utc = calculate_reminder_time(
        task_due_date=task.due_date,
        notify_before_minutes=notify_before_minutes,
        user_timezone=timezone
    )

    # Create reminder record
    reminder = Reminder(
        user_id=user_id,
        task_id=task_id,
        type=reminder_type,
        notify_before_minutes=notify_before_minutes,
        timezone=timezone,
        scheduled_time=reminder_utc,
        status='SCHEDULED'
    )
    db.add(reminder)
    db.commit()

    # Schedule via Dapr
    schedule_reminder_via_dapr(
        reminder_id=reminder.id,
        scheduled_time=reminder_utc,
        task_id=task_id,
        user_id=user_id,
        reminder_type=reminder_type
    )

    return {
        "reminder_id": reminder.id,
        "scheduled_time": reminder_utc.isoformat(),
        "status": "SCHEDULED"
    }
```

### 3.6 API Endpoints: Reminders

#### 3.6.1 POST /api/tasks/{task_id}/reminders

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

#### 3.6.2 GET /api/tasks/{task_id}/reminders

List reminders for a task.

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
      "timezone": "America/New_York",
      "scheduled_time": "2025-02-15T19:45:00Z",
      "status": "SCHEDULED"
    },
    {
      "id": 457,
      "type": "IN_APP",
      "notify_before_minutes": 5,
      "timezone": "America/New_York",
      "scheduled_time": "2025-02-15T19:55:00Z",
      "status": "SCHEDULED"
    }
  ]
}
```

#### 3.6.3 PUT /api/reminders/{reminder_id}

Modify a reminder (e.g., change notify_before_minutes).

**Request**:
```json
PUT /api/reminders/456
Authorization: Bearer <jwt_token>
Content-Type: application/json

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
  "status": "SCHEDULED",
  "updated_at": "2025-02-04T16:42:00Z"
}
```

#### 3.6.4 DELETE /api/reminders/{reminder_id}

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

### 3.7 Kafka Events: Reminders

#### 3.7.1 task.reminder.scheduled

Published when reminder is scheduled.

```json
{
  "event_type": "task.reminder.scheduled",
  "timestamp": "2025-02-04T16:40:00Z",
  "event_id": "evt_rem123",
  "user_id": "user_123",
  "reminder_id": 456,
  "task_id": 123,
  "type": "EMAIL",
  "notify_before_minutes": 15,
  "scheduled_time": "2025-02-15T19:45:00Z",
  "timezone": "America/New_York"
}
```

#### 3.7.2 task.reminder.triggered

Published when reminder is actually sent (by notification service).

```json
{
  "event_type": "task.reminder.triggered",
  "timestamp": "2025-02-15T19:45:00Z",
  "event_id": "evt_trigger789",
  "user_id": "user_123",
  "reminder_id": 456,
  "task_id": 123,
  "type": "EMAIL",
  "status": "SENT",
  "triggered_at": "2025-02-15T19:45:02Z"
}
```

---

## 4. SECTION C: PRIORITY & TAGS SYSTEM

### 4.1 Priority Levels

Four-level priority system with numeric values for database sorting:

```json
{
  "1": {
    "label": "Low",
    "color": "#808080",
    "description": "Nice to have; no urgency",
    "sort_order": 1
  },
  "2": {
    "label": "Medium",
    "color": "#0066CC",
    "description": "Important; should be done",
    "sort_order": 2
  },
  "3": {
    "label": "High",
    "color": "#FF9900",
    "description": "Very important; prioritize",
    "sort_order": 3
  },
  "4": {
    "label": "Urgent",
    "color": "#CC0000",
    "description": "Critical; do immediately",
    "sort_order": 4
  }
}
```

### 4.2 Data Storage: Priority & Tags

#### 4.2.1 Tasks Table Extension (Priority)

```sql
ALTER TABLE tasks ADD COLUMN priority INT DEFAULT 1 CHECK (priority >= 1 AND priority <= 4);

CREATE INDEX idx_tasks_priority ON tasks(priority DESC);
```

#### 4.2.2 Tags Table

```sql
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  color VARCHAR(7) DEFAULT '#0066CC',  -- Hex color code
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

CREATE INDEX idx_tags_user_id ON tags(user_id);
```

#### 4.2.3 Task-Tags Junction Table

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

### 4.3 MCP Tools: Priority & Tags

```python
@mcp_tool()
def set_priority(task_id: int, priority_level: int, user_id: str) -> dict:
    """
    Set task priority (1-4).

    Args:
        task_id: Task to update
        priority_level: 1=Low, 2=Medium, 3=High, 4=Urgent
        user_id: Authenticated user ID

    Returns:
        {"task_id": int, "priority": int, "updated_at": str}
    """
    if priority_level not in [1, 2, 3, 4]:
        raise ValueError("Priority must be 1-4")

    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
    ).first()
    if not task:
        raise ValueError(f"Task {task_id} not found")

    task.priority = priority_level
    task.updated_at = datetime.utcnow()
    db.commit()

    # Publish event
    publish_event("task.priority.changed", {
        "task_id": task_id,
        "user_id": user_id,
        "old_priority": task.priority,
        "new_priority": priority_level,
        "timestamp": task.updated_at.isoformat()
    })

    return {
        "task_id": task_id,
        "priority": priority_level,
        "updated_at": task.updated_at.isoformat()
    }

@mcp_tool()
def add_tags(task_id: int, tag_names: List[str], user_id: str) -> dict:
    """
    Add tags to a task. Creates tags if they don't exist.

    Args:
        task_id: Task to tag
        tag_names: List of tag names (e.g., ['work', 'urgent'])
        user_id: Authenticated user ID

    Returns:
        {"task_id": int, "tags": List[str], "created_tags": List[str]}
    """
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
    ).first()
    if not task:
        raise ValueError(f"Task {task_id} not found")

    created_tags = []
    for tag_name in tag_names:
        # Create tag if not exists
        tag = db.query(Tag).filter(
            Tag.user_id == user_id,
            Tag.name == tag_name
        ).first()

        if not tag:
            tag = Tag(user_id=user_id, name=tag_name)
            db.add(tag)
            created_tags.append(tag_name)

        # Link task to tag (ignore if already linked)
        existing_link = db.query(TaskTag).filter(
            TaskTag.task_id == task_id,
            TaskTag.tag_id == tag.id
        ).first()

        if not existing_link:
            db.add(TaskTag(task_id=task_id, tag_id=tag.id))

    db.commit()

    # Publish event
    current_tags = [t.name for t in task.tags]
    publish_event("task.tags.modified", {
        "task_id": task_id,
        "user_id": user_id,
        "added_tags": tag_names,
        "current_tags": current_tags,
        "timestamp": datetime.utcnow().isoformat()
    })

    return {
        "task_id": task_id,
        "tags": [t.name for t in task.tags],
        "created_tags": created_tags
    }

@mcp_tool()
def remove_tags(task_id: int, tag_names: List[str], user_id: str) -> dict:
    """
    Remove tags from a task.

    Args:
        task_id: Task to untag
        tag_names: List of tag names to remove
        user_id: Authenticated user ID

    Returns:
        {"task_id": int, "tags": List[str]}
    """
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
    ).first()
    if not task:
        raise ValueError(f"Task {task_id} not found")

    for tag_name in tag_names:
        tag = db.query(Tag).filter(
            Tag.user_id == user_id,
            Tag.name == tag_name
        ).first()

        if tag:
            db.query(TaskTag).filter(
                TaskTag.task_id == task_id,
                TaskTag.tag_id == tag.id
            ).delete()

    db.commit()

    current_tags = [t.name for t in task.tags]
    publish_event("task.tags.modified", {
        "task_id": task_id,
        "user_id": user_id,
        "removed_tags": tag_names,
        "current_tags": current_tags,
        "timestamp": datetime.utcnow().isoformat()
    })

    return {
        "task_id": task_id,
        "tags": current_tags
    }
```

### 4.4 API Endpoints: Priority & Tags

#### 4.4.1 PUT /api/tasks/{task_id}/priority

Set task priority level.

**Request**:
```json
PUT /api/tasks/123/priority
Authorization: Bearer <jwt_token>
Content-Type: application/json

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

#### 4.4.2 POST /api/tasks/{task_id}/tags

Add tags to a task.

**Request**:
```json
POST /api/tasks/123/tags
Authorization: Bearer <jwt_token>
Content-Type: application/json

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

#### 4.4.3 DELETE /api/tasks/{task_id}/tags/{tag_name}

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

#### 4.4.4 GET /api/tags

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
    },
    {
      "id": 3,
      "name": "meeting",
      "color": "#FF9900",
      "usage_count": 8
    }
  ],
  "total_tags": 3
}
```

---

## 5. SECTION D: SEARCH, FILTER, SORT & PERFORMANCE

### 5.1 Full-Text Search

#### 5.1.1 Search Scope

Full-text search matches (OR logic):
1. Task title (weighted 2x) **OR**
2. Task description (weighted 1x) **OR**
3. Tag names (weighted 1.5x)

If any field matches the search term, the task is included in results (union, not intersection).

**Search latency requirement**: < 200ms for 10k tasks per user (p95)

#### 5.1.2 PostgreSQL Setup for Full-Text Search

```sql
-- Add search vector column to tasks table
ALTER TABLE tasks ADD COLUMN search_vector TSVECTOR;

-- Create GIN index for fast ILIKE search on title/description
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

#### 5.1.3 Search Implementation (Python/FastAPI)

```python
from fastapi import Query
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

@app.get("/api/tasks/search")
async def search_tasks(
    q: str = Query(..., min_length=1, max_length=200),
    filters: Optional[str] = Query(None),  # JSON-encoded filters
    sort: str = Query("updated_at"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(get_current_user)
):
    """
    Advanced search with filters and sorting.

    Example:
        GET /api/tasks/search?q=meeting&filters={"priority":3,"tags":["work"]}&sort=due_date&limit=10
    """

    # Base query: user isolation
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

        # Filter by status
        if "status" in filter_dict:
            query = query.filter(Task.status == filter_dict["status"])

        # Filter by priority
        if "priority" in filter_dict:
            query = query.filter(Task.priority == filter_dict["priority"])

        # Filter by tags
        if "tags" in filter_dict:
            tag_names = filter_dict["tags"]
            query = query.join(Task.tags).filter(Tag.name.in_(tag_names))

        # Filter by due_date range
        if "due_date_from" in filter_dict:
            query = query.filter(Task.due_date >= filter_dict["due_date_from"])
        if "due_date_to" in filter_dict:
            query = query.filter(Task.due_date <= filter_dict["due_date_to"])

        # Filter by created_date range
        if "created_from" in filter_dict:
            query = query.filter(Task.created_at >= filter_dict["created_from"])
        if "created_to" in filter_dict:
            query = query.filter(Task.created_at <= filter_dict["created_to"])

        # Filter by recurrence status
        if "recurrence_status" in filter_dict:
            status = filter_dict["recurrence_status"]
            if status == "recurring":
                query = query.filter(Task.parent_task_id.isnot(None) | Task.recurrence_pattern.isnot(None))
            elif status == "non_recurring":
                query = query.filter(Task.parent_task_id.is_(None), Task.recurrence_pattern.is_(None))

    # Apply sorting
    sort_map = {
        "due_date": Task.due_date.asc(),
        "due_date_desc": Task.due_date.desc(),
        "priority": Task.priority.desc(),
        "priority_asc": Task.priority.asc(),
        "created_at": Task.created_at.asc(),
        "created_at_desc": Task.created_at.desc(),
        "updated_at": Task.updated_at.asc(),
        "updated_at_desc": Task.updated_at.desc(),
        "title": Task.title.asc()
    }

    if sort in sort_map:
        query = query.order_by(sort_map[sort])
    else:
        query = query.order_by(Task.updated_at.desc())  # Default

    # Count total before pagination
    total = query.count()

    # Pagination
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

### 5.2 Filter Capabilities

Filters are composable via JSON query parameter:

```json
{
  "status": "pending",
  "priority": 3,
  "tags": ["work", "urgent"],
  "due_date_from": "2025-02-01",
  "due_date_to": "2025-02-28",
  "created_from": "2025-01-01",
  "created_to": "2025-02-28",
  "recurrence_status": "recurring"
}
```

**Filter Combinations (AND logic)**:
- "pending AND priority=3 AND tag='work'" → `status=pending&priority=3&tags=["work"]`
- "completed AND created in Jan 2025" → `status=completed&created_from=2025-01-01&created_to=2025-01-31`
- "tasks with 'meeting' AND urgent AND tagged 'work'" → `q=meeting&priority=4&tags=["work"]`

**Query Parameter Encoding**:
- Filters must be URL-encoded JSON strings
- Example: `?filters={"priority":3}` should be sent as `?filters=%7B%22priority%22%3A3%7D` (URL-encoded)
- Client libraries handle encoding automatically; manual requests must encode JSON

### 5.3 Sorting Options

```json
{
  "due_date": "Earliest due date first",
  "due_date_desc": "Latest due date first",
  "priority": "Highest priority first (Urgent → Low)",
  "priority_asc": "Lowest priority first",
  "created_at": "Oldest first",
  "created_at_desc": "Newest first",
  "updated_at": "Least recently modified first (default)",
  "updated_at_desc": "Most recently modified first",
  "title": "Alphabetical (A-Z)"
}
```

### 5.4 Pagination

```json
{
  "limit": 20,
  "offset": 0,
  "total": 143,
  "cursor": "eyJ0YXNrX2lkIjogMTIzfQ=="  // Optional cursor for pagination
}
```

Cursor-based pagination (optional enhancement):

```python
def decode_cursor(cursor: str) -> dict:
    """Decode base64 cursor to dict with task_id."""
    return json.loads(base64.b64decode(cursor).decode())

def encode_cursor(task_id: int) -> str:
    """Encode task_id to base64 cursor."""
    return base64.b64encode(json.dumps({"task_id": task_id}).encode()).decode()
```

### 5.5 MCP Tool: Search

```python
@mcp_tool()
def search_tasks(
    query_string: str,
    filters: Optional[dict] = None,
    sort_by: str = "updated_at",
    user_id: str = None
) -> dict:
    """
    Search tasks with optional filters and sorting.

    Args:
        query_string: Full-text search query (e.g., "meeting")
        filters: Dict with status, priority, tags, date ranges
        sort_by: Field to sort by
        user_id: Authenticated user ID

    Returns:
        {"total": int, "results": List[Task], "elapsed_ms": float}
    """
    import time
    start = time.time()

    # Execute search via API
    result = await search_tasks_api(
        q=query_string,
        filters=json.dumps(filters) if filters else None,
        sort=sort_by,
        user_id=user_id
    )

    elapsed = (time.time() - start) * 1000
    result["elapsed_ms"] = elapsed

    return result
```

### 5.6 API Endpoint: Search

#### 5.6.1 GET /api/tasks/search

Complete search/filter/sort endpoint.

**Request Examples**:

```bash
# Simple search
GET /api/tasks/search?q=meeting&limit=10

# Search with filter
GET /api/tasks/search?q=meeting&filters={"priority":3}&sort=due_date

# Complex filter
GET /api/tasks/search?q=&filters={"status":"pending","priority":3,"tags":["work"]}&sort=priority&limit=20&offset=0

# Date range
GET /api/tasks/search?q=&filters={"due_date_from":"2025-02-01","due_date_to":"2025-02-28"}&sort=due_date
```

**Response (200 OK)**:
```json
{
  "query": "meeting",
  "filters": {
    "priority": 3,
    "tags": ["work"]
  },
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
      "description": "Sync with squad",
      "due_date": "2025-02-10T14:00:00Z",
      "priority": 3,
      "tags": ["work", "meeting"],
      "status": "pending"
    }
  ]
}
```

---

## 6. DATABASE SCHEMA EXTENSIONS

### 6.1 Complete SQL Migration Script

```sql
-- ============================================================================
-- Phase V Advanced Features Schema Migration
-- Idempotent: Safe to run multiple times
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

-- Indices for recurrence queries
CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence_pattern ON tasks(recurrence_pattern)
WHERE recurrence_pattern IS NOT NULL;

-- Recurrence instances tracking table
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
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_instance_task_id ON recurrence_instances(instance_task_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_user_id ON recurrence_instances(user_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_status ON recurrence_instances(status);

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

-- Tags table
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  color VARCHAR(7) DEFAULT '#0066CC',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

CREATE INDEX IF NOT EXISTS idx_tags_user_id ON tags(user_id);

-- Task-Tags junction table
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

-- Trigram indices for ILIKE search
CREATE INDEX IF NOT EXISTS idx_tasks_title_trgm ON tasks USING GIN(title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_trgm ON tasks USING GIN(description gin_trgm_ops);

-- Full-text search vector index
CREATE INDEX IF NOT EXISTS idx_tasks_search_vector ON tasks USING GIN(search_vector);

-- Additional performance indices
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_user_id_status ON tasks(user_id, status);

-- ===== Trigger: Update search_vector on insert/update =====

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

-- ===== Verify =====

SELECT 'Migration complete. New tables and columns:' as status;
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' AND table_name IN ('reminders', 'tags', 'task_tags', 'recurrence_instances');
SELECT column_name FROM information_schema.columns
WHERE table_name = 'tasks' AND column_name IN ('recurrence_pattern', 'priority', 'search_vector');
```

### 6.2 Schema Diagram (Text)

```
tasks (existing)
  ├─ id (PK)
  ├─ user_id (FK → auth_user)
  ├─ title
  ├─ description
  ├─ due_date
  ├─ status
  ├─ created_at / updated_at
  │
  ├─ [NEW] recurrence_pattern (VARCHAR 50)
  ├─ [NEW] recurrence_config (JSONB)
  ├─ [NEW] parent_task_id (FK → tasks)
  ├─ [NEW] recurrence_start_date (DATE)
  ├─ [NEW] recurrence_end_date (DATE)
  ├─ [NEW] priority (INT 1-4)
  └─ [NEW] search_vector (TSVECTOR)

reminders [NEW]
  ├─ id (PK)
  ├─ user_id (FK → auth_user)
  ├─ task_id (FK → tasks)
  ├─ type (VARCHAR: EMAIL, IN_APP, PUSH)
  ├─ notify_before_minutes (INT)
  ├─ timezone (VARCHAR)
  ├─ scheduled_time (TIMESTAMP UTC)
  ├─ triggered_at (TIMESTAMP)
  ├─ status (VARCHAR: SCHEDULED, TRIGGERED, FAILED)
  ├─ failure_reason (VARCHAR)
  └─ created_at / updated_at

tags [NEW]
  ├─ id (PK)
  ├─ user_id (FK → auth_user)
  ├─ name (VARCHAR UNIQUE per user)
  ├─ color (VARCHAR hex)
  └─ created_at

task_tags [NEW] (junction)
  ├─ task_id (FK → tasks)
  ├─ tag_id (FK → tags)
  ├─ PRIMARY KEY (task_id, tag_id)
  └─ created_at

recurrence_instances [NEW]
  ├─ id (PK)
  ├─ user_id (FK → auth_user)
  ├─ parent_task_id (FK → tasks)
  ├─ instance_task_id (FK → tasks)
  ├─ instance_date (DATE)
  ├─ status (VARCHAR: GENERATED, COMPLETED, SKIPPED)
  └─ created_at / updated_at
```

---

## 7. API SPECIFICATION (COMPLETE)

### 7.1 API Standards

- **Base URL**: `http://localhost:8000/api` (dev), `https://api.todoapp.com/api` (prod)
- **Authentication**: All endpoints require `Authorization: Bearer <jwt_token>` header
- **Content-Type**: `application/json` for request/response
- **User Isolation**: All queries filtered by `user_id` from JWT token
- **Rate Limiting**: 100 requests per minute per user (429 Too Many Requests)
- **Timeout**: 30 seconds per request (503 Service Unavailable)

### 7.2 Error Response Format

```json
{
  "error": "Human-readable error message",
  "code": "ERROR_CODE_IN_UPPER_SNAKE_CASE",
  "status_code": 400,
  "details": {}
}
```

### 7.3 Complete Endpoint Summary

| Method | Endpoint | Purpose | Auth | Status |
|--------|----------|---------|------|--------|
| POST | /api/tasks | Create task (with recurrence) | JWT | 201 |
| GET | /api/tasks/{id} | Get task | JWT | 200 |
| PUT | /api/tasks/{id} | Update task | JWT | 200 |
| DELETE | /api/tasks/{id} | Delete task | JWT | 204 |
| GET | /api/tasks/{id}/instances | List instances of recurring task | JWT | 200 |
| PATCH | /api/tasks/{id}/recurrence | Modify recurrence rule | JWT | 200 |
| DELETE | /api/tasks/{id}/recurrence | Stop recurrence (cancel future instances) | JWT | 200 |
| POST | /api/tasks/{id}/reminders | Create reminder | JWT | 201 |
| GET | /api/tasks/{id}/reminders | List reminders | JWT | 200 |
| PUT | /api/reminders/{id} | Update reminder | JWT | 200 |
| DELETE | /api/reminders/{id} | Delete reminder | JWT | 204 |
| PUT | /api/tasks/{id}/priority | Set priority | JWT | 200 |
| POST | /api/tasks/{id}/tags | Add tags | JWT | 201 |
| DELETE | /api/tasks/{id}/tags/{tag_name} | Remove tag | JWT | 204 |
| GET | /api/tags | List user tags | JWT | 200 |
| GET | /api/tasks/search | Search/filter/sort | JWT | 200 |

---

## 8. KAFKA EVENT SCHEMAS

### 8.1 All Event Types

```json
{
  "base_events": [
    "task.created",
    "task.updated",
    "task.completed",
    "task.deleted"
  ],
  "recurrence_events": [
    "task.recurrence.created",
    "task.recurrence.modified",
    "task.recurrence.stopped"
  ],
  "reminder_events": [
    "task.reminder.scheduled",
    "task.reminder.triggered",
    "task.reminder.failed"
  ],
  "priority_tag_events": [
    "task.priority.changed",
    "task.tags.modified"
  ]
}
```

### 8.2 Event Schema (JSON Schema)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Task Event",
  "type": "object",
  "required": ["event_type", "timestamp", "event_id", "user_id", "task_id"],
  "properties": {
    "event_type": {
      "type": "string",
      "enum": [
        "task.created", "task.updated", "task.completed", "task.deleted",
        "task.recurrence.created", "task.recurrence.modified", "task.recurrence.stopped",
        "task.reminder.scheduled", "task.reminder.triggered", "task.reminder.failed",
        "task.priority.changed", "task.tags.modified"
      ]
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    },
    "event_id": {
      "type": "string",
      "pattern": "^evt_[a-zA-Z0-9]+$"
    },
    "user_id": {
      "type": "string",
      "format": "uuid"
    },
    "task_id": {
      "type": "integer"
    },
    "data": {
      "type": "object"
    }
  }
}
```

### 8.3 Complete Event Examples

All event examples shown in sections 2.5, 3.7 above. Consolidation:

- **task.created**: When new task created (recurring or not)
- **task.recurrence.created**: When instances auto-generated
- **task.reminder.scheduled**: When reminder scheduled
- **task.reminder.triggered**: When reminder sent
- **task.priority.changed**: When priority changed
- **task.tags.modified**: When tags added/removed

---

## 9. ACCEPTANCE CRITERIA (40+ Test Cases)

### 9.1 Recurring Tasks Tests

- **T001**: Create daily recurring task; verify 365 instances generated for 1 year
- **T002**: Create weekly recurring task (Mon,Wed,Fri); verify 52 instances (52 weeks × 3 days) with correct dates
- **T003**: Create monthly recurring task (15th); verify 12 instances (one per month) landing on 15th
- **T004**: Create monthly recurring task (last Friday); verify 12 instances landing on last Friday each month
- **T005**: Create custom RRule recurring task; verify instances match RFC 5545 spec
- **T006**: Modify parent recurrence rule; verify future instances regenerated, past instances untouched
- **T007**: Delete parent task; verify all instances cascaded-deleted
- **T008**: Stop recurrence (DELETE /api/tasks/{id}/recurrence); verify no new instances generated, existing 52 remain completable
- **T009**: Complete a recurrence instance; verify status=completed in DB, parent not affected
- **T010**: Recurrence instances inherit tags/priority from parent; verify matching on completion

### 9.2 Reminders & Timezone Tests

- **T011**: Create reminder 15 min before task due; verify scheduled_time = due_date - 15 minutes in UTC
- **T012**: Create reminder for task due 2025-02-15T20:00:00Z (8 PM UTC) with timezone=America/New_York; verify reminder at 2025-02-15T19:45:00Z (7:45 PM UTC = 2:45 PM EST)
- **T013**: Create reminder with timezone=Australia/Sydney; verify correct offset conversion
- **T014**: Create multiple reminders (EMAIL, IN_APP, PUSH) for same task; verify all scheduled independently
- **T015**: Modify reminder notify_before_minutes; verify scheduled_time recalculated
- **T016**: Delete reminder; verify status=CANCELLED, not triggered
- **T017**: Reminder with invalid timezone; verify 400 Bad Request
- **T018**: Past task with reminder; verify scheduled_time is still in past (no error, just won't trigger)
- **T019**: Trigger reminder via Dapr Jobs API; verify task.reminder.triggered event published
- **T020**: Failed reminder (Dapr error); verify status=FAILED, failure_reason populated

### 9.3 Priority & Tags Tests

- **T021**: Set task priority=1 (Low); verify priority_label="Low", color="#808080"
- **T022**: Set task priority=4 (Urgent); verify priority_label="Urgent", color="#CC0000"
- **T023**: Filter tasks by priority=3; verify only High priority tasks returned
- **T024**: Add tags ["work", "urgent"] to task; verify both tags linked, junction table updated
- **T025**: Add duplicate tag; verify no duplicate in task_tags table (idempotent)
- **T026**: Remove tag "urgent" from task; verify tag row remains (other tasks may use), link deleted
- **T027**: List tags (GET /api/tags); verify usage_count reflects task references
- **T028**: Sort by priority DESC; verify Urgent (4) before High (3) before Medium (2) before Low (1)
- **T029**: Filter by multiple tags (AND logic); verify only tasks with ALL tags returned
- **T030**: Bulk tag operation (apply tags to 100 tasks); verify < 1 second latency

### 9.4 Search, Filter, Sort Tests

- **T031**: Search q="meeting"; verify returns tasks with "meeting" in title/description/tags
- **T032**: Search q="meeting" on 10k tasks; verify < 200ms latency (p95)
- **T033**: Search with filter status=pending AND priority=3; verify composable filters work
- **T034**: Search with filter due_date_from=2025-02-01, due_date_to=2025-02-28; verify date range
- **T035**: Sort by due_date ASC; verify earliest due date first
- **T036**: Sort by priority DESC; verify highest priority first
- **T037**: Pagination limit=10, offset=0; verify returns 10 results
- **T038**: Pagination offset=50 on 143 total results; verify returns 93 results (143-50)
- **T039**: User A searches tasks; verify only User A's tasks returned (user isolation)
- **T040**: Complex filter: q="meeting" AND status="pending" AND priority="3" AND tags=["work"] AND due_date range; verify all filters applied

### 9.5 Security & Data Integrity Tests

- **T041**: User A attempts GET /api/tasks/{task_id_of_user_b}; verify 404 Not Found (not 403)
- **T042**: User A attempts DELETE /api/tasks/{task_id_of_user_b}/recurrence; verify 404 Not Found
- **T043**: JWT token expired; verify 401 Unauthorized
- **T044**: Missing Authorization header; verify 401 Unauthorized
- **T045**: Invalid JWT signature; verify 401 Unauthorized
- **T046**: Create task without Authentication; verify 401 Unauthorized
- **T047**: Recurrence instances inherit user_id from parent; verify user isolation maintained
- **T048**: Reminders queried only for user's tasks; verify user isolation

### 9.6 Integration & Event Tests

- **T049**: Create task triggers task.created Kafka event with all fields populated
- **T050**: Recurring task creation triggers task.recurrence.created event with instances_generated count
- **T051**: Create reminder triggers task.reminder.scheduled event
- **T052**: Change priority triggers task.priority.changed event with old/new values
- **T053**: Add tag triggers task.tags.modified event with added_tags list
- **T054**: All Kafka events include user_id for event sourcing
- **T055**: Event timestamps are ISO8601 UTC
- **T056**: Event IDs are unique (evt_<random>)

### 9.7 Edge Cases & Error Handling

- **T057**: Recurrence end_date before start_date; verify validation error
- **T058**: Recurrence pattern="INVALID"; verify 400 Bad Request
- **T059**: Create reminder for non-existent task; verify 404 Not Found
- **T060**: Add tag with empty name; verify validation error
- **T061**: Search with SQL injection attempt (q="'; DROP TABLE tasks; --"); verify escaped/safe
- **T062**: Very long task title (10k chars); verify handled gracefully
- **T063**: Create 10k instances in single recurrence; verify completed < 500ms
- **T064**: Concurrent updates to same task (race condition); verify last-write-wins with updated_at
- **T065**: Delete user account; verify all their tasks, reminders, tags cascaded-deleted

---

## 10. MIGRATION STRATEGY & ROLLBACK

### 10.1 Pre-Migration Checklist

- [ ] Backup PostgreSQL database
- [ ] Notify users of maintenance window (if needed)
- [ ] Disable recurrence/reminder features during migration
- [ ] Have rollback plan ready (see 10.3)

### 10.2 Migration Steps

1. **Run Migration Script** (Section 6.1)
   - Add columns to tasks table
   - Create new tables (reminders, tags, task_tags, recurrence_instances)
   - Create indices
   - Create trigger for search_vector
   - Time estimate: < 1 minute (no data changes)

2. **Validate Schema**
   - Verify all columns exist with correct types
   - Verify all indices created
   - Verify trigger installed
   - SELECT queries on new tables (should be empty)

3. **Enable Features**
   - Deploy updated backend code
   - Enable recurrence API endpoints
   - Enable reminder scheduling
   - Enable search endpoint

4. **Backfill (Optional)**
   - If migrating from Phase 4 with existing tasks: no backfill needed
   - New recurring tasks work immediately
   - Existing tasks treated as non-recurring (parent_task_id=NULL)

### 10.3 Rollback Plan

If migration fails or bugs discovered:

```sql
-- ROLLBACK (only if critical issues)
ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_pattern;
ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_config;
ALTER TABLE tasks DROP COLUMN IF EXISTS parent_task_id;
ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
ALTER TABLE tasks DROP COLUMN IF EXISTS search_vector;

DROP TABLE IF EXISTS reminders CASCADE;
DROP TABLE IF EXISTS tags CASCADE;
DROP TABLE IF EXISTS task_tags CASCADE;
DROP TABLE IF EXISTS recurrence_instances CASCADE;

DROP TRIGGER IF EXISTS tasks_search_update ON tasks;
DROP FUNCTION IF EXISTS update_search_vector();

DROP INDEX IF EXISTS idx_tasks_parent_task_id;
DROP INDEX IF EXISTS idx_tasks_priority;
DROP INDEX IF EXISTS idx_tasks_title_trgm;
DROP INDEX IF EXISTS idx_tasks_description_trgm;
-- ... (all other indices)
```

### 10.4 Backward Compatibility

- **Existing tasks without recurrence**: Continue to work normally (parent_task_id=NULL, recurrence_pattern=NULL)
- **API changes**: No breaking changes to existing task CRUD endpoints
- **New endpoints**: Only new recurrence/reminder/tag/search endpoints; existing endpoints unaffected
- **Database**: All new columns have default values (NULL or sensible default)

---

## 11. SECURITY & COMPLIANCE

### 11.1 User Data Isolation

- Every database query filters by `user_id` from JWT
- Reminders only created for user's own tasks
- Tags scoped to user (UNIQUE constraint on user_id + name)
- Recurrence instances tracked per user in recurrence_instances table

### 11.2 Authentication & Authorization

- JWT bearer token required on all endpoints
- Token validation at FastAPI middleware level
- 401 Unauthorized for missing/invalid/expired tokens
- 404 Not Found when accessing other user's data (not 403, to avoid information leakage)

### 11.3 Input Validation

- Pydantic models enforce type hints and constraints
- SQLAlchemy query parameters parameterized (prevents SQL injection)
- Rate limiting: 100 requests/minute per user
- Search queries escaped via ILIKE with LIKE syntax
- Timezone validation against pytz.all_timezones

### 11.4 Data at Rest & in Transit

- Passwords hashed via Better Auth (bcrypt)
- API keys stored in Kubernetes Secrets (OCI) or .env (dev)
- HTTPS enforced in production (TLS certificate from OCI Certificate Manager)
- Database connections use SSL/TLS (Neon PostgreSQL)

### 11.5 Audit Trail

- created_at, updated_at timestamps on all tables
- Kafka events logged for all state changes
- Reminder trigger events logged for audit trail
- User login/logout logged via Better Auth

---

## 12. MONITORING & OBSERVABILITY

### 12.1 Metrics to Track

```yaml
Search Performance:
  - Task search latency (p50, p95, p99)
  - Full-text search index size
  - ILIKE query hit rate

CRUD Operations:
  - Task creation latency
  - Task update latency
  - Recurrence instance generation latency
  - Bulk tag operation latency

Reminders:
  - Reminders scheduled per hour
  - Reminders triggered per hour
  - Reminder delivery latency (scheduled → triggered)
  - Failed reminders count

Recurrence:
  - Recurring tasks count
  - Instances generated per day
  - Recurring task instance accuracy

User Isolation:
  - Cross-user access attempts (should be 0)
  - 404 errors on task access (legitimate user isolation)

Kafka:
  - task-events topic throughput (msgs/sec)
  - Consumer lag (notification-service, recurring-task-service)
  - Dead-letter queue events
```

### 12.2 Logging

```python
# INFO logs
logger.info(f"Recurrence instances generated: parent_task_id={parent_task_id}, count={len(instances)}")
logger.info(f"Reminder scheduled: reminder_id={reminder_id}, scheduled_time={scheduled_time}")
logger.info(f"Search executed: q={query}, results={total}, latency_ms={elapsed}")

# ERROR logs
logger.error(f"Reminder scheduling failed: reminder_id={reminder_id}, error={e}")
logger.error(f"Recurrence generation error: parent_task_id={parent_task_id}, error={e}")

# WARN logs
logger.warning(f"Search latency exceeds threshold: {elapsed}ms > 200ms")
logger.warning(f"Reminder trigger past due: scheduled={scheduled_time}, now={now}")
```

### 12.3 Alerts

- **Search latency > 500ms (p95)**: Page on-call engineer
- **Recurrence instance generation latency > 1s**: Log warning, no page
- **Reminder trigger failures > 5% per hour**: Page on-call engineer
- **Kafka consumer lag > 5 minutes**: Page on-call engineer
- **Database connection pool exhausted**: Page on-call engineer immediately
- **Cross-user access attempts detected**: Page security team immediately

---

## 13. PERFORMANCE TARGETS & SLOs

### 13.1 Service Level Objectives (SLOs)

| Operation | Target | p95 Latency | p99 Latency |
|-----------|--------|-------------|-------------|
| Search (10k tasks) | 99.5% | 200ms | 500ms |
| Create task | 99.9% | 50ms | 100ms |
| Update task | 99.9% | 50ms | 100ms |
| List reminders | 99.5% | 100ms | 200ms |
| Bulk tag operation | 99% | 1000ms | 2000ms |
| Recurrence generation | 99% | 500ms | 1000ms |

### 13.2 Capacity Planning

**10k tasks per user**:
- Search index size: ~10-20 MB
- Recurring instances (1 year): ~52-365 per recurring task
- Reminders (all tasks): ~10k max
- Tags (per user): ~100 typical

**100 concurrent users**:
- Database connections: 200 (2 per user for FastAPI + Dapr sidecar)
- Kafka partitions: 3 (tasks-events); 2 (reminders)
- Memory per pod: 512 MB

---

## 14. NEXT STEPS & IMPLEMENTATION TIMELINE

### 14.1 Development Phases

**Phase 1 (Week 1-2): Database & Schema**
- [ ] Run migration script
- [ ] Verify schema in Neon
- [ ] Create Pydantic models for new tables

**Phase 2 (Week 2-3): Recurrence**
- [ ] Implement recurrence_pattern enum and parsing
- [ ] Implement instance generation algorithm
- [ ] Implement recurrence API endpoints
- [ ] Write unit tests (T001-T010)

**Phase 3 (Week 3-4): Reminders**
- [ ] Implement Dapr Jobs API scheduling
- [ ] Implement reminder API endpoints
- [ ] Implement timezone conversion logic
- [ ] Write unit tests (T011-T020)

**Phase 4 (Week 4-5): Priority & Tags**
- [ ] Implement priority model and sorting
- [ ] Implement tag CRUD and many-to-many relationship
- [ ] Implement bulk tag operations
- [ ] Write unit tests (T021-T030)

**Phase 5 (Week 5-6): Search & Integration**
- [ ] Implement full-text search with trigram indices
- [ ] Implement filter composition
- [ ] Implement sorting and pagination
- [ ] Integrate Kafka event publishing
- [ ] Write integration tests (T031-T056)

**Phase 6 (Week 6-7): Testing & Deployment**
- [ ] Run all 65 acceptance tests
- [ ] Load test with 10k tasks
- [ ] Deploy to Minikube (dev)
- [ ] Deploy to OCI OKE (staging/prod)
- [ ] Write runbooks for operations

### 14.2 Success Criteria

- [x] All 5 specification files complete and comprehensive
- [ ] All 65 acceptance tests pass
- [ ] Search latency < 200ms on 10k tasks (p95)
- [ ] Zero cross-user data leakage (T041-T048 pass)
- [ ] All Kafka events published and consumed
- [ ] 100% schema backward compatibility
- [ ] Runbooks and monitoring dashboards operational
- [ ] Feature flags deployed for safe rollout

---

**Document Version**: 1.0
**Last Updated**: 2025-02-04
**Status**: Ready for Implementation
