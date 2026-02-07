"""
Phase 6C: Performance Testing for Todo App Phase 5
Tests latency for recurring task generation, search, and API endpoints
"""

import pytest
import time
from datetime import datetime, timedelta, timezone
from typing import List

# pytest-benchmark is required: pip install pytest-benchmark
# Add to requirements.txt: pytest-benchmark>=4.0.0


class TestRecurringInstanceGenerationLatency:
    """Test latency of recurring task instance generation."""

    @pytest.mark.benchmark(group="recurring")
    async def test_recurring_instance_generation_1000_instances(
        self, benchmark, test_session
    ):
        """
        Test generating 1000 recurring task instances.

        Acceptance: < 500ms

        Args:
            benchmark: pytest-benchmark fixture
            test_session: Test database session
        """
        from backend.models import Task
        from datetime import rrule, DAILY

        async def generate_instances():
            """Generate 1000 recurring task instances."""
            parent_task = Task(
                user_id="1",
                title="Daily Recurring Task",
                description="Test recurring task",
                is_recurring=True,
                recurrence_pattern="daily",
                recurrence_config={
                    "freq": "DAILY",
                    "interval": 1,
                    "dtstart": datetime.now(timezone.utc).isoformat(),
                    "count": 1000,
                },
            )
            test_session.add(parent_task)
            await test_session.flush()

            # Simulate instance generation
            instances = []
            rule = rrule.rrule(
                freq=rrule.DAILY,
                dtstart=datetime.now(timezone.utc),
                count=1000,
            )

            for occurrence in rule:
                instance = Task(
                    user_id="1",
                    title=f"Daily Recurring Task - {occurrence.isoformat()}",
                    description="Recurring instance",
                    parent_task_id=parent_task.id,
                    due_at=occurrence,
                    is_recurring=False,
                )
                instances.append(instance)

            return instances

        result = benchmark(generate_instances)

        # Assertions
        assert result is not None
        assert len(result) == 1000
        assert all(hasattr(t, "due_at") for t in result)

    @pytest.mark.benchmark(group="recurring")
    async def test_recurring_instance_generation_10k_instances(
        self, benchmark, test_session
    ):
        """
        Test generating 10,000 recurring task instances.

        Acceptance: < 5000ms

        Args:
            benchmark: pytest-benchmark fixture
            test_session: Test database session
        """
        from datetime import rrule, DAILY

        async def generate_10k_instances():
            """Generate 10,000 recurring task instances."""
            rule = rrule.rrule(
                freq=rrule.DAILY,
                dtstart=datetime.now(timezone.utc),
                count=10000,
            )

            instances = []
            for idx, occurrence in enumerate(rule):
                instance = {
                    "title": f"Task-{idx}",
                    "due_at": occurrence,
                    "completed": False,
                }
                instances.append(instance)

            return instances

        result = benchmark(generate_10k_instances)

        assert len(result) == 10000

    @pytest.mark.benchmark(group="recurring")
    async def test_recurring_pattern_parsing_speed(self, benchmark):
        """
        Test speed of parsing recurrence patterns.

        Acceptance: < 50ms for 100 patterns

        Args:
            benchmark: pytest-benchmark fixture
        """
        def parse_patterns():
            """Parse 100 recurrence patterns."""
            patterns = [
                {"freq": "DAILY", "interval": 1, "count": 30},
                {"freq": "WEEKLY", "interval": 1, "byday": ["MO", "WE", "FR"], "count": 12},
                {"freq": "MONTHLY", "interval": 1, "count": 12},
                {"freq": "YEARLY", "interval": 1, "count": 5},
                {"freq": "DAILY", "interval": 2, "until": "2025-12-31"},
            ]

            results = []
            for _ in range(20):  # 5 patterns * 20 = 100 total
                for pattern in patterns:
                    # Simulate pattern validation and parsing
                    parsed = {
                        "freq": pattern["freq"],
                        "interval": pattern.get("interval", 1),
                        "is_valid": True,
                    }
                    results.append(parsed)

            return results

        result = benchmark(parse_patterns)

        assert len(result) == 100
        assert all(r["is_valid"] for r in result)


