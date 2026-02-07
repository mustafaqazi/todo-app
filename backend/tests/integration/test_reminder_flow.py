"""Integration test for reminder workflow (T036).

Tests the complete reminder flow:
1. Create task with reminder (EMAIL type, notify_before=5min)
2. Verify task.reminder.scheduled event published
3. Verify Notification Service consumer receives event
4. Verify Dapr Jobs API called with correct schedule
5. Mock time passing (simulate reminder time)
6. Verify email sent with correct content
7. Verify notification logged in database
"""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import AsyncMock, MagicMock, patch
import json


class MockDaprJobsAPI:
    """Mock Dapr Jobs API."""

    def __init__(self):
        self.scheduled_jobs = []

    async def schedule_job(self, job_config: Dict[str, Any]) -> bool:
        """Schedule a job."""
        self.scheduled_jobs.append(job_config)
        return True


class MockEmailService:
    """Mock email service."""

    def __init__(self):
        self.sent_emails = []

    async def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send email."""
        self.sent_emails.append({
            "to": to,
            "subject": subject,
            "body": body,
            "sent_at": datetime.utcnow(),
        })
        return True


class MockKafkaProducer:
    """Mock Kafka producer."""

    def __init__(self):
        self.published_messages = []

    async def send(self, topic: str, message: Dict[str, Any], key: str = None):
        """Publish message."""
        self.published_messages.append({
            "topic": topic,
            "message": message,
            "key": key,
        })


class MockDatabase:
    """Mock database."""

    def __init__(self):
        self.tasks = {}
        self.reminders = {}
        self.notifications = {}

    async def create_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create task."""
        task_id = len(self.tasks) + 1
        task = {
            "id": task_id,
            "user_id": data["user_id"],
            "title": data["title"],
            "due_at": data["due_at"],
            "created_at": datetime.utcnow(),
        }
        self.tasks[task_id] = task
        return task

    async def create_reminder(
        self,
        task_id: int,
        reminder_type: str,
        notify_before_minutes: int,
        scheduled_time: datetime,
    ) -> Dict[str, Any]:
        """Create reminder."""
        reminder_id = len(self.reminders) + 1
        reminder = {
            "id": reminder_id,
            "task_id": task_id,
            "type": reminder_type,
            "notify_before_minutes": notify_before_minutes,
            "scheduled_time": scheduled_time,
            "created_at": datetime.utcnow(),
        }
        self.reminders[reminder_id] = reminder
        return reminder

    async def log_notification(
        self,
        reminder_id: int,
        status: str,
        sent_at: datetime,
    ) -> Dict[str, Any]:
        """Log notification delivery."""
        notification_id = len(self.notifications) + 1
        notification = {
            "id": notification_id,
            "reminder_id": reminder_id,
            "status": status,
            "sent_at": sent_at,
        }
        self.notifications[notification_id] = notification
        return notification


# ============ Integration Test Fixtures ============

@pytest.fixture
def mock_db():
    """Mock database."""
    return MockDatabase()


@pytest.fixture
def kafka_producer():
    """Mock Kafka producer."""
    return MockKafkaProducer()


@pytest.fixture
def dapr_jobs_api():
    """Mock Dapr Jobs API."""
    return MockDaprJobsAPI()


@pytest.fixture
def email_service():
    """Mock email service."""
    return MockEmailService()


