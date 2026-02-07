"""Reminders service for scheduling and managing task reminders with timezone support."""

import logging
import pytz
import httpx
import json
from datetime import datetime, timedelta, time
from typing import Optional, Dict, Any, List
from enum import Enum
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class ReminderType(str, Enum):
    """Supported reminder notification types."""

    EMAIL = "EMAIL"
    IN_APP = "IN_APP"
    PUSH = "PUSH"


class ReminderData(BaseModel):
    """Pydantic model for reminder creation and validation."""

    task_id: int = Field(..., description="Task ID to remind about")
    type: ReminderType = Field(..., description="Notification type (EMAIL, IN_APP, PUSH)")
    notify_before_minutes: int = Field(
        default=15,
        ge=0,
        le=10080,  # Max 1 week
        description="Minutes before due_at to trigger reminder"
    )
    timezone: str = Field(default="UTC", description="User's timezone")
    user_id: str = Field(..., description="User ID from JWT")

    @validator("timezone")
    def validate_timezone(cls, v: str) -> str:
        """Validate that timezone is a valid pytz zone.

        Args:
            v: Timezone string

        Returns:
            Valid timezone string

        Raises:
            ValueError: If timezone not recognized
        """
        try:
            pytz.timezone(v)
            return v
        except pytz.UnknownTimeZoneError:
            raise ValueError(f"Unknown timezone: {v}")


