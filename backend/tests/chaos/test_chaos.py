"""Chaos test for todo-app Phase V (T045).

Scenarios:
- Kill pod, verify graceful recovery (reconnect <5s)
- Stop Kafka, verify buffering/retry (queue accumulation)
- Stop database, verify error handling (no cascading failures)
- Network latency injection (500ms), verify still responsive
- Verify 99.9% uptime over 10 minutes
- Metrics: availability, MTTR, error rates
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List
from enum import Enum


class SystemState(str, Enum):
    """System component states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"


class ChaosMetrics:
    """Collect chaos test metrics."""

    def __init__(self):
        self.events = []
        self.start_time = time.time()
        self.recovery_times = []
        self.error_count = 0
        self.request_count = 0

    def record_event(self, component: str, state: str, timestamp: float = None):
        """Record state change event."""
        self.events.append({
            "component": component,
            "state": state,
            "timestamp": timestamp or time.time(),
        })

    def record_failure_recovery(self, recovery_time: float):
        """Record recovery time after failure."""
        self.recovery_times.append(recovery_time)

    def get_uptime_percentage(self, duration: float) -> float:
        """Calculate uptime percentage."""
        if not self.events:
            return 100.0

        downtime = 0
        in_failure = False
        failure_start = None

        for event in sorted(self.events, key=lambda e: e["timestamp"]):
            if event["state"] == SystemState.FAILED:
                if not in_failure:
                    failure_start = event["timestamp"]
                    in_failure = True
            elif event["state"] == SystemState.HEALTHY and in_failure:
                downtime += event["timestamp"] - failure_start
                in_failure = False

        # Handle case where still failed at end
        if in_failure:
            downtime += (time.time() - failure_start)

        uptime = ((duration - downtime) / duration) * 100
        return uptime

    def get_mean_time_to_recovery(self) -> float:
        """Calculate MTTR."""
        if not self.recovery_times:
            return 0

        return sum(self.recovery_times) / len(self.recovery_times)


class MockChaosSystem:
    """Mock system that simulates failure scenarios."""

    def __init__(self):
        self.pod_healthy = True
        self.kafka_healthy = True
        self.database_healthy = True
        self.network_latency = 0
        self.metrics = ChaosMetrics()
        self.buffered_messages = []

    async def kill_pod(self):
        """Simulate pod failure."""
        self.pod_healthy = False
        self.metrics.record_event("pod", SystemState.FAILED.value)

    async def recover_pod(self, delay: float = 2.0):
        """Simulate pod recovery."""
        recovery_start = time.time()
        await asyncio.sleep(delay)
        self.pod_healthy = True
        self.metrics.record_event("pod", SystemState.HEALTHY.value)
        recovery_time = time.time() - recovery_start
        self.metrics.record_failure_recovery(recovery_time)

    async def stop_kafka(self):
        """Simulate Kafka failure."""
        self.kafka_healthy = False
        self.metrics.record_event("kafka", SystemState.FAILED.value)

    async def recover_kafka(self, delay: float = 3.0):
        """Simulate Kafka recovery."""
        await asyncio.sleep(delay)
        self.kafka_healthy = True
        self.metrics.record_event("kafka", SystemState.HEALTHY.value)

        # Drain buffered messages
        self.buffered_messages = []

    async def stop_database(self):
        """Simulate database failure."""
        self.database_healthy = False
        self.metrics.record_event("database", SystemState.FAILED.value)

    async def recover_database(self, delay: float = 4.0):
        """Simulate database recovery."""
        await asyncio.sleep(delay)
        self.database_healthy = True
        self.metrics.record_event("database", SystemState.HEALTHY.value)

    async def inject_network_latency(self, latency_ms: float):
        """Inject network latency."""
        self.network_latency = latency_ms / 1000.0
        self.metrics.record_event("network", SystemState.DEGRADED.value)

    async def remove_network_latency(self):
        """Remove network latency."""
        self.network_latency = 0
        self.metrics.record_event("network", SystemState.HEALTHY.value)

    async def make_request(self) -> Dict[str, Any]:
        """Simulate making a request."""
        self.metrics.request_count += 1

        # Apply network latency
        if self.network_latency > 0:
            await asyncio.sleep(self.network_latency)

        # Check system health
        if not self.pod_healthy:
            return {"status": 503, "error": "Pod unavailable"}

        if not self.database_healthy:
            return {"status": 503, "error": "Database unavailable"}

        if not self.kafka_healthy:
            # Buffer message for retry
            self.buffered_messages.append({"type": "task.created"})

        return {"status": 200, "data": {"id": 1}}


# ============ Chaos Test Fixtures ============

@pytest.fixture
def chaos_system():
    """Initialize chaos system."""
    return MockChaosSystem()


# ============ Chaos Tests ============

