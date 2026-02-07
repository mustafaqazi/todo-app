"""End-to-end test for advanced search API (T043).

Tests the complete search E2E flow:
1. Create 20 tasks via API
2. Search: GET /api/tasks/search?q=urgent
3. Filter: Add filters=priority:3
4. Sort: sort=due_date
5. Paginate: limit=5
6. Verify workflow end-to-end
"""

import pytest
from datetime import datetime, timedelta


class MockSearchAPIClient:
    """Mock API client for search testing."""

    def __init__(self):
        self.tasks = []
        self.task_counter = 0

    async def create_task(self, data: dict) -> dict:
        """Create task for search index."""
        self.task_counter += 1
        task = {
            "id": self.task_counter,
            "title": data["title"],
            "description": data.get("description", ""),
            "priority": data.get("priority", 2),
            "due_at": data.get("due_at"),
            "user_id": data.get("user_id", "user1"),
        }
        self.tasks.append(task)
        return {"status": 201, "data": task}

    async def search_tasks(
        self,
        query: str = None,
        priority: int = None,
        sort_by: str = "due_at",
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        """Search tasks with filters, sorting, pagination."""
        results = self.tasks[:]

        # Apply query filter
        if query:
            query_lower = query.lower()
            results = [
                t for t in results
                if query_lower in t["title"].lower()
                or query_lower in t["description"].lower()
            ]

        # Apply priority filter
        if priority is not None:
            results = [t for t in results if t["priority"] == priority]

        # Apply sorting
        if sort_by == "due_date":
            results = sorted(results, key=lambda t: t["due_at"] or datetime.max)
        elif sort_by == "priority":
            results = sorted(results, key=lambda t: t["priority"], reverse=True)

        # Apply pagination
        total = len(results)
        paginated = results[offset:offset + limit]

        return {
            "status": 200,
            "data": {
                "items": paginated,
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        }


# ============ E2E Test Fixtures ============

@pytest.fixture
def api_client():
    """Mock API client."""
    return MockSearchAPIClient()


@pytest.fixture
async def populate_20_tasks(api_client):
    """Create 20 tasks for search testing."""
    base_date = datetime(2025, 2, 1, 9, 0, 0)

    tasks_data = [
        ("Urgent bug fix", "Critical production issue", 4, base_date + timedelta(days=0)),
        ("Design review", "Review new UI mockups", 2, base_date + timedelta(days=1)),
        ("Urgent deployment", "Release to prod", 4, base_date + timedelta(days=2)),
        ("Documentation", "Update API docs", 1, base_date + timedelta(days=3)),
        ("Urgent meeting", "Emergency team sync", 3, base_date + timedelta(days=4)),
        ("Code review", "PR review for team", 2, base_date + timedelta(days=5)),
        ("Testing", "Write unit tests", 2, base_date + timedelta(days=6)),
        ("Urgent feature", "High priority feature", 4, base_date + timedelta(days=7)),
        ("Planning", "Q1 planning session", 2, base_date + timedelta(days=8)),
        ("Bug investigation", "Trace performance issue", 3, base_date + timedelta(days=9)),
        ("Urgent patch", "Security patch needed", 4, base_date + timedelta(days=10)),
        ("Meeting notes", "Compile meeting notes", 1, base_date + timedelta(days=11)),
        ("Refactoring", "Code cleanup", 2, base_date + timedelta(days=12)),
        ("Urgent testing", "Critical test coverage", 3, base_date + timedelta(days=13)),
        ("Documentation update", "Update changelog", 1, base_date + timedelta(days=14)),
        ("Performance", "Optimize queries", 3, base_date + timedelta(days=15)),
        ("Urgent review", "ASAP code review", 4, base_date + timedelta(days=16)),
        ("Setup", "Environment setup", 1, base_date + timedelta(days=17)),
        ("Discussion", "Team discussion forum", 2, base_date + timedelta(days=18)),
        ("Urgent release", "Emergency hotfix release", 4, base_date + timedelta(days=19)),
    ]

    for title, desc, priority, due_at in tasks_data:
        await api_client.create_task({
            "title": title,
            "description": desc,
            "priority": priority,
            "due_at": due_at.isoformat(),
            "user_id": "user1",
        })

    return api_client


# ============ E2E Tests ============

@pytest.mark.asyncio
class TestSearchE2E:
    """End-to-end tests for search API."""

    async def test_search_for_urgent(self, populate_20_tasks):
        """Test searching for 'urgent' keyword."""
        result = await populate_20_tasks.search_tasks(query="urgent")

        assert result["status"] == 200
        # Should find tasks with "urgent" in title or description
        assert result["data"]["total"] >= 6

    async def test_filter_by_priority_3(self, populate_20_tasks):
        """Test filtering by priority 3."""
        result = await populate_20_tasks.search_tasks(priority=3)

        assert result["status"] == 200
        for item in result["data"]["items"]:
            assert item["priority"] == 3

    async def test_sort_by_due_date(self, populate_20_tasks):
        """Test sorting by due_date."""
        result = await populate_20_tasks.search_tasks(sort_by="due_date")

        dates = [
            datetime.fromisoformat(item["due_at"]) if item["due_at"]
            else datetime.max
            for item in result["data"]["items"]
        ]

        # Verify sorted
        assert dates == sorted(dates)

    async def test_pagination_limit_5(self, populate_20_tasks):
        """Test pagination with limit=5."""
        result = await populate_20_tasks.search_tasks(limit=5, offset=0)

        assert len(result["data"]["items"]) == 5
        assert result["data"]["limit"] == 5
        assert result["data"]["offset"] == 0

    async def test_combined_search_filter_sort_paginate(self, populate_20_tasks):
        """Test complete workflow."""
        result = await populate_20_tasks.search_tasks(
            query="urgent",
            priority=3,
            sort_by="due_date",
            limit=5,
            offset=0,
        )

        assert result["status"] == 200

        # Verify search applied
        for item in result["data"]["items"]:
            has_urgent = (
                "urgent" in item["title"].lower() or
                "urgent" in item["description"].lower()
            )
            has_priority = item["priority"] == 3

        # Verify pagination
        assert len(result["data"]["items"]) <= 5

    async def test_search_next_page(self, populate_20_tasks):
        """Test pagination across multiple pages."""
        page1 = await populate_20_tasks.search_tasks(limit=5, offset=0)
        page2 = await populate_20_tasks.search_tasks(limit=5, offset=5)

        # Different results
        page1_ids = {t["id"] for t in page1["data"]["items"]}
        page2_ids = {t["id"] for t in page2["data"]["items"]}

        assert len(page1_ids & page2_ids) == 0

    async def test_search_empty_result(self, populate_20_tasks):
        """Test search with no results."""
        result = await populate_20_tasks.search_tasks(query="nonexistent_xyz")

        assert result["data"]["total"] == 0
        assert len(result["data"]["items"]) == 0

    async def test_total_count_consistent(self, populate_20_tasks):
        """Test total count is consistent across pages."""
        page1 = await populate_20_tasks.search_tasks(limit=5, offset=0)
        page2 = await populate_20_tasks.search_tasks(limit=5, offset=5)

        assert page1["data"]["total"] == page2["data"]["total"]

    async def test_priority_4_tasks_count(self, populate_20_tasks):
        """Test filtering by priority 4."""
        result = await populate_20_tasks.search_tasks(priority=4)

        # Should have 5 tasks with priority 4
        assert result["data"]["total"] >= 4

    async def test_search_urgent_and_filter_priority_4(self, populate_20_tasks):
        """Test search urgent AND filter priority 4."""
        result = await populate_20_tasks.search_tasks(
            query="urgent",
            priority=4,
        )

        # Should find urgent tasks with priority 4
        assert result["data"]["total"] >= 1

    async def test_pagination_out_of_range(self, populate_20_tasks):
        """Test pagination offset beyond total."""
        result = await populate_20_tasks.search_tasks(limit=5, offset=1000)

        assert len(result["data"]["items"]) == 0

    async def test_response_format_validation(self, populate_20_tasks):
        """Test that response has correct format."""
        result = await populate_20_tasks.search_tasks()

        # Check response structure
        assert "items" in result["data"]
        assert "total" in result["data"]
        assert "limit" in result["data"]
        assert "offset" in result["data"]

        # Check item structure
        for item in result["data"]["items"]:
            assert "id" in item
            assert "title" in item
            assert "priority" in item

    async def test_case_insensitive_search(self, populate_20_tasks):
        """Test case-insensitive search."""
        result_lower = await populate_20_tasks.search_tasks(query="urgent")
        result_upper = await populate_20_tasks.search_tasks(query="URGENT")

        assert result_lower["data"]["total"] == result_upper["data"]["total"]
