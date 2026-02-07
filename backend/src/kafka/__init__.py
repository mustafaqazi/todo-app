"""Kafka integration package."""

from .schemas import (
    EventType,
    BaseEvent,
    TaskEvent,
    TaskCreatedEvent,
    TaskUpdatedEvent,
    TaskCompletedEvent,
    TaskDeletedEvent,
    RecurrenceCreatedEvent,
    ReminderScheduledEvent,
    PriorityChangedEvent,
    TagsModifiedEvent,
)
from .publisher import KafkaPublisher

__all__ = [
    "EventType",
    "BaseEvent",
    "TaskEvent",
    "TaskCreatedEvent",
    "TaskUpdatedEvent",
    "TaskCompletedEvent",
    "TaskDeletedEvent",
    "RecurrenceCreatedEvent",
    "ReminderScheduledEvent",
    "PriorityChangedEvent",
    "TagsModifiedEvent",
    "KafkaPublisher",
]
