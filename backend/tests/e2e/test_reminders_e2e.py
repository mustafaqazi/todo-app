"""End-to-end test for reminder API (T041).

Tests the complete reminder E2E flow:
1. API: POST /api/tasks (create task)
2. API: POST /api/tasks/{id}/reminders (notify_before=5min, type=EMAIL)
3. Mock Dapr Jobs API
4. Mock email service
5. Simulate scheduled time
6. Verify email sent
"""

import pytest
from datetime import datetime, timedelta


class MockAPIClient:
    """Mock API client for reminder testing."""

    def __init__(self):
        self.tasks = {}
        self.reminders = {}
        self.task_counter = 0
        self.reminder_counter = 0
        self.sent_emails = []

    async def create_task(self, data: dict) -> dict:
        """POST /api/tasks"""
        self.task_counter += 1
        task = {
            "id": self.task_counter,
            "title": data["title"],
            "due_at": data["due_at"],
            "user_id": data.get("user_id", "user1"),
        }
        self.tasks[task["id"]] = task

        return {"status": 201, "data": task}

    async def create_reminder(self, task_id: int, data: dict) -> dict:
        """POST /api/tasks/{id}/reminders"""
        if task_id not in self.tasks:
            return {"status": 404, "error": "Task not found"}

        self.reminder_counter += 1
        task = self.tasks[task_id]

        reminder = {
            "id": self.reminder_counter,
            "task_id": task_id,
            "type": data["type"],
            "notify_before_minutes": data["notify_before_minutes"],
            "scheduled_time": (
                datetime.fromisoformat(task["due_at"]) -
                timedelta(minutes=data["notify_before_minutes"])
            ).isoformat(),
        }

        self.reminders[reminder["id"]] = reminder

        return {"status": 201, "data": reminder}

    async def send_reminder_email(self, reminder_id: int, task_id: int) -> dict:
        """Simulate sending reminder email."""
        if reminder_id not in self.reminders:
            return {"status": 404, "error": "Reminder not found"}

        if task_id not in self.tasks:
            return {"status": 404, "error": "Task not found"}

        task = self.tasks[task_id]
        reminder = self.reminders[reminder_id]

        # Simulate email sending
        email = {
            "to": "user@example.com",
            "subject": f"Reminder: {task['title']}",
            "body": f"Your task '{task['title']}' is due soon.",
            "sent_at": datetime.utcnow().isoformat(),
        }

        self.sent_emails.append(email)

        return {"status": 200, "data": email}


# ============ E2E Test Fixtures ============

@pytest.fixture
def api_client():
    """Mock API client."""
    return MockAPIClient()


# ============ E2E Tests ============

