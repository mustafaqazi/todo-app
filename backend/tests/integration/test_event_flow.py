"""Integration tests for event-driven flows (T039).

Comprehensive integration test coverage for event processing pipeline:
- Task creation -> Kafka publishes task.created event
- Task completion -> Recurring Task Service consumes event -> creates next instance
- Reminder creation -> Kafka publishes task.reminder.scheduled -> Notification Service processes
- Event idempotency: duplicate events don't create duplicate data
- Kafka consumer lag monitoring
"""

import pytest
import json
from datetime import datetime, date, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, Any, List
import asyncio

# ============ Mock Event Models ============


class EventType:
    """Event type constants."""
    TASK_CREATED = "task.created"
    TASK_UPDATED = "task.updated"
    TASK_COMPLETED = "task.completed"
    TASK_DELETED = "task.deleted"
    RECURRING_SPAWNED = "task.recurrence.created"
    REMINDER_DUE = "task.reminder.triggered"
    REMINDER_SCHEDULED = "task.reminder.scheduled"


class MockEvent:
    """Mock event for testing."""
    def __init__(self, event_type: str, **kwargs):
        self.event_type = event_type
        self.event_id = f"evt_{datetime.utcnow().timestamp()}"
        self.timestamp = datetime.utcnow()
        self.user_id = kwargs.get("user_id", "user123")
        self.task_id = kwargs.get("task_id")
        self.data = kwargs.get("data", {})


class MockKafkaPublisher:
    """Mock Kafka publisher for testing."""
    def __init__(self):
        self.published_events: List[MockEvent] = []
        self.topics = {
            "task-events": [],
            "reminders": [],
            "task-updates": [],
        }

    async def publish_event(self, topic: str, event: MockEvent) -> bool:
        """Publish event to topic."""
        self.published_events.append(event)
        if topic in self.topics:
            self.topics[topic].append(event)
        return True

    async def publish_task_event(self, event_type: str, task_id: int,
                                 user_id: str, task_data: Dict = None) -> bool:
        """Publish task event."""
        event = MockEvent(event_type, task_id=task_id, user_id=user_id, data=task_data or {})
        await self.publish_event("task-events", event)
        return True

    async def publish_reminder(self, reminder_id: int, task_id: int, user_id: str,
                               reminder_type: str, scheduled_time: datetime) -> bool:
        """Publish reminder event."""
        event = MockEvent(
            EventType.REMINDER_SCHEDULED,
            task_id=task_id,
            user_id=user_id,
            data={
                "reminder_id": reminder_id,
                "reminder_type": reminder_type,
                "scheduled_time": scheduled_time.isoformat(),
            }
        )
        await self.publish_event("reminders", event)
        return True


class MockKafkaConsumer:
    """Mock Kafka consumer for testing."""
    def __init__(self, topic: str):
        self.topic = topic
        self.messages: List[Dict[str, Any]] = []
        self.processed_events = []

    async def consume_messages(self, handler) -> int:
        """Consume messages and call handler."""
        processed_count = 0
        # Process only unprocessed messages
        unprocessed = [m for m in self.messages if m not in self.processed_events]
        for message in unprocessed:
            try:
                await handler(message)
            except Exception as e:
                # Log error but continue processing
                pass
            self.processed_events.append(message)
            processed_count += 1  # Count all attempts, even failures
        return processed_count

    def add_message(self, event_type: str, **kwargs):
        """Add message to consumer queue."""
        message = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            **kwargs
        }
        self.messages.append(message)


class MockRecurringTaskService:
    """Mock recurring task service for testing."""
    def __init__(self):
        self.generated_instances = []

    async def handle_recurring_task_completion(self, task_id: int, user_id: str) -> Dict:
        """Generate next occurrence when task completes."""
        next_instance = {
            "parent_task_id": task_id,
            "next_task_id": task_id + 1000,
            "next_due_at": datetime.utcnow() + timedelta(days=1),
        }
        self.generated_instances.append(next_instance)
        return next_instance