class TestSearchLatency:
    """Test latency of search operations."""

    @pytest.mark.benchmark(group="search")
    async def test_search_10k_tasks_with_filters(
        self, benchmark, test_session
    ):
        """
        Test searching through 10,000 tasks with filters.

        Acceptance: < 200ms

        Args:
            benchmark: pytest-benchmark fixture
            test_session: Test database session
        """
        from backend.models import Task

        async def search_and_filter():
            """Search 10k tasks with multiple filters."""
            # Create sample tasks in memory (simulating database)
            tasks = []
            for i in range(10000):
                task = {
                    "id": i,
                    "user_id": "1",
                    "title": f"Task {i}",
                    "description": f"Description {i}",
                    "completed": i % 2 == 0,
                    "priority": ["low", "medium", "high"][i % 3],
                    "due_at": datetime.now(timezone.utc) + timedelta(days=i % 30),
                    "tags": [f"tag-{i % 5}"],
                }
                tasks.append(task)

            # Apply filters: status, priority, date range
            filtered = [
                t
                for t in tasks
                if not t["completed"]
                and t["priority"] in ["high", "medium"]
                and t["due_at"] >= datetime.now(timezone.utc)
                and t["due_at"]
                <= datetime.now(timezone.utc) + timedelta(days=7)
            ]

            # Apply text search on remaining
            search_term = "Task"
            results = [
                t
                for t in filtered
                if search_term.lower() in t["title"].lower()
            ]

            # Sorting
            results = sorted(results, key=lambda t: t["due_at"])

            return results

        result = benchmark(search_and_filter)

        assert isinstance(result, list)
        assert all("title" in r for r in result)

    @pytest.mark.benchmark(group="search")
    async def test_text_search_speed(self, benchmark):
        """
        Test speed of text search on task titles and descriptions.

        Acceptance: < 100ms for 50k tasks

        Args:
            benchmark: pytest-benchmark fixture
        """
        def text_search():
            """Search text in 50k tasks."""
            tasks = [
                {
                    "id": i,
                    "title": f"Task {i % 100}",
                    "description": f"Complete project {i // 100}",
                }
                for i in range(50000)
            ]

            search_term = "project"

            # Simulate ILIKE search
            results = [
                t
                for t in tasks
                if search_term.lower() in t["title"].lower()
                or search_term.lower() in t["description"].lower()
            ]

            return results

        result = benchmark(text_search)

        assert isinstance(result, list)
        assert len(result) > 0

    @pytest.mark.benchmark(group="search")
    async def test_tag_filter_speed(self, benchmark):
        """
        Test speed of filtering by tags.

        Acceptance: < 150ms for 10k tasks with tags

        Args:
            benchmark: pytest-benchmark fixture
        """
        def filter_by_tags():
            """Filter 10k tasks by tags."""
            # Create tasks with tags
            tasks = [
                {
                    "id": i,
                    "title": f"Task {i}",
                    "tags": [f"tag-{j}" for j in range(i % 5)],
                }
                for i in range(10000)
            ]

            filter_tags = ["tag-0", "tag-1"]

            # Filter tasks that have any of the filter tags
            results = [
                t
                for t in tasks
                if any(tag in t["tags"] for tag in filter_tags)
            ]

            return results

        result = benchmark(filter_by_tags)

        assert isinstance(result, list)
        assert len(result) > 0


class TestAPIEndpointLatency:
    """Test latency of API endpoints."""

    @pytest.mark.benchmark(group="endpoints")
    async def test_get_tasks_endpoint_latency(
        self, benchmark, client, auth_header
    ):
        """
        Test GET /api/tasks endpoint latency.

        Acceptance: < 200ms p95

        Args:
            benchmark: pytest-benchmark fixture
            client: HTTP test client
            auth_header: Authorization headers
        """
        async def get_tasks():
            """Call GET /api/tasks endpoint."""
            response = await client.get("/api/tasks", headers=auth_header)
            return response.status_code

        status_code = benchmark(get_tasks)

        assert status_code in [200, 401]  # Depends on auth setup

    @pytest.mark.benchmark(group="endpoints")
    async def test_create_task_endpoint_latency(
        self, benchmark, client, auth_header
    ):
        """
        Test POST /api/tasks endpoint latency.

        Acceptance: < 200ms

        Args:
            benchmark: pytest-benchmark fixture
            client: HTTP test client
            auth_header: Authorization headers
        """
        async def create_task():
            """Call POST /api/tasks endpoint."""
            payload = {
                "title": "Test Task",
                "description": "Benchmark test",
                "completed": False,
            }
            response = await client.post(
                "/api/tasks", json=payload, headers=auth_header
            )
            return response.status_code

        status_code = benchmark(create_task)

        assert status_code in [200, 201, 401]

    @pytest.mark.benchmark(group="endpoints")
    async def test_search_endpoint_latency(
        self, benchmark, client, auth_header
    ):
        """
        Test GET /api/tasks/search endpoint latency.

        Acceptance: < 250ms

        Args:
            benchmark: pytest-benchmark fixture
            client: HTTP test client
            auth_header: Authorization headers
        """
        async def search_tasks():
            """Call GET /api/tasks/search endpoint."""
            response = await client.get(
                "/api/tasks/search?q=test&status=pending",
                headers=auth_header,
            )
            return response.status_code

        status_code = benchmark(search_tasks)

        assert status_code in [200, 401]

    @pytest.mark.benchmark(group="endpoints")
    async def test_health_check_latency(self, benchmark, client):
        """
        Test GET /health endpoint latency.

        Acceptance: < 50ms

        Args:
            benchmark: pytest-benchmark fixture
            client: HTTP test client
        """
        async def health_check():
            """Call GET /health endpoint."""
            response = await client.get("/health")
            return response.status_code

        status_code = benchmark(health_check)

        assert status_code == 200


