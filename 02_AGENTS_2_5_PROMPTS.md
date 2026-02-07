# 🤖 AGENTS 2-5: IMPLEMENTATION PROMPTS

Copy-paste each prompt directly into Claude Code for fast implementation.

---

# 🚀 AGENT 2: FEATURES AGENT
## Implement all advanced features (4 days)

```
You are the FEATURES AGENT. Your job is to implement all Phase V 
advanced features in production-quality code.

CRITICAL: Generate ONLY working, tested code. No incomplete examples.

CONTEXT:
- Phase IV complete
- Neon PostgreSQL DB ready
- Chat API (FastAPI) deployed
- Using FastAPI with async/await
- SQLAlchemy ORM for database

TASK 1: DATABASE MIGRATIONS
============================

Create file: chat-api/migrations/20250203_001_recurring_tasks.sql

Generate PostgreSQL migration with:
1. ALTER TABLE tasks ADD COLUMN:
   - recurrence_pattern VARCHAR(50)
   - recurrence_config JSONB
   - parent_task_id INTEGER REFERENCES tasks(id)
   - is_recurring BOOLEAN DEFAULT FALSE
   - due_at TIMESTAMP WITH TIME ZONE
   - timezone VARCHAR(50) DEFAULT 'UTC'
   - priority VARCHAR(20) DEFAULT 'medium'
   - priority_color VARCHAR(10)

2. CREATE TABLE tags:
   - id SERIAL PRIMARY KEY
   - user_id VARCHAR(255)
   - name VARCHAR(100)
   - color VARCHAR(10)
   - created_at TIMESTAMP
   - UNIQUE(user_id, name)

3. CREATE TABLE task_tags (junction):
   - task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE
   - tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE
   - PRIMARY KEY (task_id, tag_id)

4. CREATE TABLE reminders:
   - id SERIAL PRIMARY KEY
   - task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE
   - remind_at TIMESTAMP WITH TIME ZONE
   - reminder_type VARCHAR(50)
   - status VARCHAR(20) DEFAULT 'scheduled'
   - created_at TIMESTAMP

5. CREATE TABLE notifications:
   - id, user_id, task_id, type, message, sent_at, read_at, created_at

6. CREATE TABLE recurrence_instances:
   - id, parent_task_id, instance_task_id, created_at, completed_at

7. CREATE INDICES:
   - idx_tasks_due_at ON tasks(due_at)
   - idx_tasks_recurrence ON tasks(parent_task_id, is_recurring)
   - idx_reminders_task ON reminders(task_id)
   - idx_tags_user ON tags(user_id)

Use BEGIN/COMMIT, IF NOT EXISTS, proper constraints.

TASK 2: RECURRING TASKS SERVICE
================================

Create file: chat-api/services/recurring_tasks.py

Implement these Python classes/functions:

```python
from pydantic import BaseModel
from datetime import datetime
from dateutil import rrule
import logging

logger = logging.getLogger(__name__)

class RecurringTaskData(BaseModel):
    recurrence_pattern: str  # daily, weekly, monthly, custom
    recurrence_config: dict  # {days: [1,3,5], end_date: null}
    end_date: Optional[datetime] = None

async def create_recurring_task(task_data: dict, user_id: str) -> dict:
    """
    Create task with recurrence settings.
    
    - Extract recurrence_pattern and config
    - Validate pattern is valid
    - Store recurrence metadata
    - Mark is_recurring = True
    - Return full task dict
    """
    # Validation
    if task_data.get('recurrence_pattern') not in ['daily', 'weekly', 'monthly', 'custom']:
        raise ValueError("Invalid recurrence_pattern")
    
    # Store in database
    db_task = await db.tasks.create({
        **task_data,
        'is_recurring': True,
        'user_id': user_id
    })
    
    logger.info(f"Created recurring task {db_task.id} with pattern {task_data['recurrence_pattern']}")
    return db_task.dict()

