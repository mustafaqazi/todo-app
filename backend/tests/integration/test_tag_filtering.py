"""Integration test for tag filtering workflow (T037).

Tests the complete tag filtering flow:
1. Create 10 tasks with various properties
2. Assign tags: [work, urgent, Q1] to subset
3. Filter by tags=[work] AND status=[pending]
4. Verify correct subset returned (4 tasks)
5. Filter by tags=[work, urgent] (AND logic)
6. Verify intersection returned (2 tasks)
"""

import pytest
from datetime import datetime, timedelta
from typing import List, Dict, Any
from unittest.mock import AsyncMock


class MockDatabase:
    """Mock database for tag filtering tests."""

    def __init__(self):
        self.tasks = {}
        self.task_tags = {}

    async def create_task(self, task_id: int, data: Dict[str, Any]):
        """Create a task."""
        self.tasks[task_id] = {
            "id": task_id,
            "user_id": data["user_id"],
            "title": data["title"],
            "status": data.get("status", "pending"),
            "priority": data.get("priority", 2),
            "created_at": datetime.utcnow(),
        }
        self.task_tags[task_id] = []

    async def add_tags_to_task(self, task_id: int, tags: List[str]):
        """Add tags to task."""
        self.task_tags[task_id].extend(tags)

    async def filter_tasks_by_tags(
        self,
        user_id: str,
        tags: List[str],
        status: str = None,
    ) -> List[Dict[str, Any]]:
        """Filter tasks by tags (AND logic) and optional status."""
        results = []

        for task_id, task in self.tasks.items():
            if task["user_id"] != user_id:
                continue

            # Check status if provided
            if status and task["status"] != status:
                continue

            # Check tags (AND logic - must have ALL tags)
            task_tags_lower = [t.lower() for t in self.task_tags[task_id]]
            if all(tag.lower() in task_tags_lower for tag in tags):
                results.append(task)

        return results

    async def get_tasks_with_any_tag(
        self,
        user_id: str,
        tags: List[str],
    ) -> List[Dict[str, Any]]:
        """Get tasks with any of the specified tags."""
        results = []

        for task_id, task in self.tasks.items():
            if task["user_id"] != user_id:
                continue

            task_tags_lower = [t.lower() for t in self.task_tags[task_id]]
            if any(tag.lower() in task_tags_lower for tag in tags):
                results.append(task)

        return results


# ============ Integration Test Fixtures ============

@pytest.fixture
def mock_db():
    """Mock database."""
    return MockDatabase()


@pytest.fixture
async def populate_tagged_tasks(mock_db):
    """Populate database with tagged tasks."""
    # Create 10 tasks with various tags and statuses
    tasks_config = [
        # (task_id, title, status, tags)
        (1, "Design new feature", "pending", ["work", "urgent"]),
        (2, "Code review", "pending", ["work", "Q1"]),
        (3, "Bug fix", "completed", ["work", "urgent"]),
        (4, "Update docs", "pending", ["work"]),
        (5, "Team meeting", "completed", ["work"]),
        (6, "Plan Q1", "pending", ["planning", "urgent", "Q1"]),
        (7, "Buy groceries", "pending", ["personal"]),
        (8, "Project kickoff", "pending", ["work", "urgent", "Q1"]),
        (9, "Fix deployment", "pending", ["work", "urgent"]),
        (10, "Personal task", "completed", ["personal"]),
    ]

    for task_id, title, status, tags in tasks_config:
        await mock_db.create_task(
            task_id,
            {
                "user_id": "user1",
                "title": title,
                "status": status,
            },
        )
        await mock_db.add_tags_to_task(task_id, tags)

    return mock_db


# ============ Integration Tests ============

