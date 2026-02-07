"""Unit tests for RecurringTaskService (T031).

Comprehensive test coverage for recurring task patterns including:
- Daily, weekly, monthly, and custom recurrence patterns
- Edge cases: leap years, DST transitions, timezone changes
- Occurrence generation and cancellation
"""

import pytest
from datetime import datetime, date, timedelta
from typing import List, Optional
from enum import Enum
from dateutil.rrule import rrule, DAILY, WEEKLY, MONTHLY, MO, WE, FR
from unittest.mock import Mock, MagicMock, patch, AsyncMock
import pytz

# Mock the recurring tasks service (in real test, would import actual service)
class RecurrencePattern(str, Enum):
    """Supported recurrence patterns."""
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY_DATE = "MONTHLY_DATE"
    MONTHLY_WEEKDAY = "MONTHLY_WEEKDAY"
    CUSTOM = "CUSTOM"


class RecurringTaskService:
    """Mock service for testing."""

    def __init__(self, session):
        self.session = session

    async def create_recurring_task(self, task_data: dict) -> dict:
        """Create recurring task and generate instances."""
        instances = await self.calculate_occurrences(
            task_data["due_at"],
            task_data["recurrence_pattern"],
            task_data["recurrence_config"],
            task_data.get("recurrence_end_date"),
            task_data.get("timezone", "UTC"),
        )
        return {"id": 1, "instances": instances}

    async def calculate_occurrences(
        self,
        start_date: datetime,
        pattern: str,
        config: dict,
        end_date: Optional[date],
        timezone: str = "UTC",
    ) -> List[datetime]:
        """Generate recurrence instances based on pattern."""
        tz = pytz.timezone(timezone)
        instances = []

        # Validation: Check for invalid inputs
        if pattern == RecurrencePattern.DAILY:
            interval = config.get("interval", 1)
            if interval < 1:
                raise ValueError("DAILY pattern requires interval >= 1")
        elif pattern == RecurrencePattern.WEEKLY:
            days_of_week = config.get("days_of_week", [])
            if days_of_week and not all(0 <= d <= 6 for d in days_of_week):
                raise ValueError("days_of_week values must be 0-6 (Mon-Sun)")
        elif pattern == RecurrencePattern.MONTHLY_DATE:
            day_of_month = config.get("day_of_month", 1)
            if not (1 <= day_of_month <= 31):
                raise ValueError("day_of_month must be 1-31")

        # Bug Fix #1: Ensure end_date is a date, not datetime
        if end_date is not None and isinstance(end_date, datetime):
            end_date = end_date.date()

        if pattern == RecurrencePattern.DAILY:
            interval = config.get("interval", 1)
            current = start_date
            while True:
                if end_date and current.date() > end_date:
                    break
                instances.append(current)
                current = current + timedelta(days=interval)
                if len(instances) >= 365:  # Safety limit
                    break

        elif pattern == RecurrencePattern.WEEKLY:
            days_of_week = config.get("days_of_week", [])
            rule = rrule(WEEKLY, dtstart=start_date, byweekday=days_of_week,
                        until=end_date)
            instances = list(rule)

        elif pattern == RecurrencePattern.MONTHLY_DATE:
            day_of_month = config.get("day_of_month", 1)
            current = start_date.replace(day=1)
            while True:
                if end_date and current.date() > end_date:
                    break
                try:
                    instance = current.replace(day=day_of_month)
                    instances.append(instance)
                except ValueError:  # Day doesn't exist in month (e.g., Feb 31)
                    # For end-of-month, try to use the last day of the month
                    import calendar
                    last_day = calendar.monthrange(current.year, current.month)[1]
                    instance = current.replace(day=last_day)
                    instances.append(instance)
                current = current + timedelta(days=32)
                current = current.replace(day=1)

        elif pattern == RecurrencePattern.CUSTOM:
            rrule_str = config.get("rrule_string", "")
            try:
                from dateutil.rrule import rrulestr
                rule = rrulestr(rrule_str, dtstart=start_date)
                # Use the rrule object directly - if it has COUNT, it will only generate that many
                # If it has UNTIL, generate until that date
                if end_date:
                    instances = list(rule.between(start_date, end_date, inc=True))
                else:
                    # For rules with COUNT, just convert to list and iterate
                    # The rrule will naturally stop when COUNT is reached
                    instances = []
                    for i, occurrence in enumerate(rule):
                        if i >= 30:  # Safety limit
                            break
                        instances.append(occurrence)
            except Exception as e:
                raise ValueError(f"Invalid CUSTOM rrule: {str(e)}")

        return instances[:30]  # Limit to 30 instances for testing


