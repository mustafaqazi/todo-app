"""Pydantic models for search and filter API."""

from pydantic import BaseModel, Field, validator
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class SortOption(str, Enum):
    """Sort field options."""
    DUE_DATE = "due_date"
    PRIORITY = "priority"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    TITLE = "title"


class SortOrder(str, Enum):
    """Sort order."""
    ASC = "asc"
    DESC = "desc"


class FilterConfig(BaseModel):
    """Configuration for filtering tasks."""

    status: Optional[str] = Field(
        None,
        description="Filter by status (pending, completed, all)"
    )
    priority: Optional[int] = Field(
        None,
        ge=1,
        le=4,
        description="Filter by priority level (1-4)"
    )
    tags: Optional[List[int]] = Field(
        None,
        description="Filter by tag IDs (OR logic - matches any tag)"
    )
    due_date_from: Optional[date] = Field(
        None,
        description="Filter tasks due on or after this date"
    )
    due_date_to: Optional[date] = Field(
        None,
        description="Filter tasks due on or before this date"
    )

    @validator("status")
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """Validate status value."""
        if v is not None and v not in ["pending", "completed", "all"]:
            raise ValueError("Status must be 'pending', 'completed', or 'all'")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "status": "pending",
                "priority": 3,
                "tags": [1, 2],
                "due_date_from": "2026-02-01",
                "due_date_to": "2026-02-28"
            }
        }


class SearchRequest(BaseModel):
    """Schema for search request with filters and pagination."""

    q: Optional[str] = Field(
        None,
        max_length=500,
        description="Search query (searches title, description, tags)"
    )
    filters: Optional[FilterConfig] = Field(
        default_factory=FilterConfig,
        description="Filter configuration"
    )
    sort: Optional[SortOption] = Field(
        default=SortOption.DUE_DATE,
        description="Sort field"
    )
    sort_order: Optional[SortOrder] = Field(
        default=SortOrder.ASC,
        description="Sort order (asc or desc)"
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum results to return (1-100)"
    )
    offset: int = Field(
        default=0,
        ge=0,
        description="Number of results to skip for pagination"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "q": "meeting",
                "filters": {
                    "status": "pending",
                    "priority": 3,
                    "tags": [1, 2],
                    "due_date_from": "2026-02-01",
                    "due_date_to": "2026-02-28"
                },
                "sort": "due_date",
                "sort_order": "asc",
                "limit": 20,
                "offset": 0
            }
        }


class TaskSearchResult(BaseModel):
    """Schema for individual task in search results."""

    id: int = Field(..., description="Task ID")
    user_id: str = Field(..., description="Owner user ID")
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    completed: bool = Field(..., description="Completion status")
    priority: Optional[int] = Field(None, description="Priority level (1-4)")
    due_at: Optional[datetime] = Field(None, description="Due date/time")
    tags: Optional[List[str]] = Field(default_factory=list, description="Tag names")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        from_attributes = True


class SearchResponse(BaseModel):
    """Schema for search API response."""

    tasks: List[TaskSearchResult] = Field(..., description="Array of matching tasks")
    total: int = Field(..., description="Total number of matching tasks")
    limit: int = Field(..., description="Limit used in query")
    offset: int = Field(..., description="Offset used in query")
    has_more: bool = Field(..., description="Whether more results exist")
    query_time_ms: Optional[float] = Field(None, description="Query execution time in milliseconds")

    class Config:
        json_schema_extra = {
            "example": {
                "tasks": [
                    {
                        "id": 42,
                        "user_id": "user-123",
                        "title": "Team meeting",
                        "description": "Weekly sync",
                        "completed": False,
                        "priority": 3,
                        "due_at": "2026-02-09T10:00:00Z",
                        "tags": ["work", "meeting"],
                        "created_at": "2026-02-01T08:00:00Z",
                        "updated_at": "2026-02-01T08:00:00Z"
                    }
                ],
                "total": 15,
                "limit": 20,
                "offset": 0,
                "has_more": False,
                "query_time_ms": 45.5
            }
        }