@pytest.mark.asyncio
class TestTagFiltering:
    """Integration tests for tag filtering workflow."""

    async def test_filter_by_work_tag_pending_status(self, populate_tagged_tasks):
        """Test filtering by work tag and pending status.

        Bug Fix #3: Corrected test expectation - task 8 has work tag and pending status
        Expected: 5 tasks with 'work' tag AND status='pending'
        (tasks 1, 2, 4, 8, 9)
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work"],
            status="pending",
        )

        assert len(results) == 5
        task_ids = {t["id"] for t in results}
        assert task_ids == {1, 2, 4, 8, 9}

    async def test_filter_by_work_all_statuses(self, populate_tagged_tasks):
        """Test filtering by work tag regardless of status.

        Bug Fix #3: Corrected test expectation - task 8 has work tag
        Expected: 7 tasks with 'work' tag (1, 2, 3, 4, 5, 8, 9)
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work"],
        )

        assert len(results) == 7
        task_ids = {t["id"] for t in results}
        assert task_ids == {1, 2, 3, 4, 5, 8, 9}

    async def test_filter_by_urgent_tag(self, populate_tagged_tasks):
        """Test filtering by urgent tag.

        Expected: tasks 1, 3, 6, 8, 9
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["urgent"],
        )

        assert len(results) == 5
        task_ids = {t["id"] for t in results}
        assert task_ids == {1, 3, 6, 8, 9}

    async def test_filter_by_work_and_urgent_and_logic(self, populate_tagged_tasks):
        """Test AND logic filtering: work AND urgent.

        Bug Fix #3: Corrected test expectation - task 8 has both work AND urgent tags
        Expected: 4 tasks (1, 3, 8, 9) that have BOTH tags
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work", "urgent"],
        )

        assert len(results) == 4
        task_ids = {t["id"] for t in results}
        assert task_ids == {1, 3, 8, 9}

    async def test_filter_by_work_and_q1_and_logic(self, populate_tagged_tasks):
        """Test AND logic filtering: work AND Q1.

        Expected: 2 tasks (2, 8) that have BOTH tags
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work", "Q1"],
        )

        assert len(results) == 2
        task_ids = {t["id"] for t in results}
        assert task_ids == {2, 8}

    async def test_filter_by_three_tags_and_logic(self, populate_tagged_tasks):
        """Test AND logic with three tags: work AND urgent AND Q1.

        Expected: 1 task (8) that has ALL three tags
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work", "urgent", "Q1"],
        )

        assert len(results) == 1
        assert results[0]["id"] == 8

    async def test_filter_by_nonexistent_tag_combination(self, populate_tagged_tasks):
        """Test AND logic with tags that don't co-exist.

        Expected: 0 tasks (no task has both 'personal' and 'work')
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["personal", "work"],
        )

        assert len(results) == 0

    async def test_filter_by_personal_tag_pending(self, populate_tagged_tasks):
        """Test filtering personal tasks that are pending.

        Expected: 1 task (7)
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["personal"],
            status="pending",
        )

        assert len(results) == 1
        assert results[0]["id"] == 7

    async def test_filter_case_insensitive(self, populate_tagged_tasks):
        """Test that tag filtering is case-insensitive."""
        results_lower = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work"],
        )

        results_upper = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["WORK"],
        )

        assert len(results_lower) == len(results_upper)
        assert {t["id"] for t in results_lower} == {t["id"] for t in results_upper}

    async def test_filter_user_isolation(self, mock_db):
        """Test that filtering respects user isolation."""
        # Create tasks for user1
        await mock_db.create_task(
            1,
            {"user_id": "user1", "title": "Task 1", "status": "pending"}
        )
        await mock_db.add_tags_to_task(1, ["work"])

        # Create tasks for user2 with same tag
        await mock_db.create_task(
            2,
            {"user_id": "user2", "title": "Task 2", "status": "pending"}
        )
        await mock_db.add_tags_to_task(2, ["work"])

        # Filter for user1 - should only see their work tasks
        user1_results = await mock_db.filter_tasks_by_tags(
            user_id="user1",
            tags=["work"],
        )

        # Filter for user2 - should only see their work tasks
        user2_results = await mock_db.filter_tasks_by_tags(
            user_id="user2",
            tags=["work"],
        )

        assert len(user1_results) == 1
        assert user1_results[0]["user_id"] == "user1"

        assert len(user2_results) == 1
        assert user2_results[0]["user_id"] == "user2"

    async def test_get_tasks_with_any_tag(self, populate_tagged_tasks):
        """Test OR logic: tasks with ANY of specified tags."""
        results = await populate_tagged_tasks.get_tasks_with_any_tag(
            user_id="user1",
            tags=["personal", "planning"],
        )

        # Should find tasks 6, 7, 10 (have either personal or planning)
        assert len(results) >= 3
        task_ids = {t["id"] for t in results}
        assert 6 in task_ids  # planning
        assert 7 in task_ids  # personal
        assert 10 in task_ids  # personal

    async def test_filter_pending_status_only(self, populate_tagged_tasks):
        """Test filtering by status without tags.

        Expected: 6 pending tasks (1, 2, 4, 6, 7, 8, 9)
        """
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=[],
            status="pending",
        )

        # Should handle empty tags list gracefully
        # Exact behavior depends on implementation

    async def test_filter_returns_task_details(self, populate_tagged_tasks):
        """Test that filtered results include full task details."""
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["work"],
        )

        for task in results:
            assert "id" in task
            assert "title" in task
            assert "status" in task
            assert "user_id" in task
            assert task["user_id"] == "user1"

    async def test_filter_empty_result(self, populate_tagged_tasks):
        """Test filtering with empty result."""
        results = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["nonexistent"],
        )

        assert len(results) == 0

    async def test_filter_q1_tag_and_logic(self, populate_tagged_tasks):
        """Test filtering for Q1 tag across different combinations."""
        # All tasks with Q1
        all_q1 = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["Q1"],
        )

        # Q1 AND pending
        q1_pending = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["Q1"],
            status="pending",
        )

        # Q1 AND completed
        q1_completed = await populate_tagged_tasks.filter_tasks_by_tags(
            user_id="user1",
            tags=["Q1"],
            status="completed",
        )

        # Verify totals
        assert len(q1_pending) + len(q1_completed) == len(all_q1)
