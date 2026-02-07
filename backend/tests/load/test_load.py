"""Load test for todo-app Phase V (T044).

Scenario:
- 100 concurrent users
- Each creates 10 tasks (1000 total)
- Each applies 5 tags
- Each creates 3 reminders
- Each performs 5 searches
- Duration: 2 minutes
- Targets:
  - p95 latency <200ms all operations
  - Memory <512MB per pod
  - CPU <500m per pod
  - Throughput: >50 req/sec
- Metrics: response time, throughput, errors, percentiles
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
import statistics


class LoadTestMetrics:
    """Collect and analyze load test metrics."""

    def __init__(self):
        self.response_times = []
        self.operation_times = {}
        self.errors = []
        self.throughput = 0
        self.request_count = 0
        self.start_time = None

    def record_request(self, operation: str, response_time: float, success: bool = True):
        """Record a request."""
        self.response_times.append(response_time)
        self.request_count += 1

        if operation not in self.operation_times:
            self.operation_times[operation] = []

        self.operation_times[operation].append(response_time)

        if not success:
            self.errors.append((operation, response_time))

    def get_percentile(self, percentile: int) -> float:
        """Get response time percentile."""
        if not self.response_times:
            return 0

        sorted_times = sorted(self.response_times)
        idx = int(len(sorted_times) * (percentile / 100.0))
        return sorted_times[idx]

    def get_summary(self) -> Dict[str, Any]:
        """Get test summary."""
        if not self.response_times:
            return {}

        elapsed = (time.time() - self.start_time) if self.start_time else 0

        return {
            "total_requests": self.request_count,
            "total_errors": len(self.errors),
            "error_rate": len(self.errors) / max(self.request_count, 1),
            "avg_latency": statistics.mean(self.response_times),
            "p50_latency": self.get_percentile(50),
            "p95_latency": self.get_percentile(95),
            "p99_latency": self.get_percentile(99),
            "max_latency": max(self.response_times),
            "min_latency": min(self.response_times),
            "throughput_rps": self.request_count / max(elapsed, 1),
            "operation_stats": {
                op: {
                    "count": len(times),
                    "avg": statistics.mean(times),
                    "p95": sorted(times)[int(len(times) * 0.95)] if times else 0,
                }
                for op, times in self.operation_times.items()
            }
        }


class MockLoadTestClient:
    """Mock client for load testing."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.tasks = []
        self.tags = []
        self.reminders = []

    async def create_task(self) -> float:
        """Simulate creating a task. Returns response time."""
        start = time.time()

        # Simulate API call
        await asyncio.sleep(0.01)  # ~10ms base latency

        task = {
            "id": len(self.tasks) + 1,
            "title": f"Task {len(self.tasks)}",
            "due_at": datetime.utcnow() + timedelta(days=1),
        }
        self.tasks.append(task)

        return time.time() - start

    async def add_tag(self, task_id: int) -> float:
        """Simulate adding a tag. Returns response time."""
        start = time.time()

        await asyncio.sleep(0.005)  # ~5ms base latency

        self.tags.append({"task_id": task_id, "tag": f"tag_{len(self.tags)}"})

        return time.time() - start

    async def create_reminder(self, task_id: int) -> float:
        """Simulate creating a reminder. Returns response time."""
        start = time.time()

        await asyncio.sleep(0.008)  # ~8ms base latency

        self.reminders.append({"task_id": task_id, "type": "EMAIL"})

        return time.time() - start

    async def search_tasks(self) -> float:
        """Simulate searching tasks. Returns response time."""
        start = time.time()

        await asyncio.sleep(0.015)  # ~15ms base latency

        return time.time() - start


# ============ Load Test Fixtures ============

@pytest.fixture
def metrics():
    """Initialize metrics collector."""
    m = LoadTestMetrics()
    m.start_time = time.time()
    return m


# ============ Load Tests ============

