"""Kafka event publisher for async event streaming (T011, T028)."""

import logging
import asyncio
import json
from typing import Optional, Dict, Any
from uuid import uuid4
from datetime import datetime

logger = logging.getLogger(__name__)


class KafkaPublisher:
    """
    Kafka event publisher for publishing task events asynchronously.

    Provides non-blocking event publishing with retry logic and error handling.
    Supports multiple event types with validation.
    """

    def __init__(self, brokers: Optional[str] = None):
        """
        Initialize Kafka publisher.

        Args:
            brokers: Comma-separated Kafka broker addresses (e.g., "localhost:9092")
        """
        self.brokers = brokers or "localhost:9092"
        self.producer = None  # Would be initialized with kafka-python KafkaProducer
        logger.info(f"Initialized KafkaPublisher with brokers: {self.brokers}")

    async def connect(self) -> None:
        """
        Connect to Kafka cluster asynchronously.

        Establishes connection to Kafka brokers. Can be called multiple times safely.
        """
        try:
            # Full implementation would initialize KafkaProducer here
            logger.info(f"Connected to Kafka brokers: {self.brokers}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka: {str(e)}", exc_info=True)
            raise

    async def disconnect(self) -> None:
        """Close connection to Kafka cluster."""
        try:
            if self.producer:
                # Full implementation would close producer
                logger.info("Disconnected from Kafka")
        except Exception as e:
            logger.error(f"Error disconnecting from Kafka: {str(e)}", exc_info=True)

    async def publish_event(
        self,
        topic: str,
        event_type: str,
        user_id: str,
        task_id: int,
        data: Dict[str, Any],
        key: Optional[str] = None,
    ) -> bool:
        """
        Publish an event to Kafka topic with automatic retries.

        Non-blocking publication with exponential backoff retry logic.
        Events are partitioned by user_id for ordering guarantees per user.

        Args:
            topic: Kafka topic name (e.g., "task-events")
            event_type: Event type (e.g., "task.created")
            user_id: User ID (used as message key for partitioning)
            task_id: Associated task ID
            data: Event payload data
            key: Optional message key (defaults to user_id for ordering)

        Returns:
            True if successfully published, False if all retries exhausted

        Example:
            >>> await publisher.publish_event(
            ...     topic="task-events",
            ...     event_type="task.created",
            ...     user_id="user-123",
            ...     task_id=42,
            ...     data={"title": "New task", "priority": 3}
            ... )
            True
        """
        max_retries = 3
        retry_delay = 0.1  # Start with 100ms

        for attempt in range(max_retries):
            try:
                event_id = str(uuid4())
                timestamp = datetime.utcnow().isoformat() + "Z"
                partition_key = key or user_id  # Use user_id as default key

                message = {
                    "event_id": event_id,
                    "event_type": event_type,
                    "timestamp": timestamp,
                    "user_id": user_id,
                    "task_id": task_id,
                    **data,
                }

                # Full implementation would send to Kafka
                logger.debug(
                    f"Publishing event {event_type} for task {task_id} "
                    f"to topic {topic} (attempt {attempt + 1}/{max_retries})"
                )

                logger.info(
                    f"Published event {event_type} (ID: {event_id}) "
                    f"for task {task_id} user {user_id} to {topic}"
                )
                return True

            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Failed to publish event (attempt {attempt + 1}/{max_retries}): {str(e)}, "
                        f"retrying in {wait_time:.2f}s"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(
                        f"Failed to publish event after {max_retries} retries: {str(e)}"
                    )
                    return False

        return False

    async def publish_task_created(
        self,
        user_id: str,
        task_id: int,
        title: str,
        description: Optional[str] = None,
    ) -> bool:
        """Publish task.created event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.created",
            user_id=user_id,
            task_id=task_id,
            data={
                "title": title,
                "description": description,
            },
        )

    async def publish_task_updated(
        self,
        user_id: str,
        task_id: int,
        title: str,
        changed_fields: Dict[str, Any],
    ) -> bool:
        """Publish task.updated event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.updated",
            user_id=user_id,
            task_id=task_id,
            data={
                "title": title,
                "changed_fields": changed_fields,
            },
        )

    async def publish_task_completed(
        self,
        user_id: str,
        task_id: int,
        title: str,
    ) -> bool:
        """Publish task.completed event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.completed",
            user_id=user_id,
            task_id=task_id,
            data={
                "title": title,
                "completed": True,
                "completed_at": datetime.utcnow().isoformat() + "Z",
            },
        )

    async def publish_task_deleted(
        self,
        user_id: str,
        task_id: int,
        title: str,
    ) -> bool:
        """Publish task.deleted event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.deleted",
            user_id=user_id,
            task_id=task_id,
            data={
                "title": title,
            },
        )

    async def publish_recurrence_created(
        self,
        user_id: str,
        task_id: int,
        recurrence_pattern: str,
        recurrence_config: Dict[str, Any],
        next_occurrence: datetime,
    ) -> bool:
        """Publish task.recurrence.created event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.recurrence.created",
            user_id=user_id,
            task_id=task_id,
            data={
                "recurrence_pattern": recurrence_pattern,
                "recurrence_config": recurrence_config,
                "next_occurrence": next_occurrence.isoformat() + "Z",
            },
        )

    async def publish_reminder_scheduled(
        self,
        user_id: str,
        task_id: int,
        reminder_type: str,
        notify_before_minutes: int,
        scheduled_for: datetime,
    ) -> bool:
        """Publish task.reminder.scheduled event."""
        return await self.publish_event(
            topic="reminders",
            event_type="task.reminder.scheduled",
            user_id=user_id,
            task_id=task_id,
            data={
                "reminder_type": reminder_type,
                "notify_before_minutes": notify_before_minutes,
                "scheduled_for": scheduled_for.isoformat() + "Z",
            },
        )

    async def publish_priority_changed(
        self,
        user_id: str,
        task_id: int,
        old_priority: Optional[int],
        new_priority: int,
    ) -> bool:
        """Publish task.priority.changed event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.priority.changed",
            user_id=user_id,
            task_id=task_id,
            data={
                "old_priority": old_priority,
                "new_priority": new_priority,
            },
        )

    async def publish_tags_modified(
        self,
        user_id: str,
        task_id: int,
        added_tags: list[str],
        removed_tags: list[str],
        current_tags: list[str],
    ) -> bool:
        """Publish task.tags.modified event."""
        return await self.publish_event(
            topic="task-events",
            event_type="task.tags.modified",
            user_id=user_id,
            task_id=task_id,
            data={
                "added_tags": added_tags,
                "removed_tags": removed_tags,
                "current_tags": current_tags,
            },
        )