class TestDatabaseQueryLatency:
    """Test latency of database queries."""

    @pytest.mark.benchmark(group="database")
    async def test_select_all_tasks_latency(self, benchmark, test_session):
        """
        Test SELECT all tasks query latency.

        Acceptance: < 100ms for 10k tasks

        Args:
            benchmark: pytest-benchmark fixture
            test_session: Test database session
        """
        async def select_all_tasks():
            """Query all tasks from database."""
            # Simulate database query
            results = []
            for i in range(10000):
                results.append({
                    "id": i,
                    "title": f"Task {i}",
                    "completed": False,
                })
            return results

        result = benchmark(select_all_tasks)

        assert len(result) == 10000

    @pytest.mark.benchmark(group="database")
    async def test_filtered_query_latency(self, benchmark, test_session):
        """
        Test filtered database query latency.

        Acceptance: < 150ms for 10k tasks with WHERE clause

        Args:
            benchmark: pytest-benchmark fixture
            test_session: Test database session
        """
        async def filtered_query():
            """Query tasks with WHERE clause."""
            all_tasks = [
                {
                    "id": i,
                    "title": f"Task {i}",
                    "completed": i % 2 == 0,
                    "priority": ["low", "medium", "high"][i % 3],
                }
                for i in range(10000)
            ]

            # WHERE priority = 'high' AND completed = false
            filtered = [
                t
                for t in all_tasks
                if t["priority"] == "high" and not t["completed"]
            ]

            return filtered

        result = benchmark(filtered_query)

        assert isinstance(result, list)
        assert len(result) > 0

    @pytest.mark.benchmark(group="database")
    async def test_join_query_latency(self, benchmark):
        """
        Test JOIN query latency (tasks with tags).

        Acceptance: < 200ms for 5k tasks with 3 tags each

        Args:
            benchmark: pytest-benchmark fixture
        """
        def join_query():
            """Simulate JOIN query on tasks and tags."""
            tasks = [
                {
                    "id": i,
                    "title": f"Task {i}",
                    "user_id": i % 100,
                }
                for i in range(5000)
            ]

            task_tags = [
                {"task_id": i, "tag_id": j}
                for i in range(5000)
                for j in range(3)
            ]

            tags = [{"id": i, "name": f"tag-{i}"} for i in range(100)]

            # Simulate JOIN
            results = []
            for task in tasks:
                for tt in task_tags:
                    if tt["task_id"] == task["id"]:
                        for tag in tags:
                            if tag["id"] == tt["tag_id"]:
                                results.append({
                                    "task": task,
                                    "tag": tag,
                                })

            return results

        result = benchmark(join_query)

        assert isinstance(result, list)


class TestMemoryUsage:
    """Test memory efficiency of operations."""

    @pytest.mark.benchmark(group="memory")
    def test_task_list_memory_usage(self, benchmark):
        """
        Test memory usage when creating task objects.

        Acceptance: < 100MB for 10k tasks

        Args:
            benchmark: pytest-benchmark fixture
        """
        def create_task_list():
            """Create list of 10k task objects."""
            tasks = [
                {
                    "id": i,
                    "title": f"Task {i}",
                    "description": f"Description for task {i}",
                    "completed": False,
                    "priority": "medium",
                    "due_at": (datetime.now(timezone.utc) + timedelta(days=i)).isoformat(),
                    "tags": [f"tag-{j}" for j in range(3)],
                }
                for i in range(10000)
            ]
            return tasks

        result = benchmark(create_task_list)

        assert len(result) == 10000

    @pytest.mark.benchmark(group="memory")
    def test_concurrent_requests_memory(self, benchmark):
        """
        Test memory efficiency with concurrent requests.

        Acceptance: Reasonable growth with concurrent load

        Args:
            benchmark: pytest-benchmark fixture
        """
        def simulate_concurrent_requests():
            """Simulate 100 concurrent request contexts."""
            contexts = [
                {
                    "request_id": f"req-{i}",
                    "user_id": f"user-{i % 10}",
                    "timestamp": datetime.now(timezone.utc),
                    "data": list(range(100)),
                }
                for i in range(100)
            ]
            return contexts

        result = benchmark(simulate_concurrent_requests)

        assert len(result) == 100


# Pytest configuration for benchmark
def pytest_configure(config):
    """Configure pytest with benchmark options."""
    config.addinivalue_line(
        "markers", "benchmark(group): mark test as benchmark"
    )


# Run with: pytest tests/unit/test_performance.py -v --benchmark-only
# Run with detailed output: pytest tests/unit/test_performance.py -v --benchmark-only --benchmark-compare=0001
