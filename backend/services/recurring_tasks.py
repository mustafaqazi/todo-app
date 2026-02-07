"""Recurring tasks service for handling recurrence patterns and instance generation."""

import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator
from dateutil.rrule import rrule, DAILY, WEEKLY, MONTHLY, MO, TU, WE, TH, FR, SA, SU, rrulestr
from sqlmodel import Session, select, func

logger = logging.getLogger(__name__)


class RecurrencePattern(str, Enum):
    """Supported recurrence patterns."""

    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY_DATE = "MONTHLY_DATE"
    MONTHLY_WEEKDAY = "MONTHLY_WEEKDAY"
    CUSTOM = "CUSTOM"


class RecurringTaskData(BaseModel):
    """Pydantic model for recurring task creation and validation."""

    title: str = Field(..., min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, max_length=2000, description="Task description")
    due_at: datetime = Field(..., description="Due date/time for the first task instance")
    timezone: str = Field(default="UTC", description="User's timezone for recurrence calculation")
    recurrence_pattern: RecurrencePattern = Field(..., description="Type of recurrence")
    recurrence_config: Dict[str, Any] = Field(
        ...,
        description="Pattern-specific configuration (interval, days_of_week, etc.)"
    )
    recurrence_end_date: Optional[date] = Field(
        None,
        description="Optional end date for recurrence generation"
    )
    user_id: str = Field(..., description="User ID from JWT")

    @validator("recurrence_config", pre=True, always=True)
    def validate_config(cls, v: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
        """Validate recurrence_config matches the selected pattern."""
        if not isinstance(v, dict):
            raise ValueError("recurrence_config must be a dict")

        pattern = values.get("recurrence_pattern")

        if pattern == RecurrencePattern.DAILY:
            if "interval" not in v:
                v["interval"] = 1
            if v.get("interval", 1) < 1:
                raise ValueError("DAILY interval must be >= 1")

        elif pattern == RecurrencePattern.WEEKLY:
            if "days_of_week" not in v:
                raise ValueError("WEEKLY pattern requires days_of_week")
            if not isinstance(v["days_of_week"], list) or len(v["days_of_week"]) == 0:
                raise ValueError("days_of_week must be non-empty list (0=Mon, 6=Sun)")
            if any(d not in range(7) for d in v["days_of_week"]):
                raise ValueError("days_of_week values must be 0-6")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.MONTHLY_DATE:
            if "day_of_month" not in v:
                raise ValueError("MONTHLY_DATE pattern requires day_of_month")
            if not 1 <= v["day_of_month"] <= 31:
                raise ValueError("day_of_month must be 1-31")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.MONTHLY_WEEKDAY:
            required = ["week_number", "day_of_week"]
            if not all(k in v for k in required):
                raise ValueError(f"MONTHLY_WEEKDAY requires: {required}")
            if v["week_number"] not in ["first", "last", "1", "2", "3", "4", 1, 2, 3, 4, -1]:
                raise ValueError("week_number must be 'first', 'last', or 1-4")
            if not 0 <= v["day_of_week"] <= 6:
                raise ValueError("day_of_week must be 0-6")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.CUSTOM:
            if "rrule_string" not in v:
                raise ValueError("CUSTOM pattern requires rrule_string")
            if not isinstance(v["rrule_string"], str):
                raise ValueError("rrule_string must be a string")

        return v


class RecurringTaskService:
    """Service for managing recurring tasks and instance generation."""

    # Mapping for WEEKLY day of week to dateutil.rrule constants
    WEEKDAY_MAP = {
        0: MO,
        1: TU,
        2: WE,
        3: TH,
        4: FR,
        5: SA,
        6: SU,
    }

    def __init__(self, db: Session):
        """Initialize service with database session.

        Args:
            db: SQLModel database session

        Raises:
            ValueError: If db is None
        """
        if not db:
            raise ValueError("Database session required")
        self.db = db
        logger.info("RecurringTaskService initialized")

    async def create_recurring_task(
        self,
        data: RecurringTaskData,
        batch_size: int = 100,
    ) -> Dict[str, Any]:
        """Create a recurring task and generate initial instances.

        Args:
            data: RecurringTaskData with task details and recurrence pattern
            batch_size: Number of instances to generate per batch

        Returns:
            Dictionary with task_id, pattern, config, instances_count

        Raises:
            ValueError: If recurrence pattern invalid or config incomplete
            Exception: On database errors
        """
        try:
            logger.info(
                f"Creating recurring task: user_id={data.user_id}, "
                f"pattern={data.recurrence_pattern}, title={data.title}"
            )

            # Import here to avoid circular dependency
            from backend.src.models import Task  # noqa: F401

            # Validate pattern
            if data.recurrence_pattern not in RecurrencePattern:
                raise ValueError(f"Invalid recurrence pattern: {data.recurrence_pattern}")

            # Create parent task (non-recurring instance, but marked as recurring)
            parent_task = {
                "user_id": data.user_id,
                "title": data.title,
                "description": data.description,
                "due_at": data.due_at,
                "timezone": data.timezone,
                "recurrence_pattern": data.recurrence_pattern,
                "recurrence_config": data.recurrence_config,
                "recurrence_start_date": data.due_at.date(),
                "recurrence_end_date": data.recurrence_end_date,
                "priority": 1,
                "status": "pending",
                "completed": False,
            }

            # Generate instances for next 12 months (or until end_date)
            end_date = data.recurrence_end_date or (data.due_at.date() + timedelta(days=365))
            instances = await self._generate_instances(
                data.due_at.date(),
                end_date,
                data.recurrence_pattern,
                data.recurrence_config,
                data.due_at.time(),
                batch_size=batch_size,
            )

            logger.info(
                f"Generated {len(instances)} instances for recurring task: "
                f"start={data.due_at.date()}, end={end_date}"
            )

            return {
                "pattern": data.recurrence_pattern,
                "config": data.recurrence_config,
                "instances_count": len(instances),
                "date_range": {
                    "start": str(data.due_at.date()),
                    "end": str(end_date),
                },
            }

        except Exception as e:
            logger.error(
                f"Failed to create recurring task: user_id={data.user_id}, error={str(e)}"
            )
            raise

    async def handle_recurring_task_completion(
        self,
        task_id: int,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Generate the next occurrence when a recurring task instance is completed.

        Args:
            task_id: ID of the completed task instance
            user_id: User ID for isolation

        Returns:
            Dictionary with next_task_id, next_due_at, or None if no more occurrences

        Raises:
            ValueError: If task not found or user mismatch
            Exception: On database errors
        """
        try:
            logger.info(f"Handling completion of task {task_id} for user {user_id}")

            # Query task to check if it has a parent (is instance) or is a parent
            # This is pseudocode - actual implementation depends on your ORM
            # task = self.db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()

            # if not task:
            #     raise ValueError(f"Task {task_id} not found for user {user_id}")

            # If this task is an instance (has parent_task_id), check if parent is still recurring
            # If parent task is still recurring and not ended, generate next instance
            # based on recurrence pattern

            # Placeholder for next instance generation logic
            logger.info(f"Task {task_id} completed, next instance would be generated here")
            return None

        except Exception as e:
            logger.error(
                f"Failed to handle task completion: task_id={task_id}, "
                f"user_id={user_id}, error={str(e)}"
            )
            raise

    def build_rrule_from_pattern(
        self,
        start_date: date,
        pattern: RecurrencePattern,
        config: Dict[str, Any],
        end_date: Optional[date] = None,
    ) -> rrule:
        """Convert recurrence pattern and config to dateutil.rrule object.

        Args:
            start_date: Starting date for recurrence (must be date, not datetime)
            pattern: RecurrencePattern enum value
            config: Pattern-specific configuration
            end_date: Optional end date for recurrence (must be date, not datetime)

        Returns:
            dateutil.rrule.rrule object

        Raises:
            ValueError: If pattern or config invalid
        """
        # Ensure end_date is a date, not datetime
        if end_date is not None and isinstance(end_date, datetime):
            end_date = end_date.date()
        try:
            logger.info(
                f"Building RRule: pattern={pattern}, start={start_date}, end={end_date}"
            )

            interval = config.get("interval", 1)

            if pattern == RecurrencePattern.DAILY:
                return rrule(
                    freq=DAILY,
                    interval=interval,
                    dtstart=datetime.combine(start_date, datetime.min.time()),
                    until=datetime.combine(end_date, datetime.max.time()) if end_date else None,
                )

            elif pattern == RecurrencePattern.WEEKLY:
                byweekday = [self.WEEKDAY_MAP[d] for d in config.get("days_of_week", [0])]
                return rrule(
                    freq=WEEKLY,
                    interval=interval,
                    byweekday=byweekday,
                    dtstart=datetime.combine(start_date, datetime.min.time()),
                    until=datetime.combine(end_date, datetime.max.time()) if end_date else None,
                )

            elif pattern == RecurrencePattern.MONTHLY_DATE:
                day_of_month = config.get("day_of_month", 1)
                return rrule(
                    freq=MONTHLY,
                    interval=interval,
                    bymonthday=day_of_month,
                    dtstart=datetime.combine(start_date, datetime.min.time()),
                    until=datetime.combine(end_date, datetime.max.time()) if end_date else None,
                )

            elif pattern == RecurrencePattern.MONTHLY_WEEKDAY:
                week_number = config.get("week_number", "last")
                day_of_week = config.get("day_of_week", 4)
                byweekday = self.WEEKDAY_MAP[day_of_week]

                # Convert week_number to bysetpos for rrule
                if week_number == "first":
                    bysetpos = 1
                elif week_number == "last":
                    bysetpos = -1
                else:
                    bysetpos = int(week_number)

                return rrule(
                    freq=MONTHLY,
                    interval=interval,
                    byweekday=byweekday,
                    bysetpos=bysetpos,
                    dtstart=datetime.combine(start_date, datetime.min.time()),
                    until=datetime.combine(end_date, datetime.max.time()) if end_date else None,
                )

            elif pattern == RecurrencePattern.CUSTOM:
                rrule_string = config.get("rrule_string", "")
                return rrulestr(
                    rrule_string,
                    dtstart=datetime.combine(start_date, datetime.min.time()),
                )

            else:
                raise ValueError(f"Unsupported pattern: {pattern}")

        except Exception as e:
            logger.error(
                f"Failed to build RRule: pattern={pattern}, "
                f"start={start_date}, error={str(e)}"
            )
            raise

    async def _generate_instances(
        self,
        start_date: date,
        end_date: date,
        pattern: RecurrencePattern,
        config: Dict[str, Any],
        time_of_day: Any,
        batch_size: int = 100,
    ) -> List[Dict[str, Any]]:
        """Generate list of occurrence dates based on pattern.

        Args:
            start_date: First occurrence date
            end_date: Last possible occurrence date
            pattern: RecurrencePattern
            config: Pattern configuration
            time_of_day: Time portion for occurrences
            batch_size: Batch size for processing

        Returns:
            List of generated occurrence dates

        Raises:
            ValueError: If pattern or config invalid
        """
        try:
            rule = self.build_rrule_from_pattern(start_date, pattern, config, end_date)

            # Generate all occurrences between dates
            occurrences = rule.between(
                datetime.combine(start_date, datetime.min.time()),
                datetime.combine(end_date, datetime.max.time()),
            )

            logger.info(
                f"Generated {len(occurrences)} occurrences for pattern={pattern}, "
                f"start={start_date}, end={end_date}"
            )

            return [{"date": dt.date(), "datetime": dt} for dt in occurrences]

        except Exception as e:
            logger.error(
                f"Failed to generate instances: pattern={pattern}, "
                f"start={start_date}, end={end_date}, error={str(e)}"
            )
            raise

    async def get_recurring_instances(
        self,
        parent_task_id: int,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Get all instances of a recurring task.

        Args:
            parent_task_id: ID of parent recurring task
            user_id: User ID for isolation
            limit: Maximum results to return
            offset: Pagination offset

        Returns:
            Dictionary with instances list and pagination info

        Raises:
            ValueError: If task not found or user mismatch
        """
        try:
            logger.info(
                f"Fetching instances for parent_task_id={parent_task_id}, "
                f"user_id={user_id}, limit={limit}, offset={offset}"
            )

            # Placeholder - actual implementation depends on ORM
            # total = self.db.query(RecurrenceInstance).filter(
            #     RecurrenceInstance.parent_task_id == parent_task_id,
            #     RecurrenceInstance.user_id == user_id
            # ).count()

            return {
                "parent_task_id": parent_task_id,
                "instances": [],
                "total": 0,
                "pagination": {
                    "limit": limit,
                    "offset": offset,
                    "total": 0,
                },
            }

        except Exception as e:
            logger.error(
                f"Failed to get instances: parent_task_id={parent_task_id}, "
                f"user_id={user_id}, error={str(e)}"
            )
            raise

    async def cancel_future_occurrences(
        self,
        parent_task_id: int,
        user_id: str,
        after_date: date,
    ) -> int:
        """Delete all future occurrences after a given date.

        Args:
            parent_task_id: ID of parent recurring task
            user_id: User ID for isolation
            after_date: Delete occurrences after this date

        Returns:
            Number of occurrences deleted

        Raises:
            ValueError: If task not found or user mismatch
        """
        try:
            logger.info(
                f"Canceling future occurrences: parent_task_id={parent_task_id}, "
                f"user_id={user_id}, after_date={after_date}"
            )

            # Placeholder - actual implementation depends on ORM
            # deleted = self.db.query(RecurrenceInstance).filter(
            #     RecurrenceInstance.parent_task_id == parent_task_id,
            #     RecurrenceInstance.user_id == user_id,
            #     RecurrenceInstance.instance_date > after_date
            # ).delete()

            logger.info(f"Deleted 0 future occurrences after {after_date}")
            return 0

        except Exception as e:
            logger.error(
                f"Failed to cancel future occurrences: parent_task_id={parent_task_id}, "
                f"user_id={user_id}, error={str(e)}"
            )
            raise