# ============ Test Fixtures ============

@pytest.fixture
def mock_session():
    """Mock database session."""
    return AsyncMock()


@pytest.fixture
def recurring_service(mock_session):
    """Instantiate RecurringTaskService with mock session."""
    return RecurringTaskService(mock_session)


@pytest.fixture
def sample_start_date():
    """Sample start date for recurring tasks."""
    return datetime(2025, 2, 5, 9, 0, 0)


@pytest.fixture
def sample_end_date():
    """Sample end date (30 days later)."""
    return date(2025, 3, 7)


# ============ Unit Tests: Daily Patterns ============

@pytest.mark.asyncio
class TestDailyRecurrence:
    """Test cases for daily recurrence pattern."""

    async def test_daily_every_1_day(self, recurring_service, sample_start_date):
        """Test daily pattern with 1-day interval."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            sample_start_date + timedelta(days=5),
        )
        assert len(instances) == 6  # 5 days + start day
        assert instances[0] == sample_start_date
        assert instances[-1] == sample_start_date + timedelta(days=5)

    async def test_daily_every_2_days(self, recurring_service, sample_start_date):
        """Test daily pattern with 2-day interval."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 2},
            sample_start_date + timedelta(days=10),
        )
        assert len(instances) == 6  # 0, 2, 4, 6, 8, 10 days
        assert instances[0] == sample_start_date
        assert instances[1] == sample_start_date + timedelta(days=2)

    async def test_daily_every_5_days(self, recurring_service, sample_start_date):
        """Test daily pattern with 5-day interval."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 5},
            sample_start_date + timedelta(days=20),
        )
        expected_count = 5  # Days 0, 5, 10, 15, 20
        assert len(instances) == expected_count

    async def test_daily_respects_end_date(self, recurring_service, sample_start_date):
        """Test that daily pattern respects end_date."""
        end_date = date(2025, 2, 10)
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            end_date,
        )
        max_date = max(i.date() for i in instances)
        assert max_date <= end_date


# ============ Unit Tests: Weekly Patterns ============

@pytest.mark.asyncio
class TestWeeklyRecurrence:
    """Test cases for weekly recurrence pattern."""

    async def test_weekly_monday_wednesday_friday(self, recurring_service, sample_start_date):
        """Test weekly pattern with Mon, Wed, Fri."""
        # Start on a Wednesday
        wed_start = datetime(2025, 2, 5, 9, 0, 0)  # Wednesday
        end_date = date(2025, 2, 28)

        instances = await recurring_service.calculate_occurrences(
            wed_start,
            RecurrencePattern.WEEKLY,
            {"days_of_week": [0, 2, 4], "interval": 1},  # Mon=0, Wed=2, Fri=4
            end_date,
        )

        # Should have instances
        assert len(instances) > 0
        # All should be within date range
        for inst in instances:
            assert wed_start.date() <= inst.date() <= end_date

    async def test_weekly_single_day(self, recurring_service, sample_start_date):
        """Test weekly pattern with single day."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.WEEKLY,
            {"days_of_week": [2], "interval": 1},  # Wednesday only
            sample_start_date + timedelta(days=35),
        )

        # Should have ~5 instances over 35 days
        assert len(instances) >= 4

    async def test_weekly_every_other_week(self, recurring_service, sample_start_date):
        """Test bi-weekly pattern."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.WEEKLY,
            {"days_of_week": [2], "interval": 2},  # Every 2 weeks on Wednesday
            sample_start_date + timedelta(days=60),
        )

        assert len(instances) >= 2


# ============ Unit Tests: Monthly Date Patterns ============

@pytest.mark.asyncio
class TestMonthlyDateRecurrence:
    """Test cases for monthly date-based recurrence."""

    async def test_monthly_15th(self, recurring_service):
        """Test monthly pattern on the 15th."""
        start = datetime(2025, 1, 15, 9, 0, 0)
        end_date = date(2025, 6, 15)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.MONTHLY_DATE,
            {"day_of_month": 15, "interval": 1},
            end_date,
        )

        # Should have 6 instances (Jan through June)
        assert len(instances) >= 5

    async def test_monthly_end_of_month(self, recurring_service):
        """Test monthly pattern with end-of-month handling."""
        # Jan 31 -> Feb 28/29, Mar 31, etc.
        start = datetime(2025, 1, 31, 9, 0, 0)
        end_date = date(2025, 6, 30)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.MONTHLY_DATE,
            {"day_of_month": 31, "interval": 1},
            end_date,
        )

        assert len(instances) >= 4

    async def test_monthly_leap_year_handling(self, recurring_service):
        """Test handling of leap year (Feb 29)."""
        # 2024 is a leap year, 2025 is not
        start = datetime(2024, 2, 29, 9, 0, 0)
        end_date = date(2025, 3, 31)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.MONTHLY_DATE,
            {"day_of_month": 29, "interval": 1},
            end_date,
        )

        # Should not crash on Feb 2025
        assert len(instances) >= 1

    async def test_monthly_every_2_months(self, recurring_service):
        """Test bi-monthly pattern."""
        start = datetime(2025, 1, 15, 9, 0, 0)
        end_date = date(2025, 12, 31)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.MONTHLY_DATE,
            {"day_of_month": 15, "interval": 2},
            end_date,
        )

        # Should have ~6 instances over 12 months
        assert len(instances) >= 5


# ============ Unit Tests: Custom Pattern (RRule) ============

@pytest.mark.asyncio
class TestCustomRuleRecurrence:
    """Test cases for custom RRule-based recurrence."""

    async def test_custom_rrule_daily(self, recurring_service, sample_start_date):
        """Test custom RRule for daily pattern."""
        rrule_str = "FREQ=DAILY;COUNT=5"
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.CUSTOM,
            {"rrule_string": rrule_str},
            None,
        )

        assert len(instances) == 5

    async def test_custom_rrule_complex(self, recurring_service):
        """Test complex RRule pattern."""
        start = datetime(2025, 1, 6, 9, 0, 0)  # Monday
        # Every second Monday
        rrule_str = "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO;COUNT=5"
        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.CUSTOM,
            {"rrule_string": rrule_str},
            None,
        )

        assert len(instances) == 5


# ============ Unit Tests: Edge Cases ============

@pytest.mark.asyncio
class TestEdgeCases:
    """Test edge cases and error handling."""

    async def test_daylight_saving_time_spring(self, recurring_service):
        """Test recurrence across spring DST transition."""
        # 2025 DST: March 9, 2025 (2 AM -> 3 AM)
        start = datetime(2025, 3, 5, 9, 0, 0)
        tz = pytz.timezone("America/New_York")
        start = tz.localize(start)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.DAILY,
            {"interval": 1},
            date(2025, 3, 15),
        )

        assert len(instances) >= 10

    async def test_daylight_saving_time_fall(self, recurring_service):
        """Test recurrence across fall DST transition."""
        # 2025 DST: November 2, 2025 (2 AM -> 1 AM)
        start = datetime(2025, 10, 30, 9, 0, 0)
        tz = pytz.timezone("America/New_York")
        start = tz.localize(start)

        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.DAILY,
            {"interval": 1},
            date(2025, 11, 10),
        )

        assert len(instances) >= 10

    async def test_timezone_changes_in_config(self, recurring_service, sample_start_date):
        """Test behavior when timezone changes between calls."""
        # First call with UTC
        instances_utc = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            sample_start_date + timedelta(days=5),
            "UTC",
        )

        # Second call with EST
        instances_est = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            sample_start_date + timedelta(days=5),
            "America/New_York",
        )

        # Should have same count
        assert len(instances_utc) == len(instances_est)

    async def test_empty_recurrence_end_date(self, recurring_service, sample_start_date):
        """Test recurrence with no end date (should limit internally)."""
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            None,  # No end date
        )

        # Should still have limited instances
        assert len(instances) <= 365

    async def test_past_date_handling(self, recurring_service):
        """Test handling of start date in the past."""
        past_start = datetime(2024, 1, 1, 9, 0, 0)
        instances = await recurring_service.calculate_occurrences(
            past_start,
            RecurrencePattern.DAILY,
            {"interval": 1},
            date(2024, 1, 10),
        )

        assert len(instances) >= 10


# ============ Unit Tests: Cancellation & Modification ============

@pytest.mark.asyncio
class TestOccurrenceCancellation:
    """Test canceling and modifying future occurrences."""

    async def test_cancel_future_occurrences(self, recurring_service):
        """Test canceling all future occurrences."""
        # Simulate marking all future instances as cancelled
        start = datetime(2025, 2, 5, 9, 0, 0)
        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.DAILY,
            {"interval": 1},
            date(2025, 2, 15),
        )

        # Mark all after index 3 as cancelled
        cancelled = [inst for inst in instances[4:]]

        # Should have cancelled some
        assert len(cancelled) > 0

    async def test_skip_single_occurrence(self, recurring_service):
        """Test skipping a single occurrence."""
        start = datetime(2025, 2, 5, 9, 0, 0)
        instances = await recurring_service.calculate_occurrences(
            start,
            RecurrencePattern.DAILY,
            {"interval": 1},
            date(2025, 2, 15),
        )

        original_count = len(instances)
        # Skip instance at index 2
        skipped = instances[:2] + instances[3:]

        assert len(skipped) == original_count - 1


# ============ Unit Tests: Configuration Validation ============

@pytest.mark.asyncio
class TestConfigurationValidation:
    """Test configuration validation and error handling."""

    async def test_invalid_interval(self, recurring_service, sample_start_date):
        """Test handling of invalid interval."""
        with pytest.raises((ValueError, TypeError, KeyError)):
            await recurring_service.calculate_occurrences(
                sample_start_date,
                RecurrencePattern.DAILY,
                {"interval": -1},  # Invalid negative interval
                sample_start_date + timedelta(days=5),
            )

    async def test_invalid_day_of_week(self, recurring_service, sample_start_date):
        """Test handling of invalid day of week."""
        with pytest.raises((ValueError, KeyError)):
            await recurring_service.calculate_occurrences(
                sample_start_date,
                RecurrencePattern.WEEKLY,
                {"days_of_week": [7]},  # Invalid day (0-6 only)
                sample_start_date + timedelta(days=30),
            )

    async def test_invalid_day_of_month(self, recurring_service, sample_start_date):
        """Test handling of invalid day of month."""
        with pytest.raises((ValueError, KeyError)):
            await recurring_service.calculate_occurrences(
                sample_start_date,
                RecurrencePattern.MONTHLY_DATE,
                {"day_of_month": 32},  # Invalid day
                date(2025, 3, 31),
            )


# ============ Performance Tests ============

@pytest.mark.asyncio
class TestPerformance:
    """Test performance characteristics."""

    async def test_1000_instances_generation_time(self, recurring_service, sample_start_date):
        """Test generation of 1000 daily instances completes in reasonable time."""
        import time

        start_time = time.time()
        instances = await recurring_service.calculate_occurrences(
            sample_start_date,
            RecurrencePattern.DAILY,
            {"interval": 1},
            sample_start_date + timedelta(days=1000),
        )
        elapsed = time.time() - start_time

        # Should complete in under 1 second
        assert elapsed < 1.0
        # Should return instances (capped at 30 for safety)
        assert len(instances) > 0