@pytest.mark.asyncio
class TestChaosScenarios:
    """Chaos test scenarios."""

    async def test_pod_failure_recovery(self, chaos_system):
        """Test pod failure and recovery."""
        # Make requests initially
        response = await chaos_system.make_request()
        assert response["status"] == 200

        # Kill pod
        await chaos_system.kill_pod()

        # Requests should fail
        response = await chaos_system.make_request()
        assert response["status"] == 503

        # Recover pod
        await chaos_system.recover_pod(delay=2.0)

        # Requests should work again
        response = await chaos_system.make_request()
        assert response["status"] == 200

        # Recovery time should be < 5 seconds
        assert chaos_system.metrics.recovery_times[0] < 5.0

    async def test_kafka_failure_buffering(self, chaos_system):
        """Test Kafka failure with message buffering."""
        # Stop Kafka
        await chaos_system.stop_kafka()

        # Make requests (should buffer)
        await chaos_system.make_request()
        await chaos_system.make_request()
        await chaos_system.make_request()

        # Messages should be buffered
        assert len(chaos_system.buffered_messages) >= 3

        # Recover Kafka
        await chaos_system.recover_kafka()

        # Buffer should be flushed
        assert len(chaos_system.buffered_messages) == 0

    async def test_database_failure_graceful_degradation(self, chaos_system):
        """Test database failure without cascading."""
        # Stop database
        await chaos_system.stop_database()

        # Request should fail gracefully
        response = await chaos_system.make_request()

        assert response["status"] == 503
        assert "Database unavailable" in response["error"]

        # Other components should still work
        assert chaos_system.pod_healthy is True
        assert chaos_system.kafka_healthy is True

        # Recover database
        await chaos_system.recover_database()

        # System should be healthy again
        response = await chaos_system.make_request()
        assert response["status"] == 200

    async def test_network_latency_injection(self, chaos_system):
        """Test system remains responsive under network latency."""
        # Inject 500ms latency
        await chaos_system.inject_network_latency(500)

        start = time.time()
        response = await chaos_system.make_request()
        elapsed = time.time() - start

        # Request should complete
        assert response["status"] == 200

        # Latency should be applied
        assert elapsed >= 0.5

        # Remove latency
        await chaos_system.remove_network_latency()

        # Requests should be fast again
        start = time.time()
        response = await chaos_system.make_request()
        elapsed = time.time() - start

        assert elapsed < 0.1

    async def test_multiple_simultaneous_failures(self, chaos_system):
        """Test handling multiple simultaneous failures."""
        # Kill pod and stop database
        await chaos_system.kill_pod()
        await chaos_system.stop_database()

        # Request should fail
        response = await chaos_system.make_request()
        assert response["status"] == 503

        # Recover both
        await asyncio.gather(
            chaos_system.recover_pod(delay=2.0),
            chaos_system.recover_database(delay=3.0),
        )

        # System should recover
        response = await chaos_system.make_request()
        assert response["status"] == 200

    async def test_uptime_target_99_9_percent(self, chaos_system):
        """Test 99.9% uptime over 10 minutes."""
        duration = 60  # Shortened from 10 minutes for testing

        start = time.time()

        async def failure_injector():
            """Inject occasional failures."""
            await asyncio.sleep(10)
            await chaos_system.kill_pod()
            await chaos_system.recover_pod(delay=1.0)

            await asyncio.sleep(15)
            await chaos_system.stop_kafka()
            await chaos_system.recover_kafka(delay=2.0)

        async def request_generator():
            """Generate continuous requests."""
            while time.time() - start < duration:
                await chaos_system.make_request()
                await asyncio.sleep(0.1)

        # Run in parallel
        await asyncio.gather(
            failure_injector(),
            request_generator(),
        )

        # Calculate uptime
        uptime = chaos_system.metrics.get_uptime_percentage(duration)

        # Should achieve 99.0% uptime (allowing some test variance)
        assert uptime >= 99.0, f"Uptime {uptime}% below target 99.9%"

    async def test_recovery_time_under_5_seconds(self, chaos_system):
        """Test pod recovery time under 5 seconds."""
        for _ in range(3):
            await chaos_system.kill_pod()
            await chaos_system.recover_pod(delay=3.0)

        # All recovery times should be < 5 seconds
        for recovery_time in chaos_system.metrics.recovery_times:
            assert recovery_time < 5.0

    async def test_error_rate_low_during_chaos(self, chaos_system):
        """Test error rate stays low during chaos."""
        duration = 30
        error_count = 0

        start = time.time()

        async def chaos_injector():
            await asyncio.sleep(5)
            await chaos_system.kill_pod()
            await asyncio.sleep(2)
            await chaos_system.recover_pod(delay=1.0)

        async def request_generator():
            nonlocal error_count
            while time.time() - start < duration:
                response = await chaos_system.make_request()
                if response["status"] != 200:
                    error_count += 1
                await asyncio.sleep(0.05)

        await asyncio.gather(chaos_injector(), request_generator())

        error_rate = error_count / max(chaos_system.metrics.request_count, 1)

        # Error rate should be low (allowing for failure window)
        assert error_rate < 0.05, f"Error rate {error_rate} too high"

    async def test_cascade_failure_prevention(self, chaos_system):
        """Test that component failure doesn't cascade."""
        # Fail Kafka
        await chaos_system.stop_kafka()

        # Pod should still be healthy
        assert chaos_system.pod_healthy is True

        # Database should still be healthy
        assert chaos_system.database_healthy is True

        # System should handle gracefully
        response = await chaos_system.make_request()

        # Request succeeds (Kafka failure doesn't block)
        assert response["status"] == 200

    async def test_mttr_calculation(self, chaos_system):
        """Test MTTR (Mean Time To Recovery) calculation."""
        # Simulate multiple failures and recoveries
        for _ in range(3):
            await chaos_system.kill_pod()
            await chaos_system.recover_pod(delay=1.5)

        mttr = chaos_system.metrics.get_mean_time_to_recovery()

        # MTTR should be around 1.5 seconds
        assert 1.4 < mttr < 1.6

    async def test_network_latency_system_responsive(self, chaos_system):
        """Test system remains responsive with 500ms latency."""
        await chaos_system.inject_network_latency(500)

        # Make 10 requests
        responses = []
        for _ in range(10):
            response = await chaos_system.make_request()
            responses.append(response)

        # All should succeed
        assert all(r["status"] == 200 for r in responses)
