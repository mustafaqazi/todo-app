"""Kafka event schemas (T030)."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
import json


class EventType(str, Enum):
    """Kafka event types."""
    # Task lifecycle events
    TASK_CREATED = "task.created"
    TASK_UPDATED = "task.updated"
    TASK_COMPLETED = "task.completed"
    TASK_DELETED = "task.deleted"

    # Recurrence events
    RECURRENCE_CREATED = "task.recurrence.created"
    RECURRENCE_UPDATED = "task.recurrence.updated"

    # Reminder events
    REMINDER_SCHEDULED = "task.reminder.scheduled"
    REMINDER_EXECUTED = "task.reminder.executed"

    # Tag and priority events
    TAGS_MODIFIED = "task.tags.modified"
    PRIORITY_CHANGED = "task.priority.changed"


class BaseEvent(BaseModel):
    """Base event with common fields."""

    event_type: EventType = Field(..., description="Type of event")
    event_id: str = Field(..., description="Unique event identifier (UUID)")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When event was generated (UTC)"
    )
    user_id: str = Field(..., description="User ID from JWT")
    task_id: int = Field(..., description="Associated task ID")

    def to_json(self) -> str:
        """Serialize event to JSON string."""
        return self.model_dump_json()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize event to dictionary."""
        return self.model_dump()

    @classmethod
    def from_json(cls, json_str: str) -> "BaseEvent":
        """Deserialize event from JSON string."""
        return cls(**json.loads(json_str))

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class TaskEvent(BaseEvent):
    """Base task event with task details."""

    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    completed: bool = Field(default=False, description="Completion status")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.created",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174000",
                "timestamp": "2026-02-04T10:30:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "title": "Team meeting",
                "description": "Weekly sync",
                "completed": False
            }
        }


class TaskCreatedEvent(TaskEvent):
    """Event published when a new task is created."""

    event_type: EventType = Field(default=EventType.TASK_CREATED, const=True)

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.created",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174000",
                "timestamp": "2026-02-04T10:30:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "title": "Team meeting",
                "description": "Weekly sync",
                "completed": False
            }
        }


class TaskUpdatedEvent(TaskEvent):
    """Event published when a task is updated."""

    event_type: EventType = Field(default=EventType.TASK_UPDATED, const=True)
    changed_fields: Dict[str, Any] = Field(
        default_factory=dict,
        description="Fields that were changed {field: new_value}"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.updated",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174001",
                "timestamp": "2026-02-04T10:35:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "title": "Team meeting",
                "description": "Updated description",
                "completed": False,
                "changed_fields": {
                    "description": "Updated description",
                    "updated_at": "2026-02-04T10:35:00Z"
                }
            }
        }


class TaskCompletedEvent(TaskEvent):
    """Event published when a task is marked complete."""

    event_type: EventType = Field(default=EventType.TASK_COMPLETED, const=True)
    completed_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When task was completed"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.completed",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174002",
                "timestamp": "2026-02-04T10:40:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "title": "Team meeting",
                "description": "Weekly sync",
                "completed": True,
                "completed_at": "2026-02-04T10:40:00Z"
            }
        }


class TaskDeletedEvent(BaseEvent):
    """Event published when a task is deleted."""

    event_type: EventType = Field(default=EventType.TASK_DELETED, const=True)
    title: str = Field(..., description="Task title (for audit trail)")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.deleted",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174003",
                "timestamp": "2026-02-04T10:45:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "title": "Team meeting"
            }
        }


class RecurrenceCreatedEvent(BaseEvent):
    """Event published when a recurrence pattern is created."""

    event_type: EventType = Field(default=EventType.RECURRENCE_CREATED, const=True)
    recurrence_pattern: str = Field(..., description="Pattern type (daily, weekly, etc.)")
    recurrence_config: Dict[str, Any] = Field(
        ...,
        description="Pattern configuration"
    )
    next_occurrence: datetime = Field(..., description="Next scheduled occurrence")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.recurrence.created",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174004",
                "timestamp": "2026-02-04T10:30:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "recurrence_pattern": "weekly",
                "recurrence_config": {
                    "interval": 1,
                    "days_of_week": [0, 2, 4]
                },
                "next_occurrence": "2026-02-09T10:00:00Z"
            }
        }


class ReminderScheduledEvent(BaseEvent):
    """Event published when a reminder is scheduled."""

    event_type: EventType = Field(default=EventType.REMINDER_SCHEDULED, const=True)
    reminder_type: str = Field(..., description="Type (email, push, in_app)")
    notify_before_minutes: int = Field(..., description="Minutes before due time")
    scheduled_for: datetime = Field(..., description="When reminder should fire")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.reminder.scheduled",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174005",
                "timestamp": "2026-02-04T10:30:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "reminder_type": "email",
                "notify_before_minutes": 30,
                "scheduled_for": "2026-02-09T09:30:00Z"
            }
        }


class PriorityChangedEvent(BaseEvent):
    """Event published when task priority changes."""

    event_type: EventType = Field(default=EventType.PRIORITY_CHANGED, const=True)
    old_priority: Optional[int] = Field(None, description="Previous priority (1-4)")
    new_priority: int = Field(..., ge=1, le=4, description="New priority (1-4)")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.priority.changed",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174006",
                "timestamp": "2026-02-04T10:50:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "old_priority": 2,
                "new_priority": 3
            }
        }


class TagsModifiedEvent(BaseEvent):
    """Event published when task tags are modified."""

    event_type: EventType = Field(default=EventType.TAGS_MODIFIED, const=True)
    added_tags: list[str] = Field(default_factory=list, description="Tag names added")
    removed_tags: list[str] = Field(default_factory=list, description="Tag names removed")
    current_tags: list[str] = Field(default_factory=list, description="All tags after modification")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "task.tags.modified",
                "event_id": "evt-123e4567-e89b-12d3-a456-426614174007",
                "timestamp": "2026-02-04T11:00:00Z",
                "user_id": "user-123",
                "task_id": 42,
                "added_tags": ["urgent", "important"],
                "removed_tags": ["backlog"],
                "current_tags": ["work", "urgent", "important"]
            }
        }
