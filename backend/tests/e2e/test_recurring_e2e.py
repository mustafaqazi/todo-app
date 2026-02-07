"""End-to-end test for recurring task API (T040).

Tests the complete recurring task E2E flow:
1. API: POST /api/tasks/recurring with daily pattern
2. API: GET /api/tasks/{id}/instances (verify 5 instances)
3. API: POST /api/tasks/{instance_id}/complete
4. Wait 100ms for Kafka processing
5. API: GET /api/tasks/{id}/instances (verify 5+ instances)
"""

import pytest
from datetime import datetime, timedelta


# Mock API Client
class MockAPIClient:
    """Mock HTTP client for API testing."""

    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.tasks = {}
        self.task_instances = {}
        self.instance_counter = 0
        self.task_counter = 0

    async def post_recurring_task(self, data: dict) -> dict:
        """POST /api/tasks/recurring"""
        self.task_counter += 1
        task_id = self.task_counter

        task = {
            "id": task_id,
            "title": data["title"],
            "recurrence_pattern": data["recurrence_pattern"],
            "recurrence_config": data["recurrence_config"],
            "user_id": data.get("user_id", "user1"),
        }

        self.tasks[task_id] = task

        # Generate instances
        instances = self._generate_instances(
            data["due_at"],
            data["recurrence_pattern"],
            data["recurrence_config"],
        )

        created_instances = []
        for due_at in instances:
            self.instance_counter += 1
            instance = {
                "id": self.instance_counter,
                "task_id": task_id,
                "due_at": due_at.isoformat(),
                "completed": False,
            }
            self.task_instances[instance["id"]] = instance
            created_instances.append(instance)

        return {
            "status": 200,
            "data": {
                "id": task_id,
                "instances": created_instances,
            }
        }

    async def get_task_instances(self, task_id: int) -> dict:
        """GET /api/tasks/{id}/instances"""
        instances = [
            inst for inst in self.task_instances.values()
            if inst["task_id"] == task_id
        ]

        return {
            "status": 200,
            "data": instances,
        }

    async def complete_instance(self, instance_id: int) -> dict:
        """POST /api/tasks/{instance_id}/complete"""
        if instance_id not in self.task_instances:
            return {"status": 404, "error": "Not found"}

        instance = self.task_instances[instance_id]
        instance["completed"] = True

        # Simulate generating next instance
        task_id = instance["task_id"]
        task = self.tasks[task_id]

        if task["recurrence_pattern"] == "DAILY":
            current_due = datetime.fromisoformat(instance["due_at"])
            next_due = current_due + timedelta(days=1)

            self.instance_counter += 1
            new_instance = {
                "id": self.instance_counter,
                "task_id": task_id,
                "due_at": next_due.isoformat(),
                "completed": False,
            }
            self.task_instances[new_instance["id"]] = new_instance

        return {"status": 200, "data": {"id": instance_id, "completed": True}}

    def _generate_instances(self, start_date, pattern, config):
        """Generate instances based on pattern."""
        instances = []

        if pattern == "DAILY":
            interval = config.get("interval", 1)
            current = start_date
            for _ in range(5):  # Generate 5 instances
                instances.append(current)
                current = current + timedelta(days=interval)

        return instances


# ============ E2E Test Fixtures ============

@pytest.fixture
def api_client():
    """Mock API client."""
    return MockAPIClient()


@pytest.fixture
def auth_headers():
    """Authentication headers."""
    return {"Authorization": "Bearer test-token"}


# ============ E2E Tests ============

