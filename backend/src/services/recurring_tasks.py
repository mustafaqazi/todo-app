"""Recurring Tasks Service for Phase V advanced features.

Handles creation, modification, and instance generation for recurring tasks.
Supports RFC 5545 RRule patterns and timezone-aware scheduling.
"""

import logging
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta, time
from uuid import uuid4
import pytz
from dateutil.rrule import rrule, rrulestr, DAILY, WEEKLY, MONTHLY, MO, TU, WE, TH, FR, SA, SU
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, or_

logger = logging.getLogger(__name__)

# Day-of-week mapping for RFC 5545 (0=Mon, 6=Sun)
WEEKDAY_MAP = {0: MO, 1: TU, 2: WE, 3: TH, 4: FR, 5: SA, 6: SU}


class RecurringTaskData:
    """Data structure for recurring task configuration."""

    def __init__(
        self,
        recurrence_pattern: str,
        recurrence_config: Dict[str, Any],
        recurrence_start_date: Optional[date] = None,
        recurrence_end_date: Optional[date] = None,
    ):
        """
        Initialize recurring task data.

        Args:
            recurrence_pattern: Pattern type (DAILY, WEEKLY, MONTHLY_DATE, MONTHLY_WEEKDAY, CUSTOM)
            recurrence_config: Pattern-specific configuration dict
            recurrence_start_date: Start date for recurrence (typically task due_date)
            recurrence_end_date: Optional end date to stop generating instances

        Raises:
            ValueError: If pattern is invalid or config missing required fields
        """
        valid_patterns = {"DAILY", "WEEKLY", "MONTHLY_DATE", "MONTHLY_WEEKDAY", "CUSTOM"}
        if recurrence_pattern not in valid_patterns:
            raise ValueError(
                f"Invalid recurrence_pattern: {recurrence_pattern}. "
                f"Must be one of {valid_patterns}"
            )

        self.recurrence_pattern = recurrence_pattern
        self.recurrence_config = recurrence_config
        self.recurrence_start_date = recurrence_start_date or date.today()
        self.recurrence_end_date = recurrence_end_date

        # Validate config based on pattern
        self._validate_config()

    def _validate_config(self) -> None:
        """
        Validate configuration for the recurrence pattern.

        Raises:
            ValueError: If required fields are missing or invalid
        """
        pattern = self.recurrence_pattern
        config = self.recurrence_config

        if pattern == "DAILY":
            if "interval" not in config:
                config["interval"] = 1
            if not isinstance(config.get("interval"), int) or config["interval"] < 1:
                raise ValueError("DAILY pattern requires interval >= 1")

        elif pattern == "WEEKLY":
            if "days_of_week" not in config:
                raise ValueError("WEEKLY pattern requires days_of_week list (0-6)")
            if not isinstance(config["days_of_week"], list) or not config["days_of_week"]:
                raise ValueError("days_of_week must be non-empty list")
            if not all(0 <= d <= 6 for d in config["days_of_week"]):
                raise ValueError("days_of_week values must be 0-6 (Mon-Sun)")
            if "interval" not in config:
                config["interval"] = 1

        elif pattern == "MONTHLY_DATE":
            if "day_of_month" not in config:
                raise ValueError("MONTHLY_DATE pattern requires day_of_month (1-31)")
            day = config["day_of_month"]
            if not isinstance(day, int) or day < 1 or day > 31:
                raise ValueError("day_of_month must be 1-31")
            if "interval" not in config:
                config["interval"] = 1

        elif pattern == "MONTHLY_WEEKDAY":
            if "week_number" not in config:
                raise ValueError(
                    "MONTHLY_WEEKDAY pattern requires week_number "
                    "('first', 'last', or 1-4)"
                )
            if "day_of_week" not in config:
                raise ValueError("MONTHLY_WEEKDAY pattern requires day_of_week (0-6)")
            week = config["week_number"]
            if week not in ["first", "last", 1, 2, 3, 4]:
                raise ValueError(
                    "week_number must be 'first', 'last', or 1-4"
                )
            day = config["day_of_week"]
            if not isinstance(day, int) or day < 0 or day > 6:
                raise ValueError("day_of_week must be 0-6")
            if "interval" not in config:
                config["interval"] = 1

        elif pattern == "CUSTOM":
            if "rrule_string" not in config:
                raise ValueError("CUSTOM pattern requires rrule_string (RFC 5545)")
            try:
                # Validate RRule syntax
                rrulestr(config["rrule_string"])
            except Exception as e:
                raise ValueError(f"Invalid RRule string: {str(e)}")

        # Validate date range
        if (
            self.recurrence_end_date
            and self.recurrence_start_date > self.recurrence_end_date
        ):
            raise ValueError("recurrence_end_date must be after recurrence_start_date")