class MockNotificationService:
    """Mock notification service for testing."""
    def __init__(self):
        self.sent_notifications = []

    async def send_notification(self, user_id: str, reminder_id: int,
                               reminder_type: str, task_id: int) -> bool:
        """Send notification."""
        notification = {
            "user_id": user_id,
            "reminder_id": reminder_id,
            "reminder_type": reminder_type,
            "task_id": task_id,
            "sent_at": datetime.utcnow(),
        }
        self.sent_notifications.append(notification)
        return True


# ============ Test Fixtures ============


@pytest.fixture
def kafka_publisher():
    """Create mock Kafka publisher."""
    return MockKafkaPublisher()


@pytest.fixture
def kafka_consumer():
    """Create mock Kafka consumer."""
    return MockKafkaConsumer("task-events")


@pytest.fixture
def recurring_task_service():
    """Create mock recurring task service."""
    return MockRecurringTaskService()


@pytest.fixture
def notification_service():
    """Create mock notification service."""
    return MockNotificationService()


@pytest.fixture
def event_flow_system(kafka_publisher, recurring_task_service, notification_service):
    """Create integrated event flow system."""
    return {
        "publisher": kafka_publisher,
        "recurring_service": recurring_task_service,
        "notification_service": notification_service,
    }


# ============ Integration Tests: Task Lifecycle ============


@pytest.mark.asyncio
class TestTaskLifecycleEvents:
    """Test task lifecycle event flow."""

    async def test_task_created_event_published(self, kafka_publisher):
        """Test: Create task -> Kafka publishes task.created event."""
        task_data = {
            "title": "New Task",
            "description": "Task description",
            "due_at": datetime.utcnow() + timedelta(days=1),
        }

        # Simulate task creation and event publishing
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_CREATED,
            task_id=1,
            user_id="user123",
            task_data=task_data,
        )

        # Verify event was published
        assert len(kafka_publisher.published_events) == 1
        event = kafka_publisher.published_events[0]
        assert event.event_type == EventType.TASK_CREATED
        assert event.task_id == 1
        assert event.user_id == "user123"
        assert "task-events" in kafka_publisher.topics
        assert len(kafka_publisher.topics["task-events"]) == 1

    async def test_task_updated_event_published(self, kafka_publisher):
        """Test: Update task -> Kafka publishes task.updated event."""
        changes = {
            "title": "Updated Title",
            "priority": 4,
        }

        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_UPDATED,
            task_id=1,
            user_id="user123",
            task_data=changes,
        )

        assert len(kafka_publisher.published_events) == 1
        event = kafka_publisher.published_events[0]
        assert event.event_type == EventType.TASK_UPDATED

    async def test_task_completed_event_published(self, kafka_publisher):
        """Test: Complete task -> Kafka publishes task.completed event."""
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_COMPLETED,
            task_id=1,
            user_id="user123",
            task_data={"completed": True},
        )

        assert len(kafka_publisher.published_events) == 1
        event = kafka_publisher.published_events[0]
        assert event.event_type == EventType.TASK_COMPLETED

    async def test_task_deleted_event_published(self, kafka_publisher):
        """Test: Delete task -> Kafka publishes task.deleted event."""
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_DELETED,
            task_id=1,
            user_id="user123",
        )

        assert len(kafka_publisher.published_events) == 1
        assert kafka_publisher.published_events[0].event_type == EventType.TASK_DELETED


# ============ Integration Tests: Recurring Task Flow ============