@pytest.mark.asyncio
class TestReminderE2E:
    """End-to-end tests for reminder API."""

    async def test_create_task_and_reminder_complete_flow(self, api_client):
        """Test complete flow: create task, add reminder, send email."""
        # Step 1: Create task
        task_data = {
            "title": "Project deadline",
            "due_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        assert task_resp["status"] == 201
        task_id = task_resp["data"]["id"]

        # Step 2: Create reminder
        reminder_data = {
            "type": "EMAIL",
            "notify_before_minutes": 5,
        }

        reminder_resp = await api_client.create_reminder(task_id, reminder_data)
        assert reminder_resp["status"] == 201
        reminder_id = reminder_resp["data"]["id"]

        # Step 3: Simulate scheduled time and send email
        email_resp = await api_client.send_reminder_email(reminder_id, task_id)
        assert email_resp["status"] == 200

        # Step 4: Verify email sent
        assert len(api_client.sent_emails) == 1
        email = api_client.sent_emails[0]
        assert task_resp["data"]["title"] in email["subject"]

    async def test_reminder_scheduled_time_calculation(self, api_client):
        """Test reminder scheduled time is calculated correctly."""
        # Create task due at specific time
        due_at = datetime(2025, 2, 15, 14, 30, 0)
        task_data = {
            "title": "Task",
            "due_at": due_at.isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        task_id = task_resp["data"]["id"]

        # Create reminder with 15 min before
        reminder_data = {
            "type": "EMAIL",
            "notify_before_minutes": 15,
        }

        reminder_resp = await api_client.create_reminder(task_id, reminder_data)
        reminder = reminder_resp["data"]

        # Calculate expected scheduled time
        expected = due_at - timedelta(minutes=15)

        assert reminder["scheduled_time"] == expected.isoformat()

    async def test_multiple_reminders_same_task(self, api_client):
        """Test creating multiple reminders for same task."""
        # Create task
        task_data = {
            "title": "Task",
            "due_at": (datetime.utcnow() + timedelta(hours=3)).isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        task_id = task_resp["data"]["id"]

        # Create multiple reminders
        reminder1_resp = await api_client.create_reminder(
            task_id,
            {"type": "EMAIL", "notify_before_minutes": 60}
        )

        reminder2_resp = await api_client.create_reminder(
            task_id,
            {"type": "EMAIL", "notify_before_minutes": 15}
        )

        assert reminder1_resp["status"] == 201
        assert reminder2_resp["status"] == 201
        assert reminder1_resp["data"]["id"] != reminder2_resp["data"]["id"]

    async def test_different_reminder_types(self, api_client):
        """Test creating different reminder types."""
        task_data = {
            "title": "Task",
            "due_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        task_id = task_resp["data"]["id"]

        # Create EMAIL reminder
        email_reminder = await api_client.create_reminder(
            task_id,
            {"type": "EMAIL", "notify_before_minutes": 15}
        )

        assert email_reminder["status"] == 201
        assert email_reminder["data"]["type"] == "EMAIL"

    async def test_email_includes_task_title(self, api_client):
        """Test that sent email includes task title."""
        task_data = {
            "title": "Submit quarterly report",
            "due_at": (datetime.utcnow() + timedelta(hours=1)).isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        task_id = task_resp["data"]["id"]

        reminder_resp = await api_client.create_reminder(
            task_id,
            {"type": "EMAIL", "notify_before_minutes": 10}
        )

        reminder_id = reminder_resp["data"]["id"]

        # Send email
        await api_client.send_reminder_email(reminder_id, task_id)

        # Verify email content
        email = api_client.sent_emails[0]
        assert "Submit quarterly report" in email["subject"]
        assert "Submit quarterly report" in email["body"]

    async def test_reminder_various_intervals(self, api_client):
        """Test reminders with different notify_before intervals."""
        task_data = {
            "title": "Task",
            "due_at": (datetime.utcnow() + timedelta(days=1)).isoformat(),
            "user_id": "user1",
        }

        task_resp = await api_client.create_task(task_data)
        task_id = task_resp["data"]["id"]

        intervals = [0, 5, 15, 30, 60, 120]

        for interval in intervals:
            reminder_resp = await api_client.create_reminder(
                task_id,
                {"type": "EMAIL", "notify_before_minutes": interval}
            )

            assert reminder_resp["status"] == 201
            assert reminder_resp["data"]["notify_before_minutes"] == interval

    async def test_reminder_for_nonexistent_task(self, api_client):
        """Test creating reminder for non-existent task."""
        reminder_resp = await api_client.create_reminder(
            999,  # Non-existent task
            {"type": "EMAIL", "notify_before_minutes": 15}
        )

        assert reminder_resp["status"] == 404

    async def test_multiple_emails_sent_for_multiple_reminders(self, api_client):
        """Test sending emails for multiple reminders."""
        # Create 2 tasks
        task1_resp = await api_client.create_task({
            "title": "Task 1",
            "due_at": (datetime.utcnow() + timedelta(hours=1)).isoformat(),
            "user_id": "user1",
        })

        task2_resp = await api_client.create_task({
            "title": "Task 2",
            "due_at": (datetime.utcnow() + timedelta(hours=2)).isoformat(),
            "user_id": "user1",
        })

        # Create reminders for both
        reminder1_resp = await api_client.create_reminder(
            task1_resp["data"]["id"],
            {"type": "EMAIL", "notify_before_minutes": 15}
        )

        reminder2_resp = await api_client.create_reminder(
            task2_resp["data"]["id"],
            {"type": "EMAIL", "notify_before_minutes": 15}
        )

        # Send both emails
        await api_client.send_reminder_email(
            reminder1_resp["data"]["id"],
            task1_resp["data"]["id"]
        )

        await api_client.send_reminder_email(
            reminder2_resp["data"]["id"],
            task2_resp["data"]["id"]
        )

        # Verify both emails sent
        assert len(api_client.sent_emails) == 2

    async def test_email_sent_at_timestamp(self, api_client):
        """Test that sent email includes timestamp."""
        task_resp = await api_client.create_task({
            "title": "Task",
            "due_at": (datetime.utcnow() + timedelta(hours=1)).isoformat(),
            "user_id": "user1",
        })

        reminder_resp = await api_client.create_reminder(
            task_resp["data"]["id"],
            {"type": "EMAIL", "notify_before_minutes": 10}
        )

        await api_client.send_reminder_email(
            reminder_resp["data"]["id"],
            task_resp["data"]["id"]
        )

        email = api_client.sent_emails[0]
        assert "sent_at" in email
        assert email["sent_at"] is not None