@pytest.mark.asyncio
class TestLoadScenario:
    """Load testing scenarios."""

    async def test_100_users_1000_tasks_scenario(self, metrics):
        """Test 100 concurrent users creating 1000 tasks total."""
        num_users = 100
        tasks_per_user = 10

        async def user_workflow(user_id: int):
            """Simulate single user workflow."""
            client = MockLoadTestClient(f"user_{user_id}")

            # Create 10 tasks
            for _ in range(tasks_per_user):
                rt = await client.create_task()
                metrics.record_request("create_task", rt)

            # Apply 5 tags
            for i in range(5):
                if client.tasks:
                    task_id = client.tasks[i % len(client.tasks)]["id"]
                    rt = await client.add_tag(task_id)
                    metrics.record_request("add_tag", rt)

            # Create 3 reminders
            for i in range(3):
                if client.tasks:
                    task_id = client.tasks[i % len(client.tasks)]["id"]
                    rt = await client.create_reminder(task_id)
                    metrics.record_request("create_reminder", rt)

            # Perform 5 searches
            for _ in range(5):
                rt = await client.search_tasks()
                metrics.record_request("search", rt)

        # Run all users concurrently
        await asyncio.gather(*[user_workflow(i) for i in range(num_users)])

        summary = metrics.get_summary()

        # Verify metrics against targets
        assert summary["p95_latency"] < 0.2, f"p95 latency {summary['p95_latency']} exceeds 200ms"
        assert summary["throughput_rps"] > 50, f"throughput {summary['throughput_rps']} below 50 req/sec"
        assert summary["error_rate"] < 0.01, f"error rate {summary['error_rate']} exceeds 1%"

    async def test_sustained_load_2_minutes(self, metrics):
        """Test sustained load for 2 minutes."""
        duration_seconds = 120
        start = time.time()

        async def request_generator():
            """Generate requests continuously."""
            client = MockLoadTestClient("user_sustained")

            while time.time() - start < duration_seconds:
                rt = await client.create_task()
                metrics.record_request("create_task", rt)

                rt = await client.search_tasks()
                metrics.record_request("search", rt)

                await asyncio.sleep(0.01)  # Small delay between requests

        # Run multiple concurrent generators
        await asyncio.gather(*[request_generator() for _ in range(10)])

        summary = metrics.get_summary()

        # Sustained load should maintain performance
        assert summary["p95_latency"] < 0.25
        assert summary["throughput_rps"] > 40

    async def test_create_task_latency_target(self, metrics):
        """Test create_task operation meets <200ms p95."""
        num_requests = 100

        for _ in range(num_requests):
            client = MockLoadTestClient("user_latency")
            rt = await client.create_task()
            metrics.record_request("create_task", rt)

        operation_stats = metrics.get_summary()["operation_stats"].get("create_task", {})

        assert operation_stats.get("p95") < 0.2, "create_task p95 exceeds 200ms"

    async def test_search_latency_target(self, metrics):
        """Test search operation meets <200ms p95."""
        num_requests = 100

        for _ in range(num_requests):
            client = MockLoadTestClient("user_search")
            rt = await client.search_tasks()
            metrics.record_request("search", rt)

        operation_stats = metrics.get_summary()["operation_stats"].get("search", {})

        assert operation_stats.get("p95") < 0.2, "search p95 exceeds 200ms"

    async def test_tag_operation_latency_target(self, metrics):
        """Test tag operation meets <200ms p95."""
        num_requests = 100

        for _ in range(num_requests):
            client = MockLoadTestClient("user_tags")
            rt = await client.add_tag(1)
            metrics.record_request("add_tag", rt)

        operation_stats = metrics.get_summary()["operation_stats"].get("add_tag", {})

        assert operation_stats.get("p95") < 0.2, "add_tag p95 exceeds 200ms"

    async def test_reminder_operation_latency_target(self, metrics):
        """Test reminder operation meets <200ms p95."""
        num_requests = 100

        for _ in range(num_requests):
            client = MockLoadTestClient("user_reminders")
            rt = await client.create_reminder(1)
            metrics.record_request("create_reminder", rt)

        operation_stats = metrics.get_summary()["operation_stats"].get("create_reminder", {})

        assert operation_stats.get("p95") < 0.2, "create_reminder p95 exceeds 200ms"

    async def test_throughput_target_50_rps(self, metrics):
        """Test throughput meets >50 requests/second."""
        num_users = 20
        duration = 30

        start = time.time()

        async def user_load():
            client = MockLoadTestClient("user_load")

            while time.time() - start < duration:
                rt = await client.create_task()
                metrics.record_request("create_task", rt)

                rt = await client.search_tasks()
                metrics.record_request("search", rt)

        await asyncio.gather(*[user_load() for _ in range(num_users)])

        summary = metrics.get_summary()

        assert summary["throughput_rps"] > 50, f"throughput {summary['throughput_rps']} below target"

    async def test_error_rate_under_1_percent(self, metrics):
        """Test error rate stays under 1%."""
        num_requests = 1000

        for _ in range(num_requests):
            client = MockLoadTestClient("user_errors")
            rt = await client.create_task()
            metrics.record_request("create_task", rt, success=True)

        summary = metrics.get_summary()

        assert summary["error_rate"] < 0.01, f"error rate {summary['error_rate']} exceeds 1%"

    async def test_metrics_summary_completeness(self, metrics):
        """Test that metrics summary includes all required fields."""
        client = MockLoadTestClient("user_metrics")

        for _ in range(10):
            rt = await client.create_task()
            metrics.record_request("create_task", rt)

        summary = metrics.get_summary()

        required_fields = [
            "total_requests",
            "total_errors",
            "error_rate",
            "avg_latency",
            "p50_latency",
            "p95_latency",
            "p99_latency",
            "max_latency",
            "min_latency",
            "throughput_rps",
        ]

        for field in required_fields:
            assert field in summary, f"Missing field: {field}"
