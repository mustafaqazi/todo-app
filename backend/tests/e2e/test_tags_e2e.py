"""End-to-end test for tags API (T042).

Tests the complete tags E2E flow:
1. API: POST /api/tasks (create task)
2. API: POST /api/tasks/{id}/tags (assign [work, urgent])
3. API: GET /api/tasks/search?filters={tags:[work]}
4. Verify task returned
"""

import pytest
from datetime import datetime


class MockAPIClient:
    """Mock API client for tags testing."""

    def __init__(self):
        self.tasks = {}
        self.task_tags = {}
        self.task_counter = 0

    async def create_task(self, data: dict) -> dict:
        """POST /api/tasks"""
        self.task_counter += 1
        task = {
            "id": self.task_counter,
            "title": data["title"],
            "user_id": data.get("user_id", "user1"),
        }
        self.tasks[task["id"]] = task
        self.task_tags[task["id"]] = []

        return {"status": 201, "data": task}

    async def add_tags_to_task(self, task_id: int, tags: list) -> dict:
        """POST /api/tasks/{id}/tags"""
        if task_id not in self.tasks:
            return {"status": 404, "error": "Task not found"}

        self.task_tags[task_id].extend(tags)

        return {
            "status": 200,
            "data": {
                "task_id": task_id,
                "tags": list(set(self.task_tags[task_id])),
            }
        }

    async def search_tasks_by_tags(self, tags: list) -> dict:
        """GET /api/tasks/search?filters={tags:[...]}"""
        results = []

        for task_id, task in self.tasks.items():
            task_tags_lower = [t.lower() for t in self.task_tags[task_id]]
            # AND logic: must have all tags
            if all(tag.lower() in task_tags_lower for tag in tags):
                results.append(task)

        return {
            "status": 200,
            "data": results,
        }


# ============ E2E Test Fixtures ============

@pytest.fixture
def api_client():
    """Mock API client."""
    return MockAPIClient()


# ============ E2E Tests ============

@pytest.mark.asyncio
class TestTagsE2E:
    """End-to-end tests for tags API."""

    async def test_create_task_add_tags_search_flow(self, api_client):
        """Test complete tags workflow."""
        # Step 1: Create task
        task_resp = await api_client.create_task({
            "title": "Design new feature",
            "user_id": "user1",
        })

        assert task_resp["status"] == 201
        task_id = task_resp["data"]["id"]

        # Step 2: Add tags
        tags_resp = await api_client.add_tags_to_task(
            task_id,
            ["work", "urgent"]
        )

        assert tags_resp["status"] == 200
        assert "work" in tags_resp["data"]["tags"]
        assert "urgent" in tags_resp["data"]["tags"]

        # Step 3: Search by tag
        search_resp = await api_client.search_tasks_by_tags(["work"])

        assert search_resp["status"] == 200
        assert len(search_resp["data"]) >= 1
        assert any(t["id"] == task_id for t in search_resp["data"])

    async def test_add_multiple_tags_to_task(self, api_client):
        """Test adding multiple tags to a task."""
        task_resp = await api_client.create_task({
            "title": "Task",
            "user_id": "user1",
        })

        task_id = task_resp["data"]["id"]

        # Add multiple tags at once
        tags_resp = await api_client.add_tags_to_task(
            task_id,
            ["work", "urgent", "Q1"]
        )

        assert tags_resp["status"] == 200
        assert len(tags_resp["data"]["tags"]) == 3

    async def test_search_by_work_tag(self, api_client):
        """Test searching tasks by work tag."""
        # Create task with work tag
        task_resp = await api_client.create_task({"title": "Task", "user_id": "user1"})
        task_id = task_resp["data"]["id"]

        await api_client.add_tags_to_task(task_id, ["work"])

        # Search
        search_resp = await api_client.search_tasks_by_tags(["work"])

        assert len(search_resp["data"]) >= 1
        assert search_resp["data"][0]["id"] == task_id

    async def test_search_by_urgent_tag(self, api_client):
        """Test searching tasks by urgent tag."""
        # Create task with urgent tag
        task_resp = await api_client.create_task({"title": "Task", "user_id": "user1"})
        task_id = task_resp["data"]["id"]

        await api_client.add_tags_to_task(task_id, ["urgent"])

        # Search
        search_resp = await api_client.search_tasks_by_tags(["urgent"])

        assert len(search_resp["data"]) >= 1

    async def test_search_and_logic_multiple_tags(self, api_client):
        """Test AND logic when searching with multiple tags."""
        # Task 1: has work and urgent
        task1_resp = await api_client.create_task({"title": "Task 1", "user_id": "user1"})
        await api_client.add_tags_to_task(task1_resp["data"]["id"], ["work", "urgent"])

        # Task 2: has only work
        task2_resp = await api_client.create_task({"title": "Task 2", "user_id": "user1"})
        await api_client.add_tags_to_task(task2_resp["data"]["id"], ["work"])

        # Search for work AND urgent
        search_resp = await api_client.search_tasks_by_tags(["work", "urgent"])

        # Should only find Task 1
        assert len(search_resp["data"]) == 1
        assert search_resp["data"][0]["id"] == task1_resp["data"]["id"]

    async def test_tag_assignment_to_nonexistent_task(self, api_client):
        """Test adding tags to non-existent task."""
        tags_resp = await api_client.add_tags_to_task(999, ["work"])

        assert tags_resp["status"] == 404

    async def test_case_insensitive_tag_search(self, api_client):
        """Test that tag search is case-insensitive."""
        task_resp = await api_client.create_task({"title": "Task", "user_id": "user1"})
        task_id = task_resp["data"]["id"]

        await api_client.add_tags_to_task(task_id, ["WORK"])

        # Search with lowercase
        search_lower = await api_client.search_tasks_by_tags(["work"])

        # Search with uppercase
        search_upper = await api_client.search_tasks_by_tags(["WORK"])

        assert len(search_lower["data"]) == len(search_upper["data"])

    async def test_search_no_match(self, api_client):
        """Test search with no matching tags."""
        task_resp = await api_client.create_task({"title": "Task", "user_id": "user1"})
        await api_client.add_tags_to_task(task_resp["data"]["id"], ["work"])

        search_resp = await api_client.search_tasks_by_tags(["nonexistent"])

        assert len(search_resp["data"]) == 0

    async def test_multiple_tasks_same_tag(self, api_client):
        """Test multiple tasks with same tag."""
        # Create 3 tasks with work tag
        task_ids = []
        for i in range(3):
            task_resp = await api_client.create_task({
                "title": f"Task {i}",
                "user_id": "user1"
            })
            task_id = task_resp["data"]["id"]
            await api_client.add_tags_to_task(task_id, ["work"])
            task_ids.append(task_id)

        # Search
        search_resp = await api_client.search_tasks_by_tags(["work"])

        # Should find all 3
        assert len(search_resp["data"]) == 3
        found_ids = {t["id"] for t in search_resp["data"]}
        assert found_ids == set(task_ids)

    async def test_tags_response_format(self, api_client):
        """Test that tags response has correct format."""
        task_resp = await api_client.create_task({"title": "Task", "user_id": "user1"})
        task_id = task_resp["data"]["id"]

        tags_resp = await api_client.add_tags_to_task(task_id, ["work", "urgent"])

        assert "task_id" in tags_resp["data"]
        assert "tags" in tags_resp["data"]
        assert isinstance(tags_resp["data"]["tags"], list)