async def handle_recurring_task_completion(task_id: int, user_id: str) -> Optional[int]:
    """
    When recurring task completed, auto-create next occurrence.
    
    - Get task from database
    - Check if is_recurring or has parent_task_id
    - Build rrule from pattern/config
    - Calculate next occurrence date
    - Check if within end_date
    - If yes: create new task, save to recurrence_instances
    - Return new_task_id or None
    """
    task = await db.tasks.get(task_id)
    
    # Determine parent task
    if task.parent_task_id:
        parent_task = await db.tasks.get(task.parent_task_id)
    elif task.is_recurring:
        parent_task = task
    else:
        return None  # Not recurring
    
    # Build rrule
    rrule_obj = build_rrule_from_pattern(
        parent_task.recurrence_pattern,
        parent_task.recurrence_config,
        parent_task.created_at
    )
    
    # Calculate next occurrence
    next_occurrence = rrule_obj.after(datetime.utcnow())
    
    # Check end_date
    if parent_task.recurrence_config.get('end_date'):
        end_date = datetime.fromisoformat(parent_task.recurrence_config['end_date'])
        if next_occurrence > end_date:
            logger.info(f"No more occurrences for task {task_id}")
            return None
    
    # Create new task instance
    new_task = await db.tasks.create({
        'title': parent_task.title,
        'description': parent_task.description,
        'priority': parent_task.priority,
        'due_at': next_occurrence,
        'parent_task_id': parent_task.id,
        'is_recurring': False,
        'status': 'pending',
        'user_id': user_id,
        'created_at': datetime.utcnow()
    })
    
    # Record in recurrence_instances
    await db.recurrence_instances.create({
        'parent_task_id': parent_task.id,
        'instance_task_id': new_task.id,
        'created_at': datetime.utcnow()
    })
    
    logger.info(f"Created next occurrence {new_task.id} for recurring task {parent_task.id}")
    return new_task.id

def build_rrule_from_pattern(pattern: str, config: dict, start_date: datetime):
    """Build rrule from pattern specification."""
    
    from dateutil.rrule import DAILY, WEEKLY, MONTHLY, MO, TU, WE, TH, FR, SA, SU
    
    freq_map = {
        'daily': DAILY,
        'weekly': WEEKLY,
        'monthly': MONTHLY
    }
    
    if pattern not in freq_map:
        raise ValueError(f"Unknown pattern: {pattern}")
    
    kwargs = {
        'freq': freq_map[pattern],
        'dtstart': start_date
    }
    
    # Weekly: use byweekday
    if pattern == 'weekly' and 'days' in config:
        weekdays = [MO, TU, WE, TH, FR, SA, SU]
        kwargs['byweekday'] = [weekdays[d] for d in config['days']]
    
    # Monthly: use bymonthday
    if pattern == 'monthly' and 'day' in config:
        kwargs['bymonthday'] = config['day']
    
    # End date
    if 'end_date' in config:
        end = datetime.fromisoformat(config['end_date'])
        kwargs['until'] = end
    
    return rrule.rrule(**kwargs)

async def get_recurring_instances(parent_task_id: int) -> list:
    """Get all instances of a recurring task."""
    instances = await db.recurrence_instances.filter(parent_task_id=parent_task_id).all()
    return instances

async def cancel_future_occurrences(parent_task_id: int, start_from: datetime) -> int:
    """Delete all future occurrences after start_from date."""
    deleted = await db.tasks.filter(
        parent_task_id=parent_task_id,
        due_at__gt=start_from
    ).delete()
    return deleted
```

TASK 3: REMINDERS SERVICE
==========================

Create file: chat-api/services/reminders.py

Implement:

```python
import re
from datetime import datetime, timedelta
import pytz
import httpx
from typing import Optional

class ReminderData(BaseModel):
    task_id: int
    due_at: datetime
    timezone: str = 'UTC'
    reminder_type: str  # at_due, 1_hour_before, 1_day_before, custom
    custom_minutes_before: Optional[int] = None
    notification_channels: list = ['email', 'push']

async def parse_due_at_from_message(message: str) -> Optional[datetime]:
    """
    Parse due date from natural language message.
    Supports: "tomorrow 3pm", "next monday", "2025-02-10", "in 5 days"
    """
    
    # "tomorrow 3pm"
    if 'tomorrow' in message.lower():
        tomorrow = datetime.utcnow() + timedelta(days=1)
        # Extract time if present
        time_match = re.search(r'(\d{1,2}):?(\d{2})?\s*(am|pm)?', message, re.I)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2) or 0)
            if time_match.group(3) and time_match.group(3).lower() == 'pm':
                hour += 12
            tomorrow = tomorrow.replace(hour=hour, minute=minute)
        return tomorrow
    
    # "in 5 days"
    days_match = re.search(r'in\s+(\d+)\s+days?', message, re.I)
    if days_match:
        days = int(days_match.group(1))
        return datetime.utcnow() + timedelta(days=days)
    
    # "2025-02-10"
    date_match = re.search(r'(\d{4})-(\d{2})-(\d{2})', message)
    if date_match:
        return datetime.fromisoformat(date_match.group(0))
    
    return None

