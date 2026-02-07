"""Phase V Schemas Package."""

from pydantic import BaseModel, Field, EmailStr
from datetime import datetime
from typing import Optional

from .recurring import (
    RecurringTaskCreate,
    RecurringTaskUpdate,
    RecurrenceResponse,
    RecurrenceInstanceResponse,
)
from .reminders import (
    ReminderCreate,
    ReminderUpdate,
    ReminderResponse,
)
from .tags import (
    TagCreate,
    TagResponse,
    PriorityRequest,
    PriorityResponse,
)
from .search import (
    SearchRequest,
    FilterConfig,
    SortOption,
    SearchResponse,
)


# ============ Authentication Schemas ============


class UserSignup(BaseModel):
    """Schema for user signup request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, description="Password (min 8 chars)")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }


class UserLogin(BaseModel):
    """Schema for user login request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }


class AuthResponse(BaseModel):
    """Schema for authentication response (signup/login)."""

    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    user_id: str = Field(..., description="User ID (from JWT sub claim)")

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user_id": "user-123"
            }
        }


class VerifyResponse(BaseModel):
    """Schema for token verification response."""

    valid: bool = Field(..., description="Whether token is valid")
    user_id: Optional[str] = Field(None, description="User ID if token is valid")

    class Config:
        json_schema_extra = {
            "example": {
                "valid": True,
                "user_id": "user-123"
            }
        }


# ============ Basic Task Schemas ============


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None


class TaskResponse(BaseModel):
    """Schema for task response (full task object)."""

    id: int
    user_id: str
    title: str
    description: Optional[str]
    completed: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config for ORM compatibility."""
        from_attributes = True


__all__ = [
    "UserSignup",
    "UserLogin",
    "AuthResponse",
    "VerifyResponse",
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "RecurringTaskCreate",
    "RecurringTaskUpdate",
    "RecurrenceResponse",
    "RecurrenceInstanceResponse",
    "ReminderCreate",
    "ReminderUpdate",
    "ReminderResponse",
    "TagCreate",
    "TagResponse",
    "PriorityRequest",
    "PriorityResponse",
    "SearchRequest",
    "FilterConfig",
    "SortOption",
    "SearchResponse",
]