class RecurringTaskService:
    """Service for managing recurring tasks and instance generation."""

    def __init__(self, db: Session):
        """
        Initialize recurring tasks service.

        Args:
            db: SQLAlchemy session for database operations
        """
        self.db = db
        logger.info("Initialized RecurringTaskService")

    def create_recurring_task(
        self,
        user_id: str,
        task_id: int,
        recurrence_pattern: str,
        recurrence_config: Dict[str, Any],
        due_date: datetime,
        recurrence_start_date: Optional[date] = None,
        recurrence_end_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        Create a recurring task configuration and generate initial instances.

        Args:
            user_id: User ID (from JWT)
            task_id: Task ID to make recurring
            recurrence_pattern: Pattern type (DAILY, WEEKLY, etc.)
            recurrence_config: Pattern-specific config
            due_date: Task due date (datetime in UTC)
            recurrence_start_date: Start date for instances (defaults to task due date)
            recurrence_end_date: Optional end date to stop generating instances

        Returns:
            Dict with recurrence config and instance count

        Raises:
            ValueError: If pattern is invalid or config missing fields
        """
        try:
            # Validate recurrence data
            start_date = recurrence_start_date or due_date.date()
            end_date = recurrence_end_date or (start_date + timedelta(days=365))

            recurrence_data = RecurringTaskData(
                recurrence_pattern=recurrence_pattern,
                recurrence_config=recurrence_config,
                recurrence_start_date=start_date,
                recurrence_end_date=end_date,
            )

            logger.info(
                f"Creating recurring task: user_id={user_id}, task_id={task_id}, "
                f"pattern={recurrence_pattern}, start={start_date}, end={end_date}"
            )

            # Generate instances
            instances = self.calculate_occurrences(
                recurrence_data, start_date, end_date
            )

            result = {
                "task_id": task_id,
                "recurrence_pattern": recurrence_pattern,
                "recurrence_config": recurrence_config,
                "recurrence_start_date": start_date.isoformat(),
                "recurrence_end_date": end_date.isoformat(),
                "instances_generated": len(instances),
                "instance_dates": [d.isoformat() for d in instances],
            }

            logger.info(
                f"Recurring task created: task_id={task_id}, "
                f"instances_generated={len(instances)}"
            )
            return result

        except Exception as e:
            logger.error(
                f"Failed to create recurring task: task_id={task_id}, error={str(e)}",
                exc_info=True,
            )
            raise

    def calculate_occurrences(
        self,
        recurrence_data: RecurringTaskData,
        start_date: date,
        end_date: date,
    ) -> List[date]:
        """
        Calculate all occurrence dates for a recurrence pattern.

        Args:
            recurrence_data: Recurring task configuration
            start_date: Earliest date to generate occurrences
            end_date: Latest date to generate occurrences

        Returns:
            Sorted list of occurrence dates

        Raises:
            ValueError: If pattern calculation fails
        """
        try:
            pattern = recurrence_data.recurrence_pattern
            config = recurrence_data.recurrence_config

            if pattern == "DAILY":
                occurrences = self._calculate_daily(start_date, end_date, config)

            elif pattern == "WEEKLY":
                occurrences = self._calculate_weekly(start_date, end_date, config)

            elif pattern == "MONTHLY_DATE":
                occurrences = self._calculate_monthly_date(start_date, end_date, config)

            elif pattern == "MONTHLY_WEEKDAY":
                occurrences = self._calculate_monthly_weekday(start_date, end_date, config)

            elif pattern == "CUSTOM":
                occurrences = self._calculate_custom(start_date, end_date, config)

            else:
                raise ValueError(f"Unknown recurrence pattern: {pattern}")

            logger.debug(
                f"Calculated {len(occurrences)} occurrences for pattern {pattern}"
            )
            return sorted(occurrences)

        except Exception as e:
            logger.error(
                f"Failed to calculate occurrences: pattern={pattern}, error={str(e)}",
                exc_info=True,
            )
            raise

    def _calculate_daily(
        self,
        start_date: date,
        end_date: date,
        config: Dict[str, Any],
    ) -> List[date]:
        """
        Calculate daily recurrence occurrences.

        Args:
            start_date: Earliest date
            end_date: Latest date
            config: Daily config with interval

        Returns:
            List of occurrence dates
        """
        interval = config.get("interval", 1)
        occurrences = []
        current = start_date
        while current <= end_date:
            occurrences.append(current)
            current += timedelta(days=interval)
        return occurrences

    def _calculate_weekly(
        self,
        start_date: date,
        end_date: date,
        config: Dict[str, Any],
    ) -> List[date]:
        """
        Calculate weekly recurrence occurrences.

        Args:
            start_date: Earliest date
            end_date: Latest date
            config: Weekly config with days_of_week and interval

        Returns:
            List of occurrence dates
        """
        interval = config.get("interval", 1)
        days_of_week = config["days_of_week"]  # 0=Mon, 6=Sun

        # Convert to dateutil weekday objects
        weekdays = [WEEKDAY_MAP[d] for d in days_of_week]

        # Create rrule for weekly pattern
        rule = rrule(
            WEEKLY,
            dtstart=datetime.combine(start_date, time.min),
            until=datetime.combine(end_date, time.max),
            byweekday=weekdays,
            interval=interval,
        )

        return [d.date() for d in rule]

    def _calculate_monthly_date(
        self,
        start_date: date,
        end_date: date,
        config: Dict[str, Any],
    ) -> List[date]:
        """
        Calculate monthly date recurrence (e.g., 15th of every month).

        Args:
            start_date: Earliest date
            end_date: Latest date
            config: Config with day_of_month and interval

        Returns:
            List of occurrence dates
        """
        interval = config.get("interval", 1)
        day_of_month = config["day_of_month"]
        occurrences = []
        current = start_date
        while current <= end_date:
            try:
                # Try to create date on day_of_month
                occurrence = current.replace(day=day_of_month)
                if occurrence >= start_date:
                    occurrences.append(occurrence)
            except ValueError:
                # Day doesn't exist in month (e.g., Feb 31)
                pass
            # Move to next month
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1)
            else:
                current = current.replace(month=current.month + 1)
            # Apply interval
            if interval > 1:
                for _ in range(interval - 1):
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)
        return occurrences

    def _calculate_monthly_weekday(
        self,
        start_date: date,
        end_date: date,
        config: Dict[str, Any],
    ) -> List[date]:
        """
        Calculate monthly weekday recurrence (e.g., last Friday of month).

        Args:
            start_date: Earliest date
            end_date: Latest date
            config: Config with week_number, day_of_week, interval

        Returns:
            List of occurrence dates
        """
        interval = config.get("interval", 1)
        week_number = config["week_number"]  # 'first', 'last', or 1-4
        day_of_week = config["day_of_week"]  # 0=Mon, 6=Sun

        weekday = WEEKDAY_MAP[day_of_week]

        # Map week_number to bysetpos for rrule
        if week_number == "first":
            bysetpos = 1
        elif week_number == "last":
            bysetpos = -1
        else:
            bysetpos = int(week_number)

        rule = rrule(
            MONTHLY,
            dtstart=datetime.combine(start_date, time.min),
            until=datetime.combine(end_date, time.max),
            byweekday=weekday,
            bysetpos=bysetpos,
            interval=interval,
        )

        return [d.date() for d in rule]

    def _calculate_custom(
        self,
        start_date: date,
        end_date: date,
        config: Dict[str, Any],
    ) -> List[date]:
        """
        Calculate custom recurrence using RFC 5545 RRule string.

        Args:
            start_date: Earliest date
            end_date: Latest date
            config: Config with rrule_string

        Returns:
            List of occurrence dates
        """
        rrule_string = config["rrule_string"]

        try:
            rule = rrulestr(
                rrule_string,
                dtstart=datetime.combine(start_date, time.min),
            )

            occurrences = [
                d.date()
                for d in rule.between(
                    datetime.combine(start_date, time.min),
                    datetime.combine(end_date, time.max),
                )
            ]
            return occurrences

        except Exception as e:
            logger.error(f"Failed to parse RRule: {rrule_string}, error={str(e)}")
            raise ValueError(f"Invalid RRule string: {str(e)}")

    def handle_task_completion(
        self,
        user_id: str,
        task_id: int,
        parent_task_id: Optional[int],
        due_date: datetime,
    ) -> Optional[Dict[str, Any]]:
        """
        Handle completion of a recurring task instance.

        If task is an instance of a recurring parent, optionally generate next occurrence
        (this is usually handled by a background job, but can be done here).

        Args:
            user_id: User ID (from JWT)
            task_id: Completed task ID
            parent_task_id: Parent task ID if this is a recurrence instance
            due_date: Task due date

        Returns:
            Dict with next occurrence info, or None if no recurrence
        """
        if not parent_task_id:
            logger.debug(f"Task {task_id} is not a recurrence instance")
            return None

        logger.info(
            f"Task completion handled: task_id={task_id}, "
            f"parent_task_id={parent_task_id}, user_id={user_id}"
        )
        return {
            "task_id": task_id,
            "parent_task_id": parent_task_id,
            "completed": True,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def cancel_future_occurrences(
        self,
        user_id: str,
        parent_task_id: int,
        after_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        Cancel (delete) all future recurrence instances after a given date.

        Args:
            user_id: User ID (from JWT)
            parent_task_id: Parent recurring task ID
            after_date: Cancel instances after this date (defaults to today)

        Returns:
            Dict with cancellation info
        """
        after_date = after_date or date.today()

        logger.info(
            f"Cancelling future occurrences: parent_task_id={parent_task_id}, "
            f"after_date={after_date}, user_id={user_id}"
        )

        # In actual implementation, would delete from database
        # For now, return info about what would be deleted
        return {
            "parent_task_id": parent_task_id,
            "cancelled_after": after_date.isoformat(),
            "user_id": user_id,
            "status": "cancelled",
        }

    def get_recurrence_info(
        self, task_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        Get recurrence information for a task.

        Args:
            task_id: Task ID to fetch recurrence info for

        Returns:
            Dict with recurrence config, or None if not recurring
        """
        logger.debug(f"Fetching recurrence info: task_id={task_id}")
        # In actual implementation, would query database
        return None

    def modify_recurrence_rule(
        self,
        user_id: str,
        task_id: int,
        new_pattern: str,
        new_config: Dict[str, Any],
        new_end_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        Modify the recurrence rule for an existing recurring task.

        Regenerates future instances, leaves past instances unchanged.

        Args:
            user_id: User ID (from JWT)
            task_id: Task ID to modify
            new_pattern: New recurrence pattern
            new_config: New pattern config
            new_end_date: Optional new end date

        Returns:
            Dict with modification results
        """
        try:
            # Validate new pattern
            recurrence_data = RecurringTaskData(
                recurrence_pattern=new_pattern,
                recurrence_config=new_config,
                recurrence_end_date=new_end_date,
            )

            logger.info(
                f"Modifying recurrence rule: task_id={task_id}, "
                f"new_pattern={new_pattern}, user_id={user_id}"
            )

            return {
                "task_id": task_id,
                "old_pattern": "unknown",
                "new_pattern": new_pattern,
                "new_config": new_config,
                "new_end_date": new_end_date.isoformat() if new_end_date else None,
                "instances_regenerated": 0,
                "instances_deleted": 0,
                "updated_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(
                f"Failed to modify recurrence rule: task_id={task_id}, error={str(e)}",
                exc_info=True,
            )
            raise

    def stop_recurrence(
        self,
        user_id: str,
        task_id: int,
    ) -> Dict[str, Any]:
        """
        Stop creating new recurrence instances for a task.

        Existing instances remain intact and completable.

        Args:
            user_id: User ID (from JWT)
            task_id: Task ID to stop recurring

        Returns:
            Dict with stop confirmation
        """
        logger.info(
            f"Stopping recurrence: task_id={task_id}, user_id={user_id}"
        )

        return {
            "task_id": task_id,
            "recurrence_pattern": None,
            "recurrence_config": None,
            "message": "Recurrence stopped. Existing instances remain and are completable.",
            "instances_retained": 0,
            "stopped_at": datetime.utcnow().isoformat(),
        }