async def calculate_reminder_times(due_at: datetime, reminder_type: str) -> list:
    """Calculate when reminders should fire."""
    
    if reminder_type == 'at_due':
        return [due_at]
    elif reminder_type == '1_hour_before':
        return [due_at - timedelta(hours=1)]
    elif reminder_type == '1_day_before':
        return [due_at - timedelta(days=1)]
    elif reminder_type == 'multiple':
        return [
            due_at,
            due_at - timedelta(hours=1),
            due_at - timedelta(days=1)
        ]
    
    return []

async def schedule_reminder_via_dapr(
    reminder_data: ReminderData,
    dapr_host: str = 'http://localhost:3500'
) -> str:
    """
    Schedule reminder using Dapr Jobs API.
    
    Returns job_id if successful, raises exception on failure.
    """
    
    job_id = f"reminder-task-{reminder_data.task_id}"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{dapr_host}/v1.0-alpha1/jobs/{job_id}",
            json={
                "dueTime": reminder_data.due_at.isoformat().replace('+00:00', 'Z'),
                "data": {
                    "task_id": reminder_data.task_id,
                    "user_id": "todo",  # Get from context
                    "type": "reminder"
                }
            },
            timeout=10.0
        )
    
    if response.status_code != 200:
        logger.error(f"Failed to schedule reminder: {response.text}")
        raise Exception(f"Dapr Jobs API failed: {response.status_code}")
    
    logger.info(f"Scheduled reminder {job_id}")
    return job_id

def convert_timezone(dt: datetime, from_tz: str, to_tz: str) -> datetime:
    """Convert datetime between timezones."""
    
    if dt.tzinfo is None:
        from_tz_obj = pytz.timezone(from_tz)
        dt = from_tz_obj.localize(dt)
    
    to_tz_obj = pytz.timezone(to_tz)
    return dt.astimezone(to_tz_obj)

async def cancel_scheduled_reminder(job_id: str, dapr_host: str = 'http://localhost:3500'):
    """Cancel a scheduled reminder."""
    
    async with httpx.AsyncClient() as client:
        await client.delete(
            f"{dapr_host}/v1.0-alpha1/jobs/{job_id}",
            timeout=5.0
        )
    
    logger.info(f"Cancelled reminder {job_id}")

async def reschedule_reminder(task_id: int, new_due_at: datetime):
    """Cancel old reminder and schedule new one."""
    
    old_job_id = f"reminder-task-{task_id}"
    await cancel_scheduled_reminder(old_job_id)
    
    new_reminder = ReminderData(
        task_id=task_id,
        due_at=new_due_at
    )
    await schedule_reminder_via_dapr(new_reminder)
```

TASK 4: PRIORITY & TAGS
=======================

Create file: chat-api/services/tags_service.py

```python
from pydantic import BaseModel
from typing import Optional

class TagData(BaseModel):
    name: str
    color: Optional[str] = None
    description: Optional[str] = None

async def create_tag(user_id: str, name: str, color: Optional[str] = None) -> dict:
    """Create new tag for user."""
    
    if len(name) > 100 or len(name) < 1:
        raise ValueError("Tag name must be 1-100 chars")
    
    # Check duplicate
    existing = await db.tags.filter(user_id=user_id, name=name).first()
    if existing:
        return existing.dict()
    
    # Default color
    if not color:
        import random
        colors = ['#FF6B6B', '#FFA500', '#808080', '#4ECDC4', '#95E1D3']
        color = random.choice(colors)
    
    tag = await db.tags.create({
        'user_id': user_id,
        'name': name,
        'color': color,
        'created_at': datetime.utcnow()
    })
    
    return tag.dict()

async def add_tag_to_task(task_id: int, tag_id: int) -> bool:
    """Add tag to task."""
    
    # Check if already exists
    existing = await db.task_tags.filter(task_id=task_id, tag_id=tag_id).first()
    if existing:
        return True
    
    await db.task_tags.create({
        'task_id': task_id,
        'tag_id': tag_id
    })
    return True

