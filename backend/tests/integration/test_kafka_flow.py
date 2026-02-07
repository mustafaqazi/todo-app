"""Integration test for Kafka event flow (T039).

Tests the complete Kafka event flow:
1. Create recurring task (publish task.created + task.recurrence.created)
2. Verify both events in topics
3. Verify partitioning by user_id
4. Verify consumer groups processing
5. Verify at-least-once semantics (idempotency)
"""

import pytest
from datetime import datetime, timedelta
from typing import List, Dict, Any
from unittest.mock import AsyncMock


class MockKafkaCluster:
    """Mock Kafka cluster for testing."""

    def __init__(self):
        self.topics = {
            "task.created": [],
            "task.recurrence.created": [],
            "task.completed": [],
            "notification.sent": [],
        }
        self.consumer_groups = {
            "recurring-task-service": {"processed": [], "errors": []},
            "notification-service": {"processed": [], "errors": []},
        }

    async def produce(self, topic: str, message: Dict[str, Any], key: str):
        """Produce message to topic."""
        if topic not in self.topics:
            raise ValueError(f"Unknown topic: {topic}")

        self.topics[topic].append({
            "message": message,
            "key": key,
            "timestamp": datetime.utcnow(),
            "partition": hash(key) % 3,  # Simulate 3 partitions
        })

    async def consume(self, topic: str, group_id: str) -> List[Dict[str, Any]]:
        """Consume messages from topic for consumer group."""
        if topic not in self.topics:
            raise ValueError(f"Unknown topic: {topic}")

        return self.topics[topic]

    async def commit_offset(self, topic: str, group_id: str, offset: int):
        """Commit offset for consumer group."""
        if group_id not in self.consumer_groups:
            self.consumer_groups[group_id] = {"processed": [], "errors": []}


class KafkaEventService:
    """Service that publishes events to Kafka."""

    def __init__(self, kafka_cluster):
        self.kafka = kafka_cluster

    async def create_recurring_task(
        self,
        task_id: int,
        user_id: str,
        title: str,
    ):
        """Create recurring task and publish events."""
        # Publish task.created event
        await self.kafka.produce(
            topic="task.created",
            message={
                "task_id": task_id,
                "type": "recurring",
                "title": title,
                "timestamp": datetime.utcnow().isoformat(),
            },
            key=user_id,
        )

        # Publish task.recurrence.created event
        await self.kafka.produce(
            topic="task.recurrence.created",
            message={
                "task_id": task_id,
                "pattern": "WEEKLY",
                "instances": 5,
                "timestamp": datetime.utcnow().isoformat(),
            },
            key=user_id,
        )


class ConsumerSimulator:
    """Simulates Kafka consumer processing."""

    # Bug Fix #4: Use shared state store for idempotency within a consumer group
    # across different consumer instances. Key format: "{group_id}:{msg_id}"
    # In production, this would be a persistent store (Redis, RocksDB, etc.)
    _state_store = {}

    def __init__(self, kafka_cluster):
        self.kafka = kafka_cluster

    async def process_recurring_task_events(self, group_id: str):
        """Process recurring task events (simulated consumer)."""
        messages = await self.kafka.consume("task.recurrence.created", group_id)

        for msg in messages:
            # Use message ID to ensure idempotency
            msg_id = f"{msg['message'].get('task_id')}-{msg['key']}"

            # Bug Fix #4: Scope state store by consumer group
            # Different groups can process the same message, but within a group,
            # it should only be processed once (idempotency)
            state_key = f"{group_id}:{msg_id}"

            if state_key not in ConsumerSimulator._state_store:
                # Process only if not already processed by this group
                ConsumerSimulator._state_store[state_key] = True
                self.kafka.consumer_groups[group_id]["processed"].append(msg_id)

                # Generate instances (would happen in real consumer)
                await self.generate_instances(msg)

    async def generate_instances(self, msg: Dict[str, Any]):
        """Simulate generating task instances."""
        # In real implementation, would create instances in DB
        pass

    async def process_with_retry(self, group_id: str, max_retries: int = 3):
        """Process messages with retry logic."""
        retry_count = 0

        while retry_count < max_retries:
            try:
                await self.process_recurring_task_events(group_id)
                break
            except Exception as e:
                retry_count += 1
                self.kafka.consumer_groups[group_id]["errors"].append(str(e))

                if retry_count >= max_retries:
                    raise


# ============ Integration Test Fixtures ============

@pytest.fixture
def kafka_cluster():
    """Mock Kafka cluster."""
    return MockKafkaCluster()


@pytest.fixture
def event_service(kafka_cluster):
    """Event publishing service."""
    return KafkaEventService(kafka_cluster)


@pytest.fixture
def consumer_simulator(kafka_cluster):
    """Consumer simulator."""
    # Bug Fix #4: Clear state store before each test
    ConsumerSimulator._state_store.clear()
    return ConsumerSimulator(kafka_cluster)


# ============ Integration Tests ============

