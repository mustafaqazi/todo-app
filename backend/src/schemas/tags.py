"""Pydantic models for tags and priority API endpoints."""

from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
import re


class TagCreate(BaseModel):
    """Schema for creating a tag."""

    name: str = Field(..., min_length=1, max_length=50, description="Tag name")
    color: Optional[str] = Field(
        default="#808080",
        description="Hex color code for tag (e.g., #FF5733)"
    )

    @validator("color")
    def validate_color(cls, v: Optional[str]) -> str:
        """Validate hex color code format."""
        if v is None:
            return "#808080"
        if not re.match(r"^#[0-9a-fA-F]{6}$", v):
            raise ValueError("Color must be valid hex code (e.g., #FF5733)")
        return v.upper()

    class Config:
        json_schema_extra = {
            "example": {
                "name": "urgent",
                "color": "#FF5733"
            }
        }


class TagResponse(BaseModel):
    """Schema for tag response."""

    id: int = Field(..., description="Tag ID")
    user_id: str = Field(..., description="Owner user ID")
    name: str = Field(..., description="Tag name")
    color: str = Field(..., description="Hex color code")
    usage_count: Optional[int] = Field(None, description="Number of tasks with this tag")
    created_at: datetime = Field(..., description="When tag was created")
    updated_at: datetime = Field(..., description="When tag was last updated")

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": "user-123",
                "name": "urgent",
                "color": "#FF5733",
                "usage_count": 5,
                "created_at": "2026-02-01T08:00:00Z",
                "updated_at": "2026-02-01T08:00:00Z"
            }
        }


class PriorityRequest(BaseModel):
    """Schema for priority update request."""

    priority: int = Field(
        ...,
        ge=1,
        le=4,
        description="Priority level (1=low, 2=medium, 3=high, 4=critical)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "priority": 3
            }
        }


class PriorityResponse(BaseModel):
    """Schema for priority response."""

    task_id: int = Field(..., description="Task ID")
    priority: int = Field(..., description="Priority level (1-4)")
    updated_at: datetime = Field(..., description="When priority was updated")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": 42,
                "priority": 3,
                "updated_at": "2026-02-01T08:00:00Z"
            }
        }


class TagAssignmentRequest(BaseModel):
    """Schema for assigning tags to a task."""

    tag_ids: list[int] = Field(
        ...,
        min_items=1,
        description="List of tag IDs to assign"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "tag_ids": [1, 3, 5]
            }
        }


class TagAssignmentResponse(BaseModel):
    """Schema for tag assignment response."""

    task_id: int = Field(..., description="Task ID")
    tags: list[TagResponse] = Field(..., description="Assigned tags")
    assigned_count: int = Field(..., description="Number of tags assigned")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": 42,
                "tags": [
                    {
                        "id": 1,
                        "user_id": "user-123",
                        "name": "urgent",
                        "color": "#FF5733",
                        "usage_count": 5,
                        "created_at": "2026-02-01T08:00:00Z",
                        "updated_at": "2026-02-01T08:00:00Z"
                    }
                ],
                "assigned_count": 1
            }
        }