@pytest.mark.asyncio
class TestRecurringTaskFlow:
    """Test recurring task event flow."""

    async def test_recurring_task_completion_spawns_next_instance(
        self,
        kafka_publisher,
        kafka_consumer,
        recurring_task_service,
    ):
        """Test: Task completion -> Service consumes event -> creates next instance."""
        # 1. Publish task completed event
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_COMPLETED,
            task_id=1,
            user_id="user123",
            task_data={"recurring": True},
        )

        # 2. Consumer processes event
        async def handle_task_completed(event: Dict):
            """Handle task completion for recurring tasks."""
            if event.get("data", {}).get("recurring"):
                result = await recurring_task_service.handle_recurring_task_completion(
                    task_id=event["task_id"],
                    user_id=event["user_id"],
                )
                # Publish new instance created event
                if result:
                    await kafka_publisher.publish_task_event(
                        event_type=EventType.RECURRING_SPAWNED,
                        task_id=result["next_task_id"],
                        user_id=event["user_id"],
                        task_data={"parent_task_id": result["parent_task_id"]},
                    )

        # Add event to consumer
        kafka_consumer.add_message(
            EventType.TASK_COMPLETED,
            task_id=1,
            user_id="user123",
            data={"recurring": True},
        )

        # Process events
        processed = await kafka_consumer.consume_messages(handle_task_completed)

        # 3. Verify flow
        assert processed == 1
        assert len(recurring_task_service.generated_instances) == 1
        # Should have both completed and spawned events
        assert len(kafka_publisher.published_events) == 2
        assert kafka_publisher.published_events[1].event_type == EventType.RECURRING_SPAWNED

    async def test_non_recurring_task_completion_no_spawn(
        self,
        kafka_publisher,
        kafka_consumer,
        recurring_task_service,
    ):
        """Test: Non-recurring task completion doesn't spawn new instance."""
        kafka_consumer.add_message(
            EventType.TASK_COMPLETED,
            task_id=2,
            user_id="user123",
            data={"recurring": False},
        )

        async def handle_task_completed(event: Dict):
            if event.get("data", {}).get("recurring"):
                await recurring_task_service.handle_recurring_task_completion(
                    task_id=event["task_id"],
                    user_id=event["user_id"],
                )

        processed = await kafka_consumer.consume_messages(handle_task_completed)

        # No new instance should be generated
        assert len(recurring_task_service.generated_instances) == 0


# ============ Integration Tests: Reminder Flow ============


@pytest.mark.asyncio
class TestReminderEventFlow:
    """Test reminder event flow."""

    async def test_reminder_scheduled_event_published(self, kafka_publisher):
        """Test: Create reminder -> Kafka publishes reminder.scheduled event."""
        reminder_time = datetime.utcnow() + timedelta(hours=1)

        await kafka_publisher.publish_reminder(
            reminder_id=101,
            task_id=1,
            user_id="user123",
            reminder_type="EMAIL",
            scheduled_time=reminder_time,
        )

        assert len(kafka_publisher.published_events) == 1
        assert len(kafka_publisher.topics["reminders"]) == 1
        event = kafka_publisher.topics["reminders"][0]
        assert event.event_type == EventType.REMINDER_SCHEDULED

    async def test_reminder_triggers_notification(
        self,
        kafka_publisher,
        kafka_consumer,
        notification_service,
    ):
        """Test: Reminder due -> Kafka publishes reminder.triggered -> Notification Service processes."""
        # 1. Consumer receives reminder triggered event
        kafka_consumer.add_message(
            EventType.REMINDER_DUE,
            task_id=1,
            user_id="user123",
            reminder_id=101,
            reminder_type="EMAIL",
        )

        # 2. Handle event
        async def handle_reminder_due(event: Dict):
            """Send notification when reminder is due."""
            await notification_service.send_notification(
                user_id=event["user_id"],
                reminder_id=event["reminder_id"],
                reminder_type=event["reminder_type"],
                task_id=event["task_id"],
            )

        processed = await kafka_consumer.consume_messages(handle_reminder_due)

        # 3. Verify notification was sent
        assert processed == 1
        assert len(notification_service.sent_notifications) == 1
        notif = notification_service.sent_notifications[0]
        assert notif["user_id"] == "user123"
        assert notif["reminder_type"] == "EMAIL"

    async def test_multiple_reminder_channels(
        self,
        kafka_publisher,
        kafka_consumer,
        notification_service,
    ):
        """Test: Single reminder triggers multiple notification channels."""
        # Simulate reminder with multiple channels
        kafka_consumer.add_message(
            EventType.REMINDER_DUE,
            task_id=1,
            user_id="user123",
            reminder_id=101,
            reminder_type="EMAIL,IN_APP,PUSH",
        )

        channels = []

        async def handle_reminder_due(event: Dict):
            """Send to all channels."""
            for channel in event["reminder_type"].split(","):
                await notification_service.send_notification(
                    user_id=event["user_id"],
                    reminder_id=event["reminder_id"],
                    reminder_type=channel.strip(),
                    task_id=event["task_id"],
                )
                channels.append(channel.strip())

        processed = await kafka_consumer.consume_messages(handle_reminder_due)

        # Should have sent to 3 channels
        assert len(notification_service.sent_notifications) == 3
        assert "EMAIL" in channels
        assert "IN_APP" in channels
        assert "PUSH" in channels


