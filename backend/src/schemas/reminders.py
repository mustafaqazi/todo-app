"""Pydantic models for reminder API endpoints."""

from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
from enum import Enum
import pytz


class ReminderType(str, Enum):
    """Types of reminders supported."""
    EMAIL = "email"
    PUSH = "push"
    IN_APP = "in_app"


class ReminderCreate(BaseModel):
    """Schema for creating a reminder."""

    type: ReminderType = Field(..., description="Type of reminder (email, push, in_app)")
    notify_before_minutes: int = Field(
        ...,
        ge=0,
        le=10080,
        description="Minutes before due time to send reminder (0-10080)"
    )
    timezone: str = Field(
        default="UTC",
        description="Timezone for reminder calculation (pytz zone)"
    )

    @validator("timezone")
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone is a valid pytz zone."""
        try:
            pytz.timezone(v)
        except pytz.exceptions.UnknownTimeZoneError:
            raise ValueError(f"Invalid timezone: {v}. Use valid pytz zone (e.g., 'America/New_York')")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "type": "email",
                "notify_before_minutes": 30,
                "timezone": "America/New_York"
            }
        }


class ReminderUpdate(BaseModel):
    """Schema for updating a reminder."""

    type: Optional[ReminderType] = None
    notify_before_minutes: Optional[int] = Field(
        None,
        ge=0,
        le=10080,
        description="Minutes before due time (0-10080)"
    )
    timezone: Optional[str] = None

    @validator("timezone")
    def validate_timezone(cls, v: Optional[str]) -> Optional[str]:
        """Validate timezone if provided."""
        if v is None:
            return None
        try:
            pytz.timezone(v)
        except pytz.exceptions.UnknownTimeZoneError:
            raise ValueError(f"Invalid timezone: {v}. Use valid pytz zone")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "type": "push",
                "notify_before_minutes": 15,
                "timezone": "UTC"
            }
        }


class ReminderResponse(BaseModel):
    """Schema for reminder response."""

    id: int = Field(..., description="Reminder ID")
    user_id: str = Field(..., description="Owner user ID")
    task_id: int = Field(..., description="Associated task ID")
    type: str = Field(..., description="Type of reminder")
    notify_before_minutes: int = Field(..., description="Minutes before due time")
    timezone: str = Field(..., description="Timezone used for calculation")
    scheduled_for: Optional[datetime] = Field(None, description="When reminder is scheduled to fire")
    created_at: datetime = Field(..., description="When reminder was created")
    updated_at: datetime = Field(..., description="When reminder was last updated")

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": "user-123",
                "task_id": 42,
                "type": "email",
                "notify_before_minutes": 30,
                "timezone": "America/New_York",
                "scheduled_for": "2026-02-09T09:30:00Z",
                "created_at": "2026-02-01T08:00:00Z",
                "updated_at": "2026-02-01T08:00:00Z"
            }
        }