async def add_tags_by_name(task_id: int, user_id: str, tag_names: list) -> list:
    """Add tags by name, creating if doesn't exist."""
    
    tag_ids = []
    for name in tag_names:
        tag = await db.tags.filter(user_id=user_id, name=name).first()
        if not tag:
            tag = await create_tag(user_id, name)
        
        await add_tag_to_task(task_id, tag['id'])
        tag_ids.append(tag['id'])
    
    return tag_ids

async def remove_tag_from_task(task_id: int, tag_id: int) -> bool:
    """Remove tag from task."""
    await db.task_tags.filter(task_id=task_id, tag_id=tag_id).delete()
    return True

async def get_task_tags(task_id: int) -> list:
    """Get all tags for a task."""
    
    tags = await db.execute("""
        SELECT t.* FROM tags t
        JOIN task_tags tt ON t.id = tt.tag_id
        WHERE tt.task_id = %s
    """, task_id)
    
    return tags

async def get_user_tags(user_id: str) -> list:
    """Get all tags for user with usage count."""
    
    tags = await db.execute("""
        SELECT t.*, COUNT(tt.task_id) as usage_count
        FROM tags t
        LEFT JOIN task_tags tt ON t.id = tt.tag_id
        WHERE t.user_id = %s
        GROUP BY t.id
        ORDER BY usage_count DESC
    """, user_id)
    
    return tags

async def delete_tag(user_id: str, tag_id: int) -> bool:
    """Delete tag (only if user owns it)."""
    
    tag = await db.tags.get(tag_id)
    if tag.user_id != user_id:
        raise PermissionError("Cannot delete tag you don't own")
    
    await db.task_tags.filter(tag_id=tag_id).delete()
    await db.tags.delete(tag_id)
    return True
```

Create file: chat-api/services/priority_service.py

```python
PRIORITY_CONFIG = {
    'low': {'color': '#808080', 'level': 1},
    'medium': {'color': '#FFA500', 'level': 2},
    'high': {'color': '#FF6B6B', 'level': 3},
    'urgent': {'color': '#8B0000', 'level': 4}
}

def parse_priority_from_message(message: str) -> str:
    """Extract priority from message text."""
    
    message_lower = message.lower()
    
    if 'urgent' in message_lower or 'asap' in message_lower:
        return 'urgent'
    elif 'high' in message_lower or 'important' in message_lower:
        return 'high'
    elif 'low' in message_lower:
        return 'low'
    
    return 'medium'  # default

async def set_task_priority(task_id: int, priority: str) -> dict:
    """Set task priority."""
    
    if priority not in PRIORITY_CONFIG:
        raise ValueError(f"Invalid priority: {priority}")
    
    color = PRIORITY_CONFIG[priority]['color']
    
    task = await db.tasks.update(task_id, {
        'priority': priority,
        'priority_color': color
    })
    
    return task.dict()

def get_priority_color(priority: str) -> str:
    """Get color for priority level."""
    return PRIORITY_CONFIG.get(priority, {}).get('color', '#FFA500')

def get_priority_number(priority: str) -> int:
    """Get numeric value for priority."""
    return PRIORITY_CONFIG.get(priority, {}).get('level', 2)

def sort_tasks_by_priority(tasks: list, ascending: bool = False) -> list:
    """Sort tasks by priority."""
    
    return sorted(
        tasks,
        key=lambda t: get_priority_number(t.get('priority', 'medium')),
        reverse=not ascending
    )
```

TASK 5: SEARCH/FILTER/SORT
==========================

Create file: chat-api/services/search_service.py

```python
from pydantic import BaseModel
from typing import Optional
from datetime import date
import hashlib
import json

class SearchQuery(BaseModel):
    q: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[list] = None
    tags: Optional[list] = None
    due_date_from: Optional[date] = None
    due_date_to: Optional[date] = None
    created_by: Optional[str] = None
    sort_by: str = 'created_at'
    sort_order: str = 'desc'
    page: int = 1
    page_size: int = 20

async def full_text_search(query: str, user_id: str) -> list:
    """Full-text search in title and description."""
    
    # Use PostgreSQL ILIKE for case-insensitive search
    tasks = await db.execute("""
        SELECT * FROM tasks
        WHERE user_id = %s
        AND (title ILIKE %s OR description ILIKE %s)
        ORDER BY created_at DESC
    """, user_id, f"%{query}%", f"%{query}%")
    
    return tasks