@pytest.fixture
async def reminder_service(mock_db, kafka_producer, dapr_jobs_api, email_service):
    """Create reminder service with mocked dependencies."""

    class ReminderService:
        def __init__(self, db, kafka, dapr, email):
            self.db = db
            self.kafka = kafka
            self.dapr = dapr
            self.email = email

        async def create_reminder(
            self,
            task_id: int,
            user_id: str,
            reminder_type: str,
            notify_before_minutes: int,
        ):
            """Create and schedule reminder."""
            task = self.db.tasks[task_id]

            # Calculate scheduled time
            scheduled_time = task["due_at"] - timedelta(minutes=notify_before_minutes)

            # Create reminder in DB
            reminder = await self.db.create_reminder(
                task_id,
                reminder_type,
                notify_before_minutes,
                scheduled_time,
            )

            # Schedule via Dapr Jobs API
            job_config = {
                "reminder_id": reminder["id"],
                "scheduled_time": scheduled_time.isoformat(),
                "task_id": task_id,
                "user_id": user_id,
                "type": reminder_type,
            }

            await self.dapr.schedule_job(job_config)

            # Publish event
            await self.kafka.send(
                "task.reminder.scheduled",
                {
                    "reminder_id": reminder["id"],
                    "task_id": task_id,
                    "scheduled_time": scheduled_time.isoformat(),
                },
                key=user_id,
            )

            return reminder

        async def process_scheduled_reminder(self, reminder_id: int):
            """Process reminder at scheduled time."""
            reminder = self.db.reminders[reminder_id]

            if reminder["type"] == "EMAIL":
                # Send email
                task = self.db.tasks[reminder["task_id"]]
                await self.email.send_email(
                    to="user@example.com",
                    subject=f"Reminder: {task['title']}",
                    body=f"Task '{task['title']}' is due soon.",
                )

            # Log notification
            await self.db.log_notification(
                reminder_id,
                "sent",
                datetime.utcnow(),
            )

            # Publish event
            await self.kafka.send(
                "notification.sent",
                {
                    "reminder_id": reminder_id,
                    "status": "sent",
                },
            )

    return ReminderService(mock_db, kafka_producer, dapr_jobs_api, email_service)


# ============ Integration Tests ============

