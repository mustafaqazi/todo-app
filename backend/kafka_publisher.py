"""Kafka event publisher for task and reminder events."""

import logging
import httpx
import uuid
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from enum import Enum
from pydantic import BaseModel, Field
import asyncio

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """All supported event types."""

    # Task lifecycle events
    TASK_CREATED = "task.created"
    TASK_UPDATED = "task.updated"
    TASK_COMPLETED = "task.completed"
    TASK_DELETED = "task.deleted"

    # Recurrence events
    RECURRING_SPAWNED = "task.recurrence.created"
    RECURRENCE_MODIFIED = "task.recurrence.modified"

    # Reminder events
    REMINDER_DUE = "task.reminder.triggered"
    REMINDER_SCHEDULED = "task.reminder.scheduled"


class BaseEvent(BaseModel):
    """Base event model for all Kafka events."""

    event_type: EventType = Field(..., description="Type of event")
    event_id: str = Field(default_factory=lambda: f"evt_{uuid.uuid4().hex[:12]}")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    user_id: str = Field(..., description="User ID from JWT")

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat(),
            EventType: lambda v: v.value,
        }


class TaskEvent(BaseEvent):
    """Event for task-related changes."""

    task_id: int = Field(..., description="Task ID")
    title: Optional[str] = Field(None, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    priority: Optional[int] = Field(None, description="Task priority level")
    tags: Optional[List[str]] = Field(None, description="Associated tags")
    recurrence_pattern: Optional[str] = Field(None, description="Recurrence pattern")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class ReminderEvent(BaseEvent):
    """Event for reminder-related changes."""

    task_id: int = Field(..., description="Associated task ID")
    reminder_id: Optional[int] = Field(None, description="Reminder ID")
    reminder_type: Optional[str] = Field(None, description="EMAIL, IN_APP, PUSH")
    scheduled_time: Optional[datetime] = Field(None, description="When reminder triggers")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class KafkaPublisher:
    """Publisher for Kafka events via Dapr pub/sub."""

    # Dapr pub/sub component name
    PUBSUB_NAME = "kafka-pubsub"

    # Topic names
    TASK_EVENTS_TOPIC = "task-events"
    REMINDERS_TOPIC = "reminders"
    TASK_UPDATES_TOPIC = "task-updates"

    def __init__(self, dapr_host: str = "http://localhost:3500"):
        """Initialize KafkaPublisher with Dapr sidecar.

        Args:
            dapr_host: Dapr sidecar HTTP endpoint

        Raises:
            ValueError: If dapr_host is empty
        """
        if not dapr_host:
            raise ValueError("Dapr host required")

        self.dapr_host = dapr_host
        self.http_client: Optional[httpx.AsyncClient] = None
        logger.info(f"KafkaPublisher initialized with Dapr host: {dapr_host}")

    async def publish_event(
        self,
        topic: str,
        event: BaseEvent,
        max_retries: int = 3,
    ) -> bool:
        """Publish event to Kafka via Dapr pub/sub.

        Args:
            topic: Kafka topic name
            event: Event object to publish
            max_retries: Maximum retry attempts with exponential backoff

        Returns:
            True if published successfully (HTTP 204)

        Raises:
            httpx.HTTPError: If all retries fail
            ValueError: If event invalid
        """
        try:
            logger.info(
                f"Publishing event: type={event.event_type}, "
                f"topic={topic}, event_id={event.event_id}"
            )

            # Validate event
            if not event:
                raise ValueError("Event cannot be None")

            # Convert event to JSON
            event_data = json.loads(event.json())

            logger.debug(f"Event payload: {event_data}")

            # Retry logic with exponential backoff
            last_error = None

            for attempt in range(max_retries):
                try:
                    async with httpx.AsyncClient(timeout=10) as client:
                        # Dapr pub/sub API: POST /v1.0/publish/{pubsub}/{topic}
                        response = await client.post(
                            f"{self.dapr_host}/v1.0/publish/{self.PUBSUB_NAME}/{topic}",
                            json=event_data,
                            headers={"Content-Type": "application/json"},
                        )

                        # Success: Dapr returns 204 No Content
                        if response.status_code == 204:
                            logger.info(
                                f"Event published successfully: "
                                f"event_id={event.event_id}, topic={topic}"
                            )
                            return True

                        # Handle other status codes
                        elif response.status_code >= 500:
                            error_msg = f"Server error: {response.status_code}"
                            logger.warning(f"Attempt {attempt + 1}/{max_retries}: {error_msg}")
                            last_error = error_msg

                            # Retry on server errors
                            if attempt < max_retries - 1:
                                await asyncio.sleep(0.5 * (2 ** attempt))

                        else:
                            # Don't retry on client errors (4xx)
                            error_msg = f"HTTP {response.status_code}: {response.text}"
                            logger.error(f"Event publication failed: {error_msg}")
                            raise httpx.HTTPError(error_msg)

                except httpx.ConnectError as e:
                    error_msg = f"Connection error: {str(e)}"
                    logger.warning(f"Attempt {attempt + 1}/{max_retries}: {error_msg}")
                    last_error = error_msg

                    if attempt < max_retries - 1:
                        await asyncio.sleep(0.5 * (2 ** attempt))

                except httpx.TimeoutException as e:
                    error_msg = f"Timeout: {str(e)}"
                    logger.warning(f"Attempt {attempt + 1}/{max_retries}: {error_msg}")
                    last_error = error_msg

                    if attempt < max_retries - 1:
                        await asyncio.sleep(0.5 * (2 ** attempt))

            # All retries exhausted
            if last_error:
                logger.error(
                    f"Failed to publish event after {max_retries} attempts: {last_error}"
                )
                raise httpx.HTTPError(last_error)

        except Exception as e:
            logger.error(f"Event publication failed: event_type={event.event_type}, error={str(e)}")
            raise

    async def publish_task_event(
        self,
        event_type: EventType,
        task_id: int,
        user_id: str,
        task_data: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Publish task lifecycle event.

        Args:
            event_type: Type of task event
            task_id: Task ID
            user_id: User ID
            task_data: Optional task details (title, description, priority, tags, etc.)

        Returns:
            True if published

        Raises:
            httpx.HTTPError: If publication fails
        """
        try:
            logger.info(
                f"Publishing task event: type={event_type}, "
                f"task_id={task_id}, user_id={user_id}"
            )

            event = TaskEvent(
                event_type=event_type,
                task_id=task_id,
                user_id=user_id,
                title=task_data.get("title") if task_data else None,
                description=task_data.get("description") if task_data else None,
                priority=task_data.get("priority") if task_data else None,
                tags=task_data.get("tags") if task_data else None,
                recurrence_pattern=task_data.get("recurrence_pattern") if task_data else None,
                data=task_data,
            )

            return await self.publish_event(self.TASK_EVENTS_TOPIC, event)

        except Exception as e:
            logger.error(
                f"Failed to publish task event: event_type={event_type}, "
                f"task_id={task_id}, error={str(e)}"
            )
            raise

    async def publish_reminder(
        self,
        reminder_id: int,
        task_id: int,
        user_id: str,
        reminder_type: str,
        scheduled_time: datetime,
        notification_channels: Optional[List[str]] = None,
    ) -> bool:
        """Publish reminder event.

        Args:
            reminder_id: Reminder ID
            task_id: Associated task ID
            user_id: User ID
            reminder_type: EMAIL, IN_APP, or PUSH
            scheduled_time: When reminder triggers
            notification_channels: Optional list of channels to notify

        Returns:
            True if published

        Raises:
            httpx.HTTPError: If publication fails
        """
        try:
            logger.info(
                f"Publishing reminder: reminder_id={reminder_id}, "
                f"task_id={task_id}, type={reminder_type}"
            )

            event = ReminderEvent(
                event_type=EventType.REMINDER_SCHEDULED,
                reminder_id=reminder_id,
                task_id=task_id,
                user_id=user_id,
                reminder_type=reminder_type,
                scheduled_time=scheduled_time,
                data={
                    "notification_channels": notification_channels or [reminder_type],
                },
            )

            return await self.publish_event(self.REMINDERS_TOPIC, event)

        except Exception as e:
            logger.error(
                f"Failed to publish reminder: reminder_id={reminder_id}, error={str(e)}"
            )
            raise

    async def publish_update(
        self,
        task_id: int,
        user_id: str,
        changes: Dict[str, Any],
    ) -> bool:
        """Publish task update event for WebSocket sync.

        Args:
            task_id: Task ID
            user_id: User ID
            changes: Dictionary of changed fields

        Returns:
            True if published

        Raises:
            httpx.HTTPError: If publication fails
        """
        try:
            logger.info(
                f"Publishing task update: task_id={task_id}, "
                f"user_id={user_id}, changes={list(changes.keys())}"
            )

            event = TaskEvent(
                event_type=EventType.TASK_UPDATED,
                task_id=task_id,
                user_id=user_id,
                data=changes,
            )

            return await self.publish_event(self.TASK_UPDATES_TOPIC, event)

        except Exception as e:
            logger.error(
                f"Failed to publish task update: task_id={task_id}, error={str(e)}"
            )
            raise

    async def close(self) -> None:
        """Close HTTP client resources.

        Raises:
            Exception: If close fails
        """
        try:
            if self.http_client:
                await self.http_client.aclose()
                logger.info("KafkaPublisher HTTP client closed")
        except Exception as e:
            logger.error(f"Failed to close HTTP client: {str(e)}")
            raise

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