async def build_filter_query(filters: SearchQuery, base_query) -> str:
    """Build SQL WHERE clause from filters."""
    
    where_clauses = []
    params = [filters.created_by or "user_id"]
    
    # Status filter
    if filters.status:
        where_clauses.append("status = %s")
        params.append(filters.status)
    
    # Priority filter
    if filters.priority:
        placeholders = ','.join(['%s'] * len(filters.priority))
        where_clauses.append(f"priority IN ({placeholders})")
        params.extend(filters.priority)
    
    # Tags filter
    if filters.tags:
        tag_names = ','.join([f"'{t}'" for t in filters.tags])
        where_clauses.append(f"""
            id IN (
                SELECT task_id FROM task_tags
                JOIN tags ON task_tags.tag_id = tags.id
                WHERE tags.name IN ({tag_names})
            )
        """)
    
    # Date range
    if filters.due_date_from:
        where_clauses.append("due_at >= %s")
        params.append(filters.due_date_from)
    
    if filters.due_date_to:
        where_clauses.append("due_at <= %s")
        params.append(filters.due_date_to)
    
    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
    return where_sql, params

def apply_sorting(sort_by: str, sort_order: str = 'desc') -> str:
    """Build ORDER BY clause."""
    
    order = 'ASC' if sort_order == 'asc' else 'DESC'
    
    if sort_by == 'priority':
        # Map priority to numeric
        return f"CASE priority WHEN 'urgent' THEN 4 WHEN 'high' THEN 3 WHEN 'medium' THEN 2 WHEN 'low' THEN 1 END {order}"
    elif sort_by == 'due_at':
        return f"due_at {order} NULLS LAST"
    else:
        return f"{sort_by} {order}"

def paginate(total: int, page: int, page_size: int) -> dict:
    """Calculate pagination."""
    
    import math
    pages = math.ceil(total / page_size) if page_size > 0 else 1
    offset = (page - 1) * page_size
    
    return {
        'offset': offset,
        'limit': page_size,
        'pages': pages
    }

async def search_tasks(user_id: str, params: SearchQuery) -> dict:
    """Execute complete search with all filters."""
    
    # Build base query
    base_sql = "SELECT * FROM tasks WHERE user_id = %s"
    base_params = [user_id]
    
    # Apply search
    if params.q:
        base_sql += f" AND (title ILIKE %s OR description ILIKE %s)"
        base_params.extend([f"%{params.q}%", f"%{params.q}%"])
    
    # Apply filters
    where_sql, filter_params = await build_filter_query(params, base_sql)
    base_sql += f" AND {where_sql}"
    base_params.extend(filter_params)
    
    # Get total count
    count_result = await db.execute(f"SELECT COUNT(*) as count FROM tasks WHERE user_id = %s", user_id)
    total = count_result[0]['count']
    
    # Apply sorting
    sort_sql = apply_sorting(params.sort_by, params.sort_order)
    base_sql += f" ORDER BY {sort_sql}"
    
    # Apply pagination
    pagination = paginate(total, params.page, params.page_size)
    base_sql += f" LIMIT {pagination['limit']} OFFSET {pagination['offset']}"
    
    # Execute
    tasks = await db.execute(base_sql, *base_params)
    
    return {
        'tasks': tasks,
        'total': total,
        'page': params.page,
        'pages': pagination['pages']
    }

async def get_search_suggestions(user_id: str, prefix: str) -> list:
    """Get tag and search suggestions."""
    
    # Get matching tags
    tags = await db.execute("""
        SELECT DISTINCT name FROM tags
        WHERE user_id = %s AND name ILIKE %s
        LIMIT 10
    """, user_id, f"{prefix}%")
    
    return [t['name'] for t in tags]
```

TASK 6: KAFKA PUBLISHER
=======================

Create file: chat-api/kafka_publisher.py

```python
import httpx
from datetime import datetime
from pydantic import BaseModel
from typing import Optional
from enum import Enum
import uuid
import logging
import json

logger = logging.getLogger(__name__)

class EventType(str, Enum):
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_COMPLETED = "task_completed"
    TASK_DELETED = "task_deleted"
    RECURRING_SPAWNED = "recurring_task_spawned"
    REMINDER_DUE = "reminder_due"

class BaseEvent(BaseModel):
    event_type: str
    event_id: str = None
    user_id: str
    timestamp: datetime = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if not self.event_id:
            self.event_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow()

