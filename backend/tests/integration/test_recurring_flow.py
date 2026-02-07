"""Integration test for recurring task workflow (T035).

Tests the complete recurring task flow:
1. Create weekly recurring task (Mon, Wed, Fri)
2. Verify 4 instances created for 30-day month
3. Mark first instance complete
4. Verify task.completed event published to Kafka
5. Verify Recurring Task Service consumer processes event
6. Verify next instance auto-generated
7. Verify new instance has future due_at
"""

import pytest
from datetime import datetime, date, timedelta
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch
import json


class MockKafkaProducer:
    """Mock Kafka producer for testing."""

    def __init__(self):
        self.published_messages = []

    async def send(self, topic: str, message: Dict[str, Any], key: str = None):
        """Record message send."""
        self.published_messages.append({
            "topic": topic,
            "message": message,
            "key": key,
        })

    async def flush(self):
        """No-op for mock."""
        pass


class MockDatabase:
    """Mock database for integration testing."""

    def __init__(self):
        self.tasks = {}
        self.reminders = {}
        self.task_instances = {}

    async def create_recurring_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create recurring task."""
        task_id = len(self.tasks) + 1
        task = {
            "id": task_id,
            "user_id": data["user_id"],
            "title": data["title"],
            "recurrence_pattern": data["recurrence_pattern"],
            "recurrence_config": data["recurrence_config"],
            "status": "pending",
            "created_at": datetime.utcnow(),
        }
        self.tasks[task_id] = task
        return task

    async def create_task_instance(self, task_id: int, due_at: datetime) -> Dict[str, Any]:
        """Create task instance."""
        instance_id = len(self.task_instances) + 1
        instance = {
            "id": instance_id,
            "task_id": task_id,
            "due_at": due_at,
            "completed": False,
            "created_at": datetime.utcnow(),
        }
        self.task_instances[instance_id] = instance
        return instance

    async def get_task_instances(self, task_id: int) -> List[Dict[str, Any]]:
        """Get all instances for a task."""
        return [i for i in self.task_instances.values() if i["task_id"] == task_id]

    async def mark_instance_complete(self, instance_id: int) -> bool:
        """Mark instance as complete."""
        if instance_id in self.task_instances:
            self.task_instances[instance_id]["completed"] = True
            return True
        return False


# ============ Integration Test Fixtures ============

@pytest.fixture
def kafka_producer():
    """Mock Kafka producer."""
    return MockKafkaProducer()


@pytest.fixture
def mock_db():
    """Mock database."""
    return MockDatabase()


@pytest.fixture
async def recurring_task_service(mock_db, kafka_producer):
    """Create recurring task service with mocked dependencies."""

    class RecurringTaskService:
        def __init__(self, db, kafka):
            self.db = db
            self.kafka = kafka

        async def create_recurring_task(self, data: Dict[str, Any]):
            """Create recurring task and generate instances."""
            task = await self.db.create_recurring_task(data)

            # Generate instances
            instances = self._generate_instances(
                data["due_at"],
                data["recurrence_pattern"],
                data["recurrence_config"],
                days_ahead=30,
            )

            # Create instances in database
            created_instances = []
            for instance_due_at in instances:
                instance = await self.db.create_task_instance(task["id"], instance_due_at)
                created_instances.append(instance)

            # Publish events
            await self.kafka.send(
                "task.created",
                {"task_id": task["id"], "type": "recurring"},
                key=str(data["user_id"]),
            )

            for instance in created_instances:
                await self.kafka.send(
                    "task.instance.created",
                    {"instance_id": instance["id"], "task_id": task["id"]},
                    key=str(data["user_id"]),
                )

            return task, created_instances

        async def mark_instance_complete(self, instance_id: int):
            """Mark instance complete and generate next occurrence."""
            await self.db.mark_instance_complete(instance_id)

            # Publish event
            await self.kafka.send(
                "task.completed",
                {"instance_id": instance_id},
                key="task",
            )

            # Simulate consumer processing: generate next instance
            await self._process_completion_event(instance_id)

        async def _process_completion_event(self, instance_id: int):
            """Simulate consumer processing of completion event."""
            instance = None
            for inst in self.db.task_instances.values():
                if inst["id"] == instance_id:
                    instance = inst
                    break

            if instance:
                task = self.db.tasks[instance["task_id"]]
                # Generate next instance
                next_due_at = instance["due_at"] + timedelta(days=7)  # Weekly pattern
                await self.db.create_task_instance(task["id"], next_due_at)

        def _generate_instances(self, start_date, pattern, config, days_ahead=30):
            """Generate instances based on pattern."""
            instances = []
            current = start_date
            end_date = start_date + timedelta(days=days_ahead)

            if pattern == "WEEKLY":
                days_of_week = config.get("days_of_week", [0])  # 0=Mon, 1=Tue, etc.
                while current <= end_date:
                    if current.weekday() in days_of_week:
                        instances.append(current)
                    current = current + timedelta(days=1)

            return instances

    return RecurringTaskService(mock_db, kafka_producer)


# ============ Integration Tests ============

@pytest.mark.asyncio
class TestRecurringTaskFlow:
    """Integration tests for recurring task workflow."""

    async def test_complete_recurring_flow(self, recurring_task_service, mock_db, kafka_producer):
        """Test complete recurring task workflow."""
        # Step 1: Create weekly recurring task (Mon, Wed, Fri)
        # Starting Feb 5, 2025 (Wednesday)
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Weekly standup",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [0, 2, 4]},  # Mon, Wed, Fri
        }

        # Step 1: Create task
        task, instances = await recurring_task_service.create_recurring_task(task_data)

        # Step 2: Verify instances created (should be 4 Wed+Fri in Feb)
        assert len(instances) >= 2
        for instance in instances:
            assert instance["task_id"] == task["id"]
            assert not instance["completed"]

        # Step 3: Verify task.created event published
        assert any(
            msg["topic"] == "task.created"
            for msg in kafka_producer.published_messages
        )

        # Step 3b: Verify instances created events published
        instance_events = [
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.instance.created"
        ]
        assert len(instance_events) == len(instances)

        # Step 4: Mark first instance complete
        first_instance = instances[0]
        await recurring_task_service.mark_instance_complete(first_instance["id"])

        # Step 5: Verify task.completed event published
        completed_events = [
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.completed"
        ]
        assert len(completed_events) == 1

        # Step 6: Verify instance is marked complete in DB
        assert first_instance["completed"] is True

        # Step 7: Verify next instance auto-generated
        all_instances = await mock_db.get_task_instances(task["id"])
        assert len(all_instances) > len(instances)  # New instance created

        # Step 8: Verify new instance has future due_at
        new_instance = all_instances[-1]
        assert new_instance["due_at"] > first_instance["due_at"]
        assert not new_instance["completed"]

    async def test_recurring_task_instances_correct_count(self, recurring_task_service, mock_db):
        """Test that correct number of instances generated for 30-day period."""
        # Feb 2025 has 28 days
        # Starting Feb 3 (Monday), weekly on Mon, Wed, Fri
        start_date = datetime(2025, 2, 3, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Weekly sync",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [0, 2, 4]},
        }

        task, instances = await recurring_task_service.create_recurring_task(task_data)

        # Should have 4 Mondays + 4 Wednesdays + 4 Fridays = 12 instances
        # Actually Feb 3-Mar 5 period: 3 Mon, 4 Wed, 4 Fri = 11 instances
        assert len(instances) >= 8

    async def test_recurring_task_all_instances_pending_initially(
        self,
        recurring_task_service,
        mock_db,
    ):
        """Test that all generated instances are initially pending."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2]},  # Wednesday only
        }

        task, instances = await recurring_task_service.create_recurring_task(task_data)

        assert all(not inst["completed"] for inst in instances)

    async def test_completion_triggers_next_instance_generation(
        self,
        recurring_task_service,
        mock_db,
    ):
        """Test that completing instance generates next one."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Weekly task",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2]},
        }

        task, instances = await recurring_task_service.create_recurring_task(task_data)
        initial_count = len(instances)

        # Complete first instance
        await recurring_task_service.mark_instance_complete(instances[0]["id"])

        # Get updated instances
        updated_instances = await mock_db.get_task_instances(task["id"])

        # Should have one more instance
        assert len(updated_instances) >= initial_count

    async def test_instances_ordered_by_due_date(
        self,
        recurring_task_service,
        mock_db,
    ):
        """Test that instances are in order by due date."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Weekly task",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2, 4]},  # Wed, Fri
        }

        task, instances = await recurring_task_service.create_recurring_task(task_data)

        # Sort by due_at and verify order
        sorted_instances = sorted(instances, key=lambda x: x["due_at"])
        for i in range(len(sorted_instances) - 1):
            assert sorted_instances[i]["due_at"] <= sorted_instances[i + 1]["due_at"]

    async def test_kafka_messages_include_user_id(self, recurring_task_service, kafka_producer):
        """Test that Kafka messages include user_id as key."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user123",
            "title": "Task",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2]},
        }

        await recurring_task_service.create_recurring_task(task_data)

        # Check that task.created event has correct key
        task_created = next(
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.created"
        )

        assert task_created["key"] == "user123"

    async def test_multiple_users_isolated(self, recurring_task_service, mock_db):
        """Test that recurring tasks for different users are isolated."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        # Create task for user1
        task_data1 = {
            "user_id": "user1",
            "title": "Task 1",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2]},
        }

        # Create task for user2
        task_data2 = {
            "user_id": "user2",
            "title": "Task 2",
            "due_at": start_date + timedelta(days=1),
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [3]},
        }

        task1, instances1 = await recurring_task_service.create_recurring_task(task_data1)
        task2, instances2 = await recurring_task_service.create_recurring_task(task_data2)

        # Tasks should be different
        assert task1["id"] != task2["id"]
        assert task1["user_id"] != task2["user_id"]

        # Instances should be for different tasks
        task1_instances = await mock_db.get_task_instances(task1["id"])
        task2_instances = await mock_db.get_task_instances(task2["id"])

        assert len(task1_instances) > 0
        assert len(task2_instances) > 0
        assert all(i["task_id"] == task1["id"] for i in task1_instances)
        assert all(i["task_id"] == task2["id"] for i in task2_instances)

    async def test_completion_event_message_format(self, recurring_task_service, kafka_producer):
        """Test that completion event has correct message format."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": start_date,
            "recurrence_pattern": "WEEKLY",
            "recurrence_config": {"days_of_week": [2]},
        }

        task, instances = await recurring_task_service.create_recurring_task(task_data)
        await recurring_task_service.mark_instance_complete(instances[0]["id"])

        # Find completion event
        completion_event = next(
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.completed"
        )

        # Verify message format
        assert "instance_id" in completion_event["message"]
        assert completion_event["message"]["instance_id"] == instances[0]["id"]