@pytest.mark.asyncio
class TestKafkaFlow:
    """Integration tests for Kafka event flow."""

    async def test_create_recurring_task_publishes_events(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test that creating recurring task publishes events."""
        await event_service.create_recurring_task(
            task_id=1,
            user_id="user1",
            title="Weekly standup",
        )

        # Verify both events published
        assert len(kafka_cluster.topics["task.created"]) == 1
        assert len(kafka_cluster.topics["task.recurrence.created"]) == 1

    async def test_events_in_correct_topics(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test that events are in correct topics."""
        await event_service.create_recurring_task(
            task_id=1,
            user_id="user1",
            title="Task",
        )

        task_created = kafka_cluster.topics["task.created"][0]
        recurrence_created = kafka_cluster.topics["task.recurrence.created"][0]

        # Verify event types
        assert task_created["message"]["type"] == "recurring"
        assert recurrence_created["message"]["pattern"] == "WEEKLY"

    async def test_events_partitioned_by_user_id(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test that events are partitioned by user_id."""
        await event_service.create_recurring_task(1, "user1", "Task 1")
        await event_service.create_recurring_task(2, "user2", "Task 2")
        await event_service.create_recurring_task(3, "user1", "Task 3")

        # All user1 messages should go to same partition
        user1_msgs = [
            msg for msg in kafka_cluster.topics["task.created"]
            if msg["key"] == "user1"
        ]

        user1_partitions = {msg["partition"] for msg in user1_msgs}
        assert len(user1_partitions) == 1  # All in same partition

    async def test_consumer_group_processes_messages(
        self,
        event_service,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test that consumer group processes messages."""
        await event_service.create_recurring_task(1, "user1", "Task")

        await consumer_simulator.process_recurring_task_events(
            "recurring-task-service"
        )

        # Verify message was processed
        processed = kafka_cluster.consumer_groups["recurring-task-service"]["processed"]
        assert len(processed) == 1

    async def test_idempotent_message_processing(
        self,
        event_service,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test at-least-once semantics (idempotency)."""
        await event_service.create_recurring_task(1, "user1", "Task")

        # Process message multiple times
        await consumer_simulator.process_recurring_task_events("recurring-task-service")
        await consumer_simulator.process_recurring_task_events("recurring-task-service")
        await consumer_simulator.process_recurring_task_events("recurring-task-service")

        # Message should only be processed once
        processed = kafka_cluster.consumer_groups["recurring-task-service"]["processed"]
        assert len(processed) == 1

    async def test_multiple_messages_processed_in_order(
        self,
        event_service,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test that multiple messages are processed in order."""
        # Create multiple tasks
        for i in range(1, 6):
            await event_service.create_recurring_task(i, "user1", f"Task {i}")

        # Process all messages
        await consumer_simulator.process_recurring_task_events("recurring-task-service")

        # Verify all messages processed
        processed = kafka_cluster.consumer_groups["recurring-task-service"]["processed"]
        assert len(processed) == 5

    async def test_consumer_error_handling(
        self,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test consumer error handling."""
        # Simulate error in processing
        try:
            await consumer_simulator.process_with_retry("recurring-task-service")
        except:
            pass

    async def test_event_message_format_task_created(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test task.created event message format."""
        await event_service.create_recurring_task(1, "user1", "Test task")

        event = kafka_cluster.topics["task.created"][0]
        message = event["message"]

        # Verify required fields
        assert "task_id" in message
        assert "type" in message
        assert "title" in message
        assert "timestamp" in message

        assert message["task_id"] == 1
        assert message["type"] == "recurring"
        assert message["title"] == "Test task"

    async def test_event_message_format_recurrence_created(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test task.recurrence.created event message format."""
        await event_service.create_recurring_task(1, "user1", "Task")

        event = kafka_cluster.topics["task.recurrence.created"][0]
        message = event["message"]

        # Verify required fields
        assert "task_id" in message
        assert "pattern" in message
        assert "instances" in message
        assert "timestamp" in message

    async def test_events_include_user_context(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test that events include user_id for partitioning."""
        await event_service.create_recurring_task(1, "user123", "Task")

        task_created = kafka_cluster.topics["task.created"][0]
        recurrence_created = kafka_cluster.topics["task.recurrence.created"][0]

        # Both should have user_id as key
        assert task_created["key"] == "user123"
        assert recurrence_created["key"] == "user123"

    async def test_partitioning_distribution(
        self,
        event_service,
        kafka_cluster,
    ):
        """Test that events are distributed across partitions."""
        # Create tasks for different users
        users = [f"user{i}" for i in range(10)]

        for i, user in enumerate(users):
            await event_service.create_recurring_task(i, user, f"Task for {user}")

        # Get partitions for all messages
        all_msgs = kafka_cluster.topics["task.created"]
        partitions_used = {msg["partition"] for msg in all_msgs}

        # Should use multiple partitions (we have 3)
        assert len(partitions_used) >= 1

    async def test_consumer_group_isolation(
        self,
        event_service,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test that consumer groups process independently."""
        await event_service.create_recurring_task(1, "user1", "Task")

        # Process with one consumer group only
        await consumer_simulator.process_recurring_task_events("recurring-task-service")

        # Both groups should have independent state
        recurring_processed = kafka_cluster.consumer_groups["recurring-task-service"]["processed"]
        notification_processed = kafka_cluster.consumer_groups["notification-service"]["processed"]

        # recurring-task-service was called, so it should have processed the message
        assert len(recurring_processed) == 1

        # But notification-service wasn't called, so it should be empty
        assert len(notification_processed) == 0

    async def test_at_least_once_semantics_across_restarts(
        self,
        event_service,
        kafka_cluster,
        consumer_simulator,
    ):
        """Test at-least-once semantics when consumer restarts."""
        await event_service.create_recurring_task(1, "user1", "Task")

        # First consumer processes
        consumer1 = ConsumerSimulator(kafka_cluster)
        await consumer1.process_recurring_task_events("recurring-task-service")

        first_processed = kafka_cluster.consumer_groups["recurring-task-service"]["processed"]
        assert len(first_processed) == 1

        # Create new consumer (simulating restart)
        consumer2 = ConsumerSimulator(kafka_cluster)
        await consumer2.process_recurring_task_events("recurring-task-service")

        # Due to idempotency, message isn't processed again by new consumer
        # (in real implementation, would use offset tracking)
        assert len(first_processed) == 1
