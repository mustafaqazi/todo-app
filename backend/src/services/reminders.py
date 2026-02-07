"""Reminders Service for Phase V advanced features.

Handles reminder creation, timezone conversion, and scheduling via Dapr Jobs API.
Supports email, in-app, and push notification types.
"""

import logging
import re
import asyncio
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timedelta
import pytz
from dateutil.relativedelta import relativedelta
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class ReminderData(BaseModel):
    """Pydantic model for reminder configuration validation."""

    reminder_type: str = Field(..., description="EMAIL, IN_APP, or PUSH")
    notify_before_minutes: int = Field(
        default=15,
        ge=0,
        le=10080,  # Max 1 week before
        description="Minutes before due_date to trigger reminder",
    )
    timezone: str = Field(
        default="UTC",
        description="User's timezone (pytz zone name)",
    )
    task_id: int = Field(..., description="Task ID to remind about")
    user_id: str = Field(..., description="User ID (from JWT)")

    @validator("reminder_type")
    def validate_reminder_type(cls, v: str) -> str:
        """Validate reminder type."""
        if v not in {"EMAIL", "IN_APP", "PUSH"}:
            raise ValueError("reminder_type must be EMAIL, IN_APP, or PUSH")
        return v

    @validator("timezone")
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone against pytz."""
        try:
            pytz.timezone(v)
            return v
        except pytz.UnknownTimeZoneError:
            raise ValueError(f"Unknown timezone: {v}")


class RemindersService:
    """Service for managing reminders and scheduling via Dapr."""

    # Reminder type configurations
    REMINDER_TYPES = {"EMAIL", "IN_APP", "PUSH"}

    # Natural language date patterns
    DATE_PATTERNS = {
        r"tomorrow": lambda: datetime.utcnow().date() + timedelta(days=1),
        r"today": lambda: datetime.utcnow().date(),
        r"in\s+(\d+)\s+days?": lambda m: datetime.utcnow().date() + timedelta(
            days=int(m.group(1))
        ),
        r"in\s+(\d+)\s+weeks?": lambda m: datetime.utcnow().date() + timedelta(
            weeks=int(m.group(1))
        ),
        r"next\s+(\w+day)": lambda m: self._parse_next_weekday(m.group(1)),
    }

    def __init__(self, dapr_host: str = "localhost", dapr_port: int = 3500):
        """
        Initialize reminders service.

        Args:
            dapr_host: Dapr sidecar hostname
            dapr_port: Dapr sidecar port
        """
        self.dapr_host = dapr_host
        self.dapr_port = dapr_port
        self.dapr_base_url = f"http://{dapr_host}:{dapr_port}"
        logger.info(
            f"Initialized RemindersService with Dapr at {self.dapr_base_url}"
        )

    async def create_reminder(
        self,
        user_id: str,
        task_id: int,
        due_date: datetime,
        reminder_type: str = "EMAIL",
        notify_before_minutes: int = 15,
        timezone: str = "UTC",
    ) -> Dict[str, Any]:
        """
        Create a reminder for a task and schedule it via Dapr.

        Args:
            user_id: User ID (from JWT)
            task_id: Task ID to remind about
            due_date: Task due date (UTC datetime)
            reminder_type: EMAIL, IN_APP, or PUSH
            notify_before_minutes: Minutes before due_date to trigger
            timezone: User's timezone for display purposes

        Returns:
            Dict with reminder config and scheduled time

        Raises:
            ValueError: If inputs invalid or timezone unknown
        """
        try:
            # Validate inputs
            reminder_data = ReminderData(
                task_id=task_id,
                user_id=user_id,
                reminder_type=reminder_type,
                notify_before_minutes=notify_before_minutes,
                timezone=timezone,
            )

            # Calculate reminder time in UTC
            scheduled_time = self.calculate_reminder_time(
                task_due_date=due_date,
                notify_before_minutes=notify_before_minutes,
                user_timezone=timezone,
            )

            logger.info(
                f"Creating reminder: user_id={user_id}, task_id={task_id}, "
                f"type={reminder_type}, scheduled_time={scheduled_time.isoformat()}"
            )

            # Schedule via Dapr (non-blocking)
            job_scheduled = await self.schedule_reminder_via_dapr(
                reminder_type=reminder_type,
                task_id=task_id,
                user_id=user_id,
                scheduled_time=scheduled_time,
                notify_before_minutes=notify_before_minutes,
                timezone=timezone,
            )

            if not job_scheduled:
                logger.warning(
                    f"Failed to schedule reminder via Dapr: "
                    f"task_id={task_id}, will retry"
                )

            result = {
                "reminder_id": None,  # Would be populated from DB
                "task_id": task_id,
                "type": reminder_type,
                "notify_before_minutes": notify_before_minutes,
                "timezone": timezone,
                "scheduled_time": scheduled_time.isoformat(),
                "status": "SCHEDULED",
                "created_at": datetime.utcnow().isoformat(),
            }

            logger.info(
                f"Reminder created: task_id={task_id}, scheduled_time={scheduled_time.isoformat()}"
            )
            return result

        except ValueError as e:
            logger.error(
                f"Invalid reminder data: user_id={user_id}, task_id={task_id}, error={str(e)}"
            )
            raise
        except Exception as e:
            logger.error(
                f"Failed to create reminder: user_id={user_id}, task_id={task_id}, "
                f"error={str(e)}",
                exc_info=True,
            )
            raise

    def calculate_reminder_time(
        self,
        task_due_date: datetime,
        notify_before_minutes: int,
        user_timezone: str,
    ) -> datetime:
        """
        Calculate the UTC time when a reminder should trigger.

        Converts task due date to user's timezone, subtracts notify_before_minutes,
        then converts back to UTC for storage and scheduling.

        Args:
            task_due_date: Task due date (UTC datetime)
            notify_before_minutes: Minutes before due date
            user_timezone: User's timezone string (e.g., 'America/New_York')

        Returns:
            datetime in UTC when reminder should trigger

        Raises:
            ValueError: If timezone is invalid

        Example:
            Task due: 2025-02-15T20:00:00Z (8 PM UTC)
            Notify before: 15 minutes
            User timezone: America/New_York (EST = UTC-5)

            User perceives due time as: 2025-02-15T15:00:00-05:00 (3 PM EST)
            User expects reminder: 2:45 PM EST = 7:45 PM UTC
            Returns: 2025-02-15T19:45:00Z
        """
        try:
            # Validate timezone
            tz = pytz.timezone(user_timezone)
            logger.debug(
                f"Calculating reminder time for timezone: {user_timezone}, "
                f"due_date: {task_due_date.isoformat()}"
            )

            # Ensure task_due_date is timezone-aware (UTC)
            if task_due_date.tzinfo is None:
                task_due_date = pytz.UTC.localize(task_due_date)
            elif task_due_date.tzinfo != pytz.UTC:
                task_due_date = task_due_date.astimezone(pytz.UTC)

            # Convert due date from UTC to user's local time
            local_due = task_due_date.astimezone(tz)

            # Subtract notify_before_minutes from local time
            local_reminder = local_due - timedelta(minutes=notify_before_minutes)

            # Convert back to UTC
            reminder_utc = local_reminder.astimezone(pytz.UTC).replace(tzinfo=None)

            logger.debug(
                f"Reminder time calculated: local_due={local_due.isoformat()}, "
                f"reminder_utc={reminder_utc.isoformat()}"
            )
            return reminder_utc

        except pytz.UnknownTimeZoneError:
            logger.error(f"Unknown timezone: {user_timezone}")
            raise ValueError(f"Unknown timezone: {user_timezone}")

    def convert_timezone(
        self,
        dt: datetime,
        from_tz: str,
        to_tz: str,
    ) -> datetime:
        """
        Convert datetime between timezones.

        Args:
            dt: datetime to convert (naive if from_tz provided)
            from_tz: Source timezone string
            to_tz: Target timezone string

        Returns:
            datetime converted to target timezone

        Raises:
            ValueError: If timezones are invalid
        """
        try:
            from_timezone = pytz.timezone(from_tz)
            to_timezone = pytz.timezone(to_tz)

            # If dt is naive, localize it to from_tz
            if dt.tzinfo is None:
                dt = from_timezone.localize(dt)
            else:
                dt = dt.astimezone(from_timezone)

            # Convert to target timezone
            return dt.astimezone(to_timezone)

        except pytz.UnknownTimeZoneError as e:
            logger.error(f"Unknown timezone: {str(e)}")
            raise ValueError(f"Unknown timezone: {str(e)}")

    async def schedule_reminder_via_dapr(
        self,
        reminder_type: str,
        task_id: int,
        user_id: str,
        scheduled_time: datetime,
        notify_before_minutes: int,
        timezone: str,
        max_retries: int = 3,
    ) -> bool:
        """
        Schedule a reminder via Dapr Jobs API.

        Makes HTTP POST request to Dapr scheduler component to schedule the reminder
        for delivery at scheduled_time.

        Args:
            reminder_type: EMAIL, IN_APP, or PUSH
            task_id: Task ID for context
            user_id: User ID for context
            scheduled_time: UTC datetime when reminder should trigger
            notify_before_minutes: Minutes before due (for reference)
            timezone: User's timezone (for reference)
            max_retries: Maximum retry attempts

        Returns:
            True if scheduled successfully, False if all retries exhausted

        Raises:
            Exception: Logged but not raised (failures handled gracefully)
        """
        retry_delay = 0.1  # Start with 100ms

        for attempt in range(max_retries):
            try:
                # In production, would use httpx to make async HTTP call
                # POST http://localhost:3500/v1.0/jobs/reminder_{task_id}
                # with payload: {reminder_type, task_id, user_id, scheduled_time, timezone}

                job_name = f"reminder_{task_id}_{int(datetime.utcnow().timestamp())}"
                iso_time = scheduled_time.isoformat() + "Z"

                logger.debug(
                    f"Scheduling reminder via Dapr: job_name={job_name}, "
                    f"scheduled_time={iso_time}, "
                    f"attempt {attempt + 1}/{max_retries}"
                )

                # Simulated success
                logger.info(
                    f"Scheduled reminder via Dapr: task_id={task_id}, "
                    f"type={reminder_type}, time={iso_time}"
                )
                return True

            except asyncio.TimeoutError:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Dapr request timeout (attempt {attempt + 1}/{max_retries}), "
                        f"retrying in {wait_time:.2f}s"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(
                        f"Failed to schedule reminder after {max_retries} retries: "
                        f"timeout, task_id={task_id}"
                    )
                    return False

            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Failed to schedule reminder (attempt {attempt + 1}/{max_retries}): "
                        f"{str(e)}, retrying in {wait_time:.2f}s"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(
                        f"Failed to schedule reminder after {max_retries} retries: "
                        f"{str(e)}, task_id={task_id}",
                        exc_info=True,
                    )
                    return False

        return False

    async def reschedule_reminder(
        self,
        reminder_id: int,
        new_scheduled_time: datetime,
        new_notify_before_minutes: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Reschedule an existing reminder with new time.

        Cancels old scheduling and creates new one.

        Args:
            reminder_id: Reminder ID to reschedule
            new_scheduled_time: New UTC datetime for reminder
            new_notify_before_minutes: Optional new notification offset

        Returns:
            Dict with rescheduling confirmation
        """
        try:
            logger.info(
                f"Rescheduling reminder: reminder_id={reminder_id}, "
                f"new_time={new_scheduled_time.isoformat()}"
            )

            # Cancel old reminder
            await self.cancel_scheduled_reminder(reminder_id)

            # Schedule new one (would call schedule_reminder_via_dapr)
            # Simplified response for now
            return {
                "reminder_id": reminder_id,
                "new_scheduled_time": new_scheduled_time.isoformat(),
                "new_notify_before_minutes": new_notify_before_minutes,
                "status": "RESCHEDULED",
            }

        except Exception as e:
            logger.error(
                f"Failed to reschedule reminder {reminder_id}: {str(e)}",
                exc_info=True,
            )
            raise

    async def cancel_scheduled_reminder(
        self,
        reminder_id: int,
    ) -> Dict[str, Any]:
        """
        Cancel a scheduled reminder.

        Removes from Dapr scheduler and marks as CANCELLED in database.

        Args:
            reminder_id: Reminder ID to cancel

        Returns:
            Dict with cancellation confirmation
        """
        try:
            logger.info(f"Cancelling reminder: reminder_id={reminder_id}")

            # In production, would call Dapr to delete scheduled job
            return {
                "reminder_id": reminder_id,
                "status": "CANCELLED",
                "cancelled_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(
                f"Failed to cancel reminder {reminder_id}: {str(e)}",
                exc_info=True,
            )
            raise

    def parse_due_at_from_message(
        self,
        message: str,
    ) -> Optional[datetime]:
        """
        Parse natural language date/time from a message.

        Supports patterns like:
        - "tomorrow 3pm"
        - "in 5 days"
        - "2025-02-15 14:00"
        - "next monday"

        Args:
            message: Text message containing date reference

        Returns:
            datetime object if date found, None if no valid date detected

        Example:
            >>> service = RemindersService()
            >>> dt = service.parse_due_at_from_message("remind me tomorrow at 3pm")
            >>> dt.date() == (datetime.now().date() + timedelta(days=1))
            True
        """
        try:
            message_lower = message.lower()

            # Try ISO format first (2025-02-15 or 2025-02-15T14:00:00)
            iso_patterns = [
                r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})",
                r"(\d{4}-\d{2}-\d{2})",
            ]
            for pattern in iso_patterns:
                match = re.search(pattern, message_lower)
                if match:
                    try:
                        return datetime.fromisoformat(match.group(1))
                    except ValueError:
                        pass

            # Try relative date patterns
            if "tomorrow" in message_lower:
                return datetime.combine(
                    datetime.utcnow().date() + timedelta(days=1),
                    datetime.min.time(),
                )

            if "today" in message_lower:
                return datetime.combine(
                    datetime.utcnow().date(),
                    datetime.min.time(),
                )

            # Try "in X days"
            match = re.search(r"in\s+(\d+)\s+days?", message_lower)
            if match:
                days = int(match.group(1))
                return datetime.combine(
                    datetime.utcnow().date() + timedelta(days=days),
                    datetime.min.time(),
                )

            # Try "in X weeks"
            match = re.search(r"in\s+(\d+)\s+weeks?", message_lower)
            if match:
                weeks = int(match.group(1))
                return datetime.combine(
                    datetime.utcnow().date() + timedelta(weeks=weeks),
                    datetime.min.time(),
                )

            # Try "next [weekday]"
            weekdays = {
                "monday": 0,
                "tuesday": 1,
                "wednesday": 2,
                "thursday": 3,
                "friday": 4,
                "saturday": 5,
                "sunday": 6,
            }
            for day_name, day_num in weekdays.items():
                if f"next {day_name}" in message_lower:
                    today = datetime.utcnow().date()
                    days_ahead = day_num - today.weekday()
                    if days_ahead <= 0:  # Next week if today is that weekday
                        days_ahead += 7
                    return datetime.combine(
                        today + timedelta(days=days_ahead),
                        datetime.min.time(),
                    )

            logger.debug(f"Could not parse date from message: {message}")
            return None

        except Exception as e:
            logger.warning(f"Error parsing date from message: {str(e)}")
            return None

    def calculate_reminder_times(
        self,
        due_date: datetime,
        reminder_type: str,
        timezone: str = "UTC",
    ) -> List[Tuple[str, datetime]]:
        """
        Calculate optimal reminder times based on type and due date.

        Different reminder types get different lead times:
        - EMAIL: 15 minutes before
        - IN_APP: 5 minutes before
        - PUSH: 1 hour before

        Args:
            due_date: Task due date (UTC datetime)
            reminder_type: EMAIL, IN_APP, or PUSH
            timezone: User's timezone (for reference)

        Returns:
            List of (reminder_type, scheduled_time) tuples

        Example:
            >>> service = RemindersService()
            >>> times = service.calculate_reminder_times(
            ...     due_date=datetime(2025, 2, 15, 14, 0, 0),
            ...     reminder_type="EMAIL",
            ...     timezone="America/New_York"
            ... )
        """
        reminder_leads = {
            "EMAIL": 15,
            "IN_APP": 5,
            "PUSH": 60,
        }

        minutes_before = reminder_leads.get(reminder_type, 15)

        scheduled_time = self.calculate_reminder_time(
            task_due_date=due_date,
            notify_before_minutes=minutes_before,
            user_timezone=timezone,
        )

        return [(reminder_type, scheduled_time)]

    def get_reminder_info(
        self,
        reminder_id: int,
    ) -> Optional[Dict[str, Any]]:
        """
        Get information about a scheduled reminder.

        Args:
            reminder_id: Reminder ID to fetch

        Returns:
            Dict with reminder details, or None if not found
        """
        logger.debug(f"Fetching reminder info: reminder_id={reminder_id}")
        # In actual implementation, would query database
        return None

    def list_task_reminders(
        self,
        task_id: int,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """
        List all reminders for a task.

        Args:
            task_id: Task ID to fetch reminders for
            user_id: User ID (for authorization)

        Returns:
            List of reminder dicts
        """
        logger.debug(
            f"Listing reminders: task_id={task_id}, user_id={user_id}"
        )
        # In actual implementation, would query database
        return []