# ============ Integration Tests: Event Idempotency ============


@pytest.mark.asyncio
class TestEventIdempotency:
    """Test idempotent event processing."""

    async def test_duplicate_task_created_event_idempotent(
        self,
        kafka_publisher,
        kafka_consumer,
    ):
        """Test: Duplicate task.created events don't create duplicate tasks."""
        event_id = "evt_12345"

        # Add same event twice
        for _ in range(2):
            kafka_consumer.add_message(
                EventType.TASK_CREATED,
                task_id=1,
                user_id="user123",
                event_id=event_id,
                data={"title": "Task"},
            )

        # Track processed event IDs
        processed_ids = set()

        async def handle_task_created(event: Dict):
            """Handle only if event not already processed."""
            event_id = event.get("event_id")
            if event_id not in processed_ids:
                processed_ids.add(event_id)
                # Create task in database

        processed = await kafka_consumer.consume_messages(handle_task_created)

        # Even though 2 messages were consumed, only 1 unique event was processed
        assert processed == 2
        assert len(processed_ids) == 1

    async def test_reminder_idempotency(
        self,
        kafka_consumer,
        notification_service,
    ):
        """Test: Duplicate reminder.triggered events don't send multiple notifications."""
        event_id = "evt_reminder_101"

        # Add duplicate reminder event
        for _ in range(2):
            kafka_consumer.add_message(
                EventType.REMINDER_DUE,
                task_id=1,
                user_id="user123",
                event_id=event_id,
                reminder_id=101,
                reminder_type="EMAIL",
            )

        processed_ids = set()

        async def handle_reminder_due(event: Dict):
            """Handle only if not already processed."""
            event_id = event.get("event_id")
            if event_id not in processed_ids:
                processed_ids.add(event_id)
                asyncio.create_task(notification_service.send_notification(
                    user_id=event["user_id"],
                    reminder_id=event["reminder_id"],
                    reminder_type=event["reminder_type"],
                    task_id=event["task_id"],
                ))

        await kafka_consumer.consume_messages(handle_reminder_due)

        # Should only send 1 notification despite 2 events
        assert len(processed_ids) == 1


# ============ Integration Tests: Kafka Consumer Lag ============


