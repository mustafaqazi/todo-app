"""Pydantic models for recurring task API endpoints."""

from pydantic import BaseModel, Field, validator
from datetime import datetime, date
from typing import Optional, Dict, Any
from enum import Enum


class RecurrencePattern(str, Enum):
    """Supported recurrence patterns."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY_DATE = "monthly_date"
    MONTHLY_WEEKDAY = "monthly_weekday"
    CUSTOM = "custom"


class RecurringTaskCreate(BaseModel):
    """Schema for creating a recurring task."""

    title: str = Field(..., min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, max_length=2000, description="Task description")
    due_at: datetime = Field(..., description="Due date/time for first instance")
    timezone: str = Field(default="UTC", description="Timezone for recurrence calculation")
    recurrence_pattern: RecurrencePattern = Field(..., description="Type of recurrence")
    recurrence_config: Dict[str, Any] = Field(
        ...,
        description="Pattern-specific config (e.g., {interval: 1, days_of_week: [0,2,4]})"
    )
    recurrence_end_date: Optional[date] = Field(None, description="Optional end date for recurrence")

    @validator("recurrence_config")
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
                raise ValueError("WEEKLY requires days_of_week (e.g., [0,2,4] for Mon/Wed/Fri)")
            if not isinstance(v["days_of_week"], list) or len(v["days_of_week"]) == 0:
                raise ValueError("days_of_week must be non-empty list (0=Mon, 6=Sun)")
            if any(d not in range(7) for d in v["days_of_week"]):
                raise ValueError("days_of_week values must be 0-6")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.MONTHLY_DATE:
            if "day_of_month" not in v:
                raise ValueError("MONTHLY_DATE requires day_of_month (1-31)")
            if not 1 <= v["day_of_month"] <= 31:
                raise ValueError("day_of_month must be 1-31")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.MONTHLY_WEEKDAY:
            if "week_number" not in v or "day_of_week" not in v:
                raise ValueError("MONTHLY_WEEKDAY requires week_number and day_of_week")
            if v["week_number"] not in ["first", "last", 1, 2, 3, 4, -1]:
                raise ValueError("week_number must be 'first', 'last', or 1-4")
            if not 0 <= v["day_of_week"] <= 6:
                raise ValueError("day_of_week must be 0-6")
            if "interval" not in v:
                v["interval"] = 1

        elif pattern == RecurrencePattern.CUSTOM:
            if "rrule_string" not in v:
                raise ValueError("CUSTOM requires rrule_string (RFC 5545 format)")

        return v

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Weekly team meeting",
                "description": "Recurring Monday, Wednesday, Friday meetings",
                "due_at": "2026-02-09T10:00:00Z",
                "timezone": "America/New_York",
                "recurrence_pattern": "weekly",
                "recurrence_config": {
                    "interval": 1,
                    "days_of_week": [0, 2, 4]
                },
                "recurrence_end_date": "2026-12-31"
            }
        }


class RecurringTaskUpdate(BaseModel):
    """Schema for updating a recurring task's recurrence rule."""

    recurrence_pattern: Optional[RecurrencePattern] = None
    recurrence_config: Optional[Dict[str, Any]] = None
    recurrence_end_date: Optional[date] = None

    class Config:
        json_schema_extra = {
            "example": {
                "recurrence_pattern": "weekly",
                "recurrence_config": {
                    "interval": 2,
                    "days_of_week": [0, 3]
                }
            }
        }


class RecurrenceInstanceResponse(BaseModel):
    """Schema for a single recurrence instance."""

    id: int = Field(..., description="Instance/task ID")
    title: str = Field(..., description="Task title")
    due_at: datetime = Field(..., description="Due date/time for this instance")
    completed: bool = Field(..., description="Whether this instance is completed")
    occurrence_date: Optional[date] = Field(None, description="Date of this occurrence")

    class Config:
        from_attributes = True


class RecurrenceResponse(BaseModel):
    """Schema for recurring task response with instances."""

    id: int = Field(..., description="Task ID")
    user_id: str = Field(..., description="Owner user ID")
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    recurrence_pattern: str = Field(..., description="Type of recurrence")
    recurrence_config: Dict[str, Any] = Field(..., description="Recurrence configuration")
    recurrence_end_date: Optional[date] = Field(None, description="End date for recurrence")
    next_occurrence: Optional[datetime] = Field(None, description="Next scheduled occurrence")
    total_instances: int = Field(default=0, description="Total number of instances created")
    created_at: datetime = Field(..., description="When this recurrence was created")
    updated_at: datetime = Field(..., description="When this recurrence was last updated")

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 42,
                "user_id": "user-123",
                "title": "Weekly team meeting",
                "description": "Team sync every Monday, Wednesday, Friday",
                "recurrence_pattern": "weekly",
                "recurrence_config": {"interval": 1, "days_of_week": [0, 2, 4]},
                "recurrence_end_date": "2026-12-31",
                "next_occurrence": "2026-02-09T10:00:00Z",
                "total_instances": 15,
                "created_at": "2026-02-01T08:00:00Z",
                "updated_at": "2026-02-01T08:00:00Z"
            }
        }