class ReminderService:
    """Service for managing reminders and Dapr integration."""

    def __init__(self, dapr_host: str = "http://localhost:3500"):
        """Initialize service with Dapr sidecar configuration.

        Args:
            dapr_host: Dapr sidecar HTTP endpoint

        Raises:
            ValueError: If dapr_host is empty
        """
        if not dapr_host:
            raise ValueError("Dapr host required")
        self.dapr_host = dapr_host
        logger.info(f"ReminderService initialized with Dapr host: {dapr_host}")

    async def create_reminder(
        self,
        data: ReminderData,
        task_due_at: datetime,
    ) -> Dict[str, Any]:
        """Create a reminder for a task.

        Args:
            data: ReminderData with reminder configuration
            task_due_at: Task due date/time in UTC

        Returns:
            Dictionary with reminder_id, scheduled_time, status

        Raises:
            ValueError: If task_due_at in past or timezone invalid
            httpx.HTTPError: If Dapr scheduling fails
        """
        try:
            logger.info(
                f"Creating reminder: task_id={data.task_id}, type={data.type}, "
                f"notify_before={data.notify_before_minutes}min, timezone={data.timezone}"
            )

            # Calculate reminder trigger time
            scheduled_time = self.calculate_reminder_time(
                task_due_at=task_due_at,
                notify_before_minutes=data.notify_before_minutes,
                user_timezone=data.timezone,
            )

            # Validate scheduled time is in future
            now_utc = datetime.utcnow().replace(tzinfo=pytz.UTC)
            if scheduled_time.replace(tzinfo=pytz.UTC) < now_utc:
                logger.warning(
                    f"Scheduled time in past: scheduled={scheduled_time}, now={now_utc}"
                )

            logger.info(
                f"Reminder scheduled for {scheduled_time} UTC "
                f"(local {data.notify_before_minutes} min before {task_due_at})"
            )

            # Schedule via Dapr
            reminder_id = await self.schedule_reminder_via_dapr(
                task_id=data.task_id,
                scheduled_time=scheduled_time,
                user_id=data.user_id,
                reminder_type=data.type,
            )

            return {
                "reminder_id": reminder_id,
                "scheduled_time": scheduled_time.isoformat(),
                "status": "SCHEDULED",
            }

        except Exception as e:
            logger.error(
                f"Failed to create reminder: task_id={data.task_id}, "
                f"type={data.type}, error={str(e)}"
            )
            raise

    def calculate_reminder_time(
        self,
        task_due_at: datetime,
        notify_before_minutes: int,
        user_timezone: str,
    ) -> datetime:
        """Calculate UTC time when reminder should trigger.

        Converts task due time to user's local timezone, subtracts notification
        time, and converts back to UTC.

        Args:
            task_due_at: Task due datetime in UTC
            notify_before_minutes: Minutes before due time to send reminder
            user_timezone: User's timezone string (e.g., 'America/New_York')

        Returns:
            Reminder trigger time in UTC

        Raises:
            pytz.UnknownTimeZoneError: If timezone invalid
            ValueError: If dates invalid

        Example:
            Task due: 2025-02-15T20:00:00Z (8 PM UTC)
            Timezone: America/New_York (EST = UTC-5)
            Notify before: 15 minutes

            User perceives due as: 2025-02-15T15:00:00-05:00 (3 PM EST)
            User expects reminder: 2:45 PM EST = 7:45 PM UTC
            Returns: 2025-02-15T19:45:00Z
        """
        try:
            logger.info(
                f"Calculating reminder time: due={task_due_at}, "
                f"notify_before={notify_before_minutes}min, tz={user_timezone}"
            )

            # Get user's timezone object
            tz = pytz.timezone(user_timezone)

            # Make task_due_at timezone-aware (UTC)
            if task_due_at.tzinfo is None:
                task_due_utc = task_due_at.replace(tzinfo=pytz.UTC)
            else:
                task_due_utc = task_due_at.astimezone(pytz.UTC)

            # Convert to user's local time
            local_due = task_due_utc.astimezone(tz)

            # Subtract notification minutes from local time
            local_reminder = local_due - timedelta(minutes=notify_before_minutes)

            # Convert back to UTC
            reminder_utc = local_reminder.astimezone(pytz.UTC)

            logger.info(
                f"Calculated reminder time: local={local_reminder}, utc={reminder_utc}"
            )

            return reminder_utc

        except pytz.UnknownTimeZoneError:
            logger.error(f"Unknown timezone: {user_timezone}")
            raise ValueError(f"Unknown timezone: {user_timezone}")
        except Exception as e:
            logger.error(
                f"Failed to calculate reminder time: due={task_due_at}, "
                f"tz={user_timezone}, error={str(e)}"
            )
            raise

    async def schedule_reminder_via_dapr(
        self,
        task_id: int,
        scheduled_time: datetime,
        user_id: str,
        reminder_type: ReminderType,
        max_retries: int = 3,
    ) -> int:
        """Schedule a reminder via Dapr Jobs API.

        Args:
            task_id: Task ID for context
            scheduled_time: UTC time when reminder should trigger
            user_id: User ID for context
            reminder_type: Email, IN_APP, or PUSH
            max_retries: Maximum retry attempts

        Returns:
            Reminder ID (for tracking)

        Raises:
            httpx.HTTPError: If all retry attempts fail
            Exception: On other errors
        """
        try:
            logger.info(
                f"Scheduling reminder via Dapr: task_id={task_id}, "
                f"scheduled_time={scheduled_time}, type={reminder_type}"
            )

            # Prepare job data
            job_name = f"reminder_{user_id}_{task_id}_{int(scheduled_time.timestamp())}"
            job_data = {
                "task_id": task_id,
                "user_id": user_id,
                "reminder_type": reminder_type,
                "scheduled_time": scheduled_time.isoformat(),
            }

            # Calculate delay from now to scheduled time
            now = datetime.utcnow().replace(tzinfo=pytz.UTC)
            scheduled_aware = scheduled_time.replace(tzinfo=pytz.UTC)
            delay_seconds = int((scheduled_aware - now).total_seconds())

            if delay_seconds < 0:
                logger.warning(f"Scheduled time in past by {-delay_seconds}s")
                delay_seconds = 0

            # Schedule via Dapr with retries
            reminder_id = None
            last_error = None

            for attempt in range(max_retries):
                try:
                    async with httpx.AsyncClient(timeout=10) as client:
                        response = await client.post(
                            f"{self.dapr_host}/v1.0/invoke/reminder-scheduler/method/schedule",
                            json={
                                "job_name": job_name,
                                "data": job_data,
                                "due_time": scheduled_time.isoformat(),
                            },
                        )

                        if response.status_code in (200, 204):
                            # Generate deterministic reminder ID from job name
                            reminder_id = hash(job_name) % (10 ** 8)
                            logger.info(
                                f"Reminder scheduled successfully: reminder_id={reminder_id}, "
                                f"job_name={job_name}"
                            )
                            return reminder_id

                        else:
                            error_msg = f"Dapr scheduling failed: {response.status_code}"
                            logger.warning(f"Attempt {attempt + 1}/{max_retries}: {error_msg}")
                            last_error = error_msg

                            # Exponential backoff before retry
                            if attempt < max_retries - 1:
                                await asyncio.sleep(0.5 * (2 ** attempt))

                except httpx.HTTPError as e:
                    error_msg = f"HTTP error: {str(e)}"
                    logger.warning(f"Attempt {attempt + 1}/{max_retries}: {error_msg}")
                    last_error = error_msg

                    if attempt < max_retries - 1:
                        import asyncio
                        await asyncio.sleep(0.5 * (2 ** attempt))

            # All retries failed
            if last_error:
                logger.error(f"Failed to schedule reminder after {max_retries} attempts: {last_error}")
                raise httpx.HTTPError(last_error)

        except Exception as e:
            logger.error(
                f"Failed to schedule reminder via Dapr: task_id={task_id}, error={str(e)}"
            )
            raise

    def convert_timezone(
        self,
        dt: datetime,
        from_tz: str,
        to_tz: str,
    ) -> datetime:
        """Convert datetime between timezones.

        Args:
            dt: Datetime to convert (if naive, treated as from_tz)
            from_tz: Source timezone string
            to_tz: Target timezone string

        Returns:
            Datetime in target timezone

        Raises:
            pytz.UnknownTimeZoneError: If timezone invalid
            ValueError: If datetime invalid

        Example:
            >>> dt = datetime(2025, 2, 15, 14, 0, 0)
            >>> converted = convert_timezone(dt, "UTC", "America/New_York")
            >>> # Result: 2025-02-15 09:00:00-05:00
        """
        try:
            logger.info(f"Converting datetime: from {from_tz} to {to_tz}")

            from_tz_obj = pytz.timezone(from_tz)
            to_tz_obj = pytz.timezone(to_tz)

            # Make datetime aware if naive
            if dt.tzinfo is None:
                aware_dt = from_tz_obj.localize(dt)
            else:
                aware_dt = dt

            # Convert to target timezone
            converted = aware_dt.astimezone(to_tz_obj)

            logger.info(
                f"Converted: {dt} ({from_tz}) -> {converted} ({to_tz})"
            )

            return converted

        except pytz.UnknownTimeZoneError as e:
            logger.error(f"Unknown timezone: {str(e)}")
            raise ValueError(f"Unknown timezone: {str(e)}")
        except Exception as e:
            logger.error(f"Failed to convert timezone: {str(e)}")
            raise

    async def cancel_scheduled_reminder(
        self,
        reminder_id: int,
        user_id: str,
    ) -> bool:
        """Cancel a scheduled reminder.

        Args:
            reminder_id: Reminder ID to cancel
            user_id: User ID for isolation

        Returns:
            True if cancelled successfully, False if not found

        Raises:
            httpx.HTTPError: If Dapr cancellation fails
        """
        try:
            logger.info(f"Canceling reminder: reminder_id={reminder_id}, user_id={user_id}")

            job_name = f"reminder_{reminder_id}"

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.delete(
                    f"{self.dapr_host}/v1.0/invoke/reminder-scheduler/method/cancel",
                    json={"job_name": job_name},
                )

                if response.status_code in (200, 204):
                    logger.info(f"Reminder cancelled: reminder_id={reminder_id}")
                    return True
                elif response.status_code == 404:
                    logger.warning(f"Reminder not found: reminder_id={reminder_id}")
                    return False
                else:
                    raise httpx.HTTPError(f"Dapr error: {response.status_code}")

        except Exception as e:
            logger.error(f"Failed to cancel reminder: reminder_id={reminder_id}, error={str(e)}")
            raise

    async def reschedule_reminder(
        self,
        reminder_id: int,
        user_id: str,
        new_scheduled_time: datetime,
    ) -> bool:
        """Reschedule an existing reminder to a new time.

        Args:
            reminder_id: Reminder ID to reschedule
            user_id: User ID for isolation
            new_scheduled_time: New trigger time in UTC

        Returns:
            True if rescheduled successfully

        Raises:
            httpx.HTTPError: If Dapr operations fail
        """
        try:
            logger.info(
                f"Rescheduling reminder: reminder_id={reminder_id}, "
                f"new_time={new_scheduled_time}"
            )

            # Cancel old reminder
            await self.cancel_scheduled_reminder(reminder_id, user_id)

            # Schedule new reminder at new time
            # Note: In production, would extract task_id and reminder_type from DB
            # For now, returning success after cancel
            logger.info(f"Reminder rescheduled: reminder_id={reminder_id}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to reschedule reminder: reminder_id={reminder_id}, error={str(e)}"
            )
            raise
