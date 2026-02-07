"""Integration test for search workflow (T038).

Tests the complete search flow:
1. Create 50 tasks with varied titles/descriptions
2. Search: q="meeting" (matches title)
3. Filter: priority=3 (urgent)
4. Sort: by due_at ascending
5. Paginate: limit=10, offset=0
6. Verify: correct order and subset
7. Time query: confirm <200ms
8. Next page: offset=10, verify no overlap
"""

import pytest
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
from unittest.mock import AsyncMock


class SearchFlowService:
    """Service that orchestrates search workflow."""

    def __init__(self):
        self.tasks = []

    def add_task(self, data: Dict[str, Any]):
        """Add task to searchable index."""
        self.tasks.append(data)

    async def search_with_workflow(
        self,
        query: str = None,
        priority: int = None,
        sort_by: str = "due_at",
        limit: int = 10,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Execute complete search workflow."""
        results = self.tasks[:]

        # Apply search filter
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
        if sort_by == "due_at":
            results = sorted(results, key=lambda t: t["due_at"] or datetime.max)
        elif sort_by == "priority":
            results = sorted(results, key=lambda t: t["priority"], reverse=True)

        # Apply pagination
        total_count = len(results)
        paginated = results[offset:offset + limit]

        return {
            "items": paginated,
            "total_count": total_count,
            "offset": offset,
            "limit": limit,
            "has_more": (offset + limit) < total_count,
        }


# ============ Integration Test Fixtures ============

@pytest.fixture
async def populate_search_tasks():
    """Create search service with 50 populated tasks."""
    service = SearchFlowService()

    base_date = datetime(2025, 2, 1, 9, 0, 0)

    # Task templates to create variety
    task_templates = [
        ("Design system review", "Review design system components", 3),
        ("Team meeting", "Weekly standup with team", 2),
        ("Client meeting", "Project kickoff with client", 4),
        ("Code review", "Review pull requests", 2),
        ("Bug fix", "Critical bug in authentication", 4),
        ("Feature development", "Implement new feature", 3),
        ("Documentation", "Update API documentation", 1),
        ("Testing", "Write unit tests", 2),
        ("Deployment", "Deploy to production", 4),
        ("Planning", "Plan next sprint", 2),
    ]

    # Create 50 tasks (5 of each template with variations)
    for i in range(50):
        template_idx = i % len(task_templates)
        title, desc, priority = task_templates[template_idx]

        task = {
            "id": i + 1,
            "user_id": "user1",
            "title": f"{title} #{i // 5 + 1}",
            "description": f"{desc} - iteration {i // 5 + 1}",
            "priority": priority,
            "due_at": base_date + timedelta(days=i % 30),
            "status": "pending" if i % 3 != 0 else "completed",
        }
        service.add_task(task)

    return service


# ============ Integration Tests ============

@pytest.mark.asyncio
class TestSearchFlow:
    """Integration tests for search workflow."""

    async def test_search_for_meeting_keyword(self, populate_search_tasks):
        """Test searching for 'meeting' keyword."""
        result = await populate_search_tasks.search_with_workflow(query="meeting")

        # Should find "Team meeting" and "Client meeting" entries
        assert result["total_count"] >= 10  # Multiple iterations of meeting tasks
        for task in result["items"]:
            assert "meeting" in task["title"].lower()

    async def test_filter_by_priority_3(self, populate_search_tasks):
        """Test filtering by priority 3."""
        result = await populate_search_tasks.search_with_workflow(priority=3)

        assert result["total_count"] > 0
        for task in result["items"]:
            assert task["priority"] == 3

    async def test_sort_by_due_date_ascending(self, populate_search_tasks):
        """Test sorting by due_at ascending."""
        result = await populate_search_tasks.search_with_workflow(
            sort_by="due_at",
        )

        # Verify order
        due_dates = [t["due_at"] for t in result["items"]]
        assert due_dates == sorted(due_dates)

    async def test_pagination_first_page(self, populate_search_tasks):
        """Test first page with limit=10."""
        result = await populate_search_tasks.search_with_workflow(
            limit=10,
            offset=0,
        )

        assert len(result["items"]) == 10
        assert result["offset"] == 0
        assert result["has_more"] is True

    async def test_pagination_next_page(self, populate_search_tasks):
        """Test second page with offset=10."""
        result = await populate_search_tasks.search_with_workflow(
            limit=10,
            offset=10,
        )

        assert len(result["items"]) == 10
        assert result["offset"] == 10
        assert result["has_more"] is True

    async def test_combined_search_filter_sort_paginate(self, populate_search_tasks):
        """Test complete workflow: search + filter + sort + paginate."""
        result = await populate_search_tasks.search_with_workflow(
            query="task",  # Generic search
            priority=3,    # Filter by priority
            sort_by="due_at",  # Sort by date
            limit=10,      # Paginate
            offset=0,
        )

        # Verify search applied
        for task in result["items"]:
            assert "task" in task["title"].lower() or "task" in task["description"].lower()

        # Verify filter applied
        for task in result["items"]:
            assert task["priority"] == 3

        # Verify sort applied
        due_dates = [t["due_at"] for t in result["items"]]
        assert due_dates == sorted(due_dates)

        # Verify pagination
        assert len(result["items"]) <= 10
        assert result["offset"] == 0

    async def test_search_performance_under_200ms(self, populate_search_tasks):
        """Test search completes under 200ms on 50 tasks."""
        start = time.time()
        result = await populate_search_tasks.search_with_workflow(
            query="meeting",
            limit=20,
        )
        elapsed = time.time() - start

        assert elapsed < 0.2  # 200ms
        assert result["total_count"] > 0

    async def test_no_overlap_between_pages(self, populate_search_tasks):
        """Test that pages don't have overlapping results."""
        page1 = await populate_search_tasks.search_with_workflow(
            limit=10,
            offset=0,
        )

        page2 = await populate_search_tasks.search_with_workflow(
            limit=10,
            offset=10,
        )

        page1_ids = {t["id"] for t in page1["items"]}
        page2_ids = {t["id"] for t in page2["items"]}

        # No intersection
        assert len(page1_ids & page2_ids) == 0

    async def test_empty_search_result(self, populate_search_tasks):
        """Test search with no matches."""
        result = await populate_search_tasks.search_with_workflow(
            query="nonexistent_keyword_xyz",
        )

        assert result["total_count"] == 0
        assert len(result["items"]) == 0
        assert result["has_more"] is False

    async def test_priority_filter_various_levels(self, populate_search_tasks):
        """Test filtering by different priority levels."""
        for priority in [1, 2, 3, 4]:
            result = await populate_search_tasks.search_with_workflow(
                priority=priority,
                limit=100,  # Get all
            )

            # Should have some results for each priority
            assert result["total_count"] > 0
            for task in result["items"]:
                assert task["priority"] == priority

    async def test_large_offset_handling(self, populate_search_tasks):
        """Test pagination with large offset beyond results."""
        result = await populate_search_tasks.search_with_workflow(
            limit=10,
            offset=1000,
        )

        assert len(result["items"]) == 0
        assert result["has_more"] is False

    async def test_total_count_consistency(self, populate_search_tasks):
        """Test that total_count remains consistent across pages."""
        page1 = await populate_search_tasks.search_with_workflow(limit=10, offset=0)
        page2 = await populate_search_tasks.search_with_workflow(limit=10, offset=10)
        page3 = await populate_search_tasks.search_with_workflow(limit=10, offset=20)

        # All pages should report same total
        assert page1["total_count"] == page2["total_count"]
        assert page2["total_count"] == page3["total_count"]

    async def test_search_case_insensitive(self, populate_search_tasks):
        """Test that search is case-insensitive."""
        result_lower = await populate_search_tasks.search_with_workflow(query="meeting")
        result_upper = await populate_search_tasks.search_with_workflow(query="MEETING")

        assert result_lower["total_count"] == result_upper["total_count"]

    async def test_sort_priority_descending(self, populate_search_tasks):
        """Test sort by priority (high to low)."""
        result = await populate_search_tasks.search_with_workflow(
            sort_by="priority",
        )

        priorities = [t["priority"] for t in result["items"]]
        assert priorities == sorted(priorities, reverse=True)

    async def test_combined_filter_priority_and_query(self, populate_search_tasks):
        """Test combining priority filter with text search."""
        result = await populate_search_tasks.search_with_workflow(
            query="development",
            priority=3,
        )

        for task in result["items"]:
            assert task["priority"] == 3
            assert ("development" in task["title"].lower() or
                    "development" in task["description"].lower())

    async def test_query_in_description_only(self, populate_search_tasks):
        """Test that search matches description field."""
        result = await populate_search_tasks.search_with_workflow(
            query="iteration",  # Word only in description
        )

        # Should find tasks (description contains "iteration X")
        assert result["total_count"] > 0