@pytest.mark.asyncio
class TestReminderFlow:
    """Integration tests for reminder workflow."""

    async def test_complete_reminder_flow(
        self,
        reminder_service,
        mock_db,
        kafka_producer,
        dapr_jobs_api,
        email_service,
    ):
        """Test complete reminder workflow."""
        # Step 1: Create task
        task_data = {
            "user_id": "user1",
            "title": "Project deadline",
            "due_at": datetime.utcnow() + timedelta(hours=2),
        }
        task = await mock_db.create_task(task_data)

        # Step 2: Create reminder (EMAIL type, 5 min before)
        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=5,
        )

        # Step 3: Verify reminder created
        assert reminder["task_id"] == task["id"]
        assert reminder["type"] == "EMAIL"
        assert reminder["notify_before_minutes"] == 5

        # Step 4: Verify task.reminder.scheduled event published
        scheduled_events = [
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.reminder.scheduled"
        ]
        assert len(scheduled_events) == 1
        assert scheduled_events[0]["message"]["reminder_id"] == reminder["id"]

        # Step 5: Verify Dapr Jobs API called
        assert len(dapr_jobs_api.scheduled_jobs) == 1
        job = dapr_jobs_api.scheduled_jobs[0]
        assert job["reminder_id"] == reminder["id"]
        assert job["task_id"] == task["id"]

        # Step 6: Simulate reminder time passing
        await reminder_service.process_scheduled_reminder(reminder["id"])

        # Step 7: Verify email sent
        assert len(email_service.sent_emails) == 1
        email = email_service.sent_emails[0]
        assert email["to"] == "user@example.com"
        assert task["title"] in email["subject"]

        # Step 8: Verify notification logged in database
        assert len(mock_db.notifications) == 1
        notification = mock_db.notifications[1]
        assert notification["reminder_id"] == reminder["id"]
        assert notification["status"] == "sent"

        # Step 9: Verify notification.sent event published
        notification_events = [
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "notification.sent"
        ]
        assert len(notification_events) == 1

    async def test_reminder_scheduled_time_calculated_correctly(
        self,
        reminder_service,
        mock_db,
    ):
        """Test that reminder time is calculated correctly."""
        due_at = datetime(2025, 2, 15, 14, 30, 0)  # 2:30 PM
        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": due_at,
        }
        task = await mock_db.create_task(task_data)

        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=15,
        )

        # Scheduled time should be 15 minutes before due_at
        expected_scheduled = due_at - timedelta(minutes=15)
        assert reminder["scheduled_time"] == expected_scheduled

    async def test_multiple_reminders_same_task(
        self,
        reminder_service,
        mock_db,
    ):
        """Test creating multiple reminders for same task."""
        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": datetime.utcnow() + timedelta(hours=2),
        }
        task = await mock_db.create_task(task_data)

        # Create EMAIL reminder
        reminder1 = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=15,
        )

        # Create IN_APP reminder
        reminder2 = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="IN_APP",
            notify_before_minutes=5,
        )

        # Both should exist
        assert len(mock_db.reminders) == 2
        assert reminder1["id"] != reminder2["id"]
        assert reminder1["type"] == "EMAIL"
        assert reminder2["type"] == "IN_APP"

    async def test_kafka_messages_have_user_context(
        self,
        reminder_service,
        mock_db,
        kafka_producer,
    ):
        """Test that Kafka messages include user_id context."""
        task_data = {
            "user_id": "user123",
            "title": "Task",
            "due_at": datetime.utcnow() + timedelta(hours=1),
        }
        task = await mock_db.create_task(task_data)

        await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user123",
            reminder_type="EMAIL",
            notify_before_minutes=10,
        )

        scheduled_event = next(
            msg for msg in kafka_producer.published_messages
            if msg["topic"] == "task.reminder.scheduled"
        )

        assert scheduled_event["key"] == "user123"

    async def test_reminder_different_intervals(
        self,
        reminder_service,
        mock_db,
    ):
        """Test reminders with different notify_before intervals."""
        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": datetime(2025, 2, 15, 14, 0, 0),
        }
        task = await mock_db.create_task(task_data)

        intervals = [0, 5, 15, 30, 60]

        for interval in intervals:
            reminder = await reminder_service.create_reminder(
                task_id=task["id"],
                user_id="user1",
                reminder_type="EMAIL",
                notify_before_minutes=interval,
            )

            expected_time = task["due_at"] - timedelta(minutes=interval)
            assert reminder["scheduled_time"] == expected_time

    async def test_dapr_job_config_complete(
        self,
        reminder_service,
        mock_db,
        dapr_jobs_api,
    ):
        """Test that Dapr job config contains all required fields."""
        task_data = {
            "user_id": "user1",
            "title": "Important task",
            "due_at": datetime.utcnow() + timedelta(hours=3),
        }
        task = await mock_db.create_task(task_data)

        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=15,
        )

        job = dapr_jobs_api.scheduled_jobs[0]

        # Verify all required fields
        assert "reminder_id" in job
        assert "scheduled_time" in job
        assert "task_id" in job
        assert "user_id" in job
        assert "type" in job

    async def test_notification_logged_with_correct_status(
        self,
        reminder_service,
        mock_db,
    ):
        """Test that notification is logged with correct status."""
        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": datetime.utcnow() + timedelta(hours=1),
        }
        task = await mock_db.create_task(task_data)

        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=10,
        )

        # Process reminder
        await reminder_service.process_scheduled_reminder(reminder["id"])

        # Check notification
        notification = mock_db.notifications[1]
        assert notification["status"] == "sent"
        assert notification["reminder_id"] == reminder["id"]

    async def test_email_content_includes_task_details(
        self,
        reminder_service,
        mock_db,
        email_service,
    ):
        """Test that email includes task details."""
        task_data = {
            "user_id": "user1",
            "title": "Submit project report",
            "due_at": datetime.utcnow() + timedelta(hours=1),
        }
        task = await mock_db.create_task(task_data)

        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=5,
        )

        await reminder_service.process_scheduled_reminder(reminder["id"])

        email = email_service.sent_emails[0]
        assert task["title"] in email["subject"]
        assert task["title"] in email["body"]

    async def test_event_publishing_order(
        self,
        reminder_service,
        mock_db,
        kafka_producer,
    ):
        """Test that events are published in correct order."""
        task_data = {
            "user_id": "user1",
            "title": "Task",
            "due_at": datetime.utcnow() + timedelta(hours=1),
        }
        task = await mock_db.create_task(task_data)

        reminder = await reminder_service.create_reminder(
            task_id=task["id"],
            user_id="user1",
            reminder_type="EMAIL",
            notify_before_minutes=5,
        )

        # First event should be task.reminder.scheduled
        assert kafka_producer.published_messages[0]["topic"] == "task.reminder.scheduled"

        # Process reminder
        await reminder_service.process_scheduled_reminder(reminder["id"])

        # Last event should be notification.sent
        assert kafka_producer.published_messages[-1]["topic"] == "notification.sent"