class TaskEvent(BaseEvent):
    task_id: int
    task_data: dict
    changes: Optional[dict] = None

class ReminderEvent(BaseEvent):
    task_id: int
    task_title: str
    due_at: datetime
    remind_at: datetime
    notification_channels: list = ['email']

class KafkaPublisher:
    def __init__(self, dapr_host: str = 'http://localhost:3500'):
        self.dapr_host = dapr_host
        self.pubsub = 'kafka-pubsub'
    
    async def publish_event(self, topic: str, event: BaseEvent) -> bool:
        """Publish event to Kafka topic via Dapr."""
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    f"{self.dapr_host}/v1.0/publish/{self.pubsub}/{topic}",
                    json=json.loads(event.json()),
                    retry=3
                )
            
            if response.status_code == 204:
                logger.info(f"Published {event.event_type} to {topic}")
                return True
            else:
                logger.error(f"Failed to publish: {response.status_code} {response.text}")
                return False
        
        except Exception as e:
            logger.error(f"Exception publishing event: {e}")
            raise
    
    async def publish_task_event(
        self,
        event_type: str,
        task_id: int,
        task_data: dict,
        user_id: str,
        changes: Optional[dict] = None
    ) -> bool:
        """Publish task event to task-events topic."""
        
        event = TaskEvent(
            event_type=event_type,
            task_id=task_id,
            task_data=task_data,
            user_id=user_id,
            changes=changes
        )
        
        return await self.publish_event('task-events', event)
    
    async def publish_reminder(
        self,
        task_id: int,
        title: str,
        due_at: datetime,
        remind_at: datetime,
        user_id: str,
        channels: list
    ) -> bool:
        """Publish reminder event to reminders topic."""
        
        event = ReminderEvent(
            event_type=EventType.REMINDER_DUE,
            task_id=task_id,
            task_title=title,
            due_at=due_at,
            remind_at=remind_at,
            user_id=user_id,
            notification_channels=channels
        )
        
        return await self.publish_event('reminders', event)
    
    async def publish_update(
        self,
        task_id: int,
        changes: dict,
        user_id: str
    ) -> bool:
        """Publish update event for WebSocket sync."""
        
        event = TaskEvent(
            event_type=EventType.TASK_UPDATED,
            task_id=task_id,
            task_data={},  # Not needed for WebSocket
            user_id=user_id,
            changes=changes
        )
        
        return await self.publish_event('task-updates', event)

# Usage in main.py
kafka_publisher = KafkaPublisher()

@app.post("/api/tasks")
async def create_task(task_data: TaskCreate, user_id: str):
    # ... create task ...
    
    await kafka_publisher.publish_task_event(
        event_type='task_created',
        task_id=task.id,
        task_data=task.dict(),
        user_id=user_id
    )
    
    return task
```

QUALITY REQUIREMENTS:
- All functions have docstrings
- All functions have type hints
- All functions have error handling
- Structured logging at INFO level
- Production-ready code (no TODOs)
- Ready for deployment

OUTPUT: 6 Python files
- migrations/20250203_001_recurring_tasks.sql
- services/recurring_tasks.py
- services/reminders.py
- services/tags_service.py
- services/search_service.py
- kafka_publisher.py

All files ready for commit to git.
```

---

# 🔄 AGENT 3: KAFKA AGENT
## Integrate Kafka (2-3 days)

[Prompt continues in next message due to length...]

---

# 🐳 AGENT 4: KUBE AGENT
## Deploy to Minikube (2-3 days)

[Prompt continues in next message...]

---

# ☁️ AGENT 5: CLOUD AGENT
## Deploy to OCI (2-3 days)

[Prompt continues in next message...]

---

## ✅ Agent Execution Flow

```
1. Copy SPEC AGENT prompt → Claude Code → Generate specs
2. Copy FEATURES AGENT prompt → Claude Code → Generate code
3. Copy KAFKA AGENT prompt → Claude Code → Integrate Kafka
4. Copy KUBE AGENT prompt → Claude Code → Deploy Minikube
5. Copy CLOUD AGENT prompt → Claude Code → Deploy OCI
6. Test and validate

TOTAL TIME: 10-14 days (full Phase V)
```

---

## 🚀 Quick Start

1. Start with 01_SPEC_AGENT_PROMPT.md
2. Follow agents 2-5 in order
3. Commit after each agent completes
4. Move to next agent

Phase V will be DONE in 2 weeks! ✅