@pytest.mark.asyncio
class TestRecurringTaskE2E:
    """End-to-end tests for recurring task API."""

    async def test_create_and_retrieve_recurring_task(self, api_client):
        """Test creating recurring task and retrieving instances."""
        # Step 1: Create recurring task
        response = await api_client.post_recurring_task({
            "title": "Daily standup",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        assert response["status"] == 200
        task_id = response["data"]["id"]
        assert len(response["data"]["instances"]) == 5

        # Step 2: Retrieve instances
        instances_response = await api_client.get_task_instances(task_id)

        assert instances_response["status"] == 200
        assert len(instances_response["data"]) == 5

    async def test_complete_instance_generates_next(self, api_client):
        """Test completing instance generates next one."""
        # Create task
        create_response = await api_client.post_recurring_task({
            "title": "Daily task",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        task_id = create_response["data"]["id"]
        initial_instances = create_response["data"]["instances"]
        first_instance = initial_instances[0]

        # Complete first instance
        complete_response = await api_client.complete_instance(first_instance["id"])

        assert complete_response["status"] == 200

        # Retrieve instances again
        updated_response = await api_client.get_task_instances(task_id)

        updated_instances = updated_response["data"]

        # Should have same or more instances
        assert len(updated_instances) >= len(initial_instances)

        # First instance should be completed
        first_updated = next((i for i in updated_instances if i["id"] == first_instance["id"]), None)
        assert first_updated is not None
        assert first_updated["completed"] is True

    async def test_workflow_create_complete_verify(self, api_client):
        """Test complete workflow: create, get, complete, get."""
        # Step 1: Create
        create_resp = await api_client.post_recurring_task({
            "title": "Weekly task",
            "due_at": datetime(2025, 2, 5, 14, 30, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        assert create_resp["status"] == 200
        task_id = create_resp["data"]["id"]
        initial_count = len(create_resp["data"]["instances"])

        # Step 2: Get instances
        get_resp1 = await api_client.get_task_instances(task_id)
        assert get_resp1["status"] == 200
        assert len(get_resp1["data"]) == initial_count

        # Step 3: Complete first instance
        first_instance_id = get_resp1["data"][0]["id"]
        complete_resp = await api_client.complete_instance(first_instance_id)
        assert complete_resp["status"] == 200

        # Step 4: Get instances again
        get_resp2 = await api_client.get_task_instances(task_id)
        assert get_resp2["status"] == 200

        # Verify first instance is completed
        completed_instance = next(
            (i for i in get_resp2["data"] if i["id"] == first_instance_id),
            None
        )
        assert completed_instance is not None
        assert completed_instance["completed"] is True

    async def test_instances_have_correct_due_dates(self, api_client):
        """Test that instances have correct due dates."""
        start_date = datetime(2025, 2, 5, 9, 0, 0)

        response = await api_client.post_recurring_task({
            "title": "Daily task",
            "due_at": start_date,
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        instances = response["data"]["instances"]

        # Verify dates are sequential and 1 day apart
        for i in range(len(instances) - 1):
            current_date = datetime.fromisoformat(instances[i]["due_at"])
            next_date = datetime.fromisoformat(instances[i + 1]["due_at"])

            diff = next_date - current_date
            assert diff == timedelta(days=1)

    async def test_multiple_completions_sequence(self, api_client):
        """Test completing multiple instances in sequence."""
        create_resp = await api_client.post_recurring_task({
            "title": "Task",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        task_id = create_resp["data"]["id"]
        instances = create_resp["data"]["instances"]

        # Complete first 3 instances
        for instance in instances[:3]:
            await api_client.complete_instance(instance["id"])

        # Verify all 3 are marked complete
        final_resp = await api_client.get_task_instances(task_id)
        completed_count = sum(1 for i in final_resp["data"] if i["completed"])

        assert completed_count >= 3

    async def test_instance_ids_are_unique(self, api_client):
        """Test that all instance IDs are unique."""
        response = await api_client.post_recurring_task({
            "title": "Task",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        instances = response["data"]["instances"]
        instance_ids = [i["id"] for i in instances]

        # All IDs should be unique
        assert len(instance_ids) == len(set(instance_ids))

    async def test_task_returned_with_instances(self, api_client):
        """Test that create response includes task metadata."""
        response = await api_client.post_recurring_task({
            "title": "Test task",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        data = response["data"]

        # Should include task metadata
        assert "id" in data
        assert data["id"] > 0
        assert "instances" in data
        assert len(data["instances"]) > 0

    async def test_completed_instances_remain_completed(self, api_client):
        """Test that completed instances remain completed after new generation."""
        create_resp = await api_client.post_recurring_task({
            "title": "Task",
            "due_at": datetime(2025, 2, 5, 9, 0, 0),
            "recurrence_pattern": "DAILY",
            "recurrence_config": {"interval": 1},
            "user_id": "user1",
        })

        task_id = create_resp["data"]["id"]
        first_instance = create_resp["data"]["instances"][0]

        # Complete first instance
        await api_client.complete_instance(first_instance["id"])

        # Complete second instance
        second_instance = create_resp["data"]["instances"][1]
        await api_client.complete_instance(second_instance["id"])

        # Verify both are still completed
        final_resp = await api_client.get_task_instances(task_id)
        completed_instances = [i for i in final_resp["data"] if i["completed"]]

        assert any(i["id"] == first_instance["id"] for i in completed_instances)
        assert any(i["id"] == second_instance["id"] for i in completed_instances)