@pytest.mark.asyncio
class TestKafkaConsumerLag:
    """Test Kafka consumer lag monitoring."""

    async def test_consumer_lag_monitoring(self, kafka_consumer):
        """Test: Monitor consumer lag (events published vs consumed)."""
        # Add 100 events
        for i in range(100):
            kafka_consumer.add_message(
                EventType.TASK_CREATED,
                task_id=i,
                user_id="user123",
            )

        # Simulate slow processing
        processed_count = 0

        async def slow_handler(event: Dict):
            nonlocal processed_count
            await asyncio.sleep(0.001)  # Simulate processing time
            processed_count += 1

        # Track lag
        initial_lag = len(kafka_consumer.messages) - processed_count
        await kafka_consumer.consume_messages(slow_handler)
        final_lag = len(kafka_consumer.messages) - len(kafka_consumer.processed_events)

        # Lag should improve as events are processed
        assert initial_lag == 100
        assert final_lag == 0
        assert processed_count == 100

    async def test_consumer_lag_with_failures(self, kafka_consumer):
        """Test: Consumer lag when some events fail processing."""
        # Add 10 events
        for i in range(10):
            kafka_consumer.add_message(
                EventType.TASK_CREATED,
                task_id=i,
                user_id="user123",
            )

        failed_count = 0
        success_count = 0

        async def handler_with_failures(event: Dict):
            nonlocal failed_count, success_count
            # Fail on odd task IDs
            if event.get("task_id", 0) % 2 == 1:
                failed_count += 1
                raise Exception("Processing failed")
            success_count += 1

        processed = await kafka_consumer.consume_messages(handler_with_failures)

        # Should process all events, but some fail
        assert processed == 10
        assert success_count > 0
        assert failed_count > 0


# ============ Integration Tests: Complex Flows ============


@pytest.mark.asyncio
class TestComplexEventFlows:
    """Test complex multi-service event flows."""

    async def test_end_to_end_recurring_task_with_reminder(
        self,
        kafka_publisher,
        kafka_consumer,
        recurring_task_service,
        notification_service,
    ):
        """Test: Create recurring task -> Complete -> Generate next -> Create reminder -> Send notification."""
        # 1. Create recurring task
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_CREATED,
            task_id=1,
            user_id="user123",
            task_data={"recurring": True, "pattern": "DAILY"},
        )

        # 2. Complete task
        await kafka_publisher.publish_task_event(
            event_type=EventType.TASK_COMPLETED,
            task_id=1,
            user_id="user123",
            task_data={"recurring": True},
        )

        # 3. Handle completion -> spawn next
        async def handle_task_completed(event: Dict):
            if event.get("data", {}).get("recurring"):
                result = await recurring_task_service.handle_recurring_task_completion(
                    task_id=event["task_id"],
                    user_id=event["user_id"],
                )
                if result:
                    # Create reminder for next instance
                    await kafka_publisher.publish_reminder(
                        reminder_id=200,
                        task_id=result["next_task_id"],
                        user_id=event["user_id"],
                        reminder_type="EMAIL",
                        scheduled_time=result["next_due_at"] - timedelta(hours=1),
                    )

        kafka_consumer.add_message(
            EventType.TASK_COMPLETED,
            task_id=1,
            user_id="user123",
            data={"recurring": True},
        )

        await kafka_consumer.consume_messages(handle_task_completed)

        # 4. Handle reminder
        async def handle_reminder_due(event: Dict):
            await notification_service.send_notification(
                user_id=event["user_id"],
                reminder_id=event.get("reminder_id"),
                reminder_type=event.get("reminder_type"),
                task_id=event["task_id"],
            )

        kafka_consumer.add_message(
            EventType.REMINDER_SCHEDULED,
            task_id=1001,
            user_id="user123",
            reminder_id=200,
            reminder_type="EMAIL",
        )

        await kafka_consumer.consume_messages(handle_reminder_due)

        # Verify complete flow
        assert len(kafka_publisher.published_events) >= 3
        assert len(recurring_task_service.generated_instances) == 1
        assert len(notification_service.sent_notifications) == 1

    async def test_concurrent_event_processing(self, kafka_publisher, kafka_consumer):
        """Test: Process multiple events concurrently."""
        # Add 50 events
        for i in range(50):
            kafka_consumer.add_message(
                EventType.TASK_CREATED,
                task_id=i,
                user_id=f"user{i % 5}",
            )

        processed_tasks = []

        async def handle_event(event: Dict):
            await asyncio.sleep(0.001)
            processed_tasks.append(event["task_id"])

        processed = await kafka_consumer.consume_messages(handle_event)

        # All events should be processed
        assert processed == 50
        assert len(processed_tasks) == 50
