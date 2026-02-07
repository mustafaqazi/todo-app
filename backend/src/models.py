"""SQLModel database models."""

from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, JSON, ForeignKey, Index, Uuid


class User(SQLModel, table=True):
    """User model for authentication."""

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)  # User's email for login
    hashed_password: str  # Bcrypt hashed password
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Task(SQLModel, table=True):
    """Task model for todo application with Phase V enhancements.

    Attributes:
        id: Primary key.
        user_id: Owner of the task (from JWT user_id claim, indexed).
        title: Task title (1-200 chars).
        description: Optional task description.
        completed: Completion status.
        priority: Priority level (1=low, 2=medium, 3=high, 4=critical).
        due_date: Optional due date for the task.
        timezone: Timezone for task scheduling.
        recurrence_pattern: Type of recurrence (daily, weekly, monthly_date, monthly_weekday, custom).
        recurrence_config: JSON config for recurrence rule.
        recurrence_end_date: Optional end date for recurrence.
        parent_task_id: If set, this is a recurring instance of another task.
        created_at: Timestamp of creation.
        updated_at: Timestamp of last update.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(
        sa_column=Column(String(255), nullable=False, index=True),
        description="Owner user ID from JWT sub claim"
    )
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    completed: bool = Field(default=False)
    priority: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, nullable=True),
        description="Priority level (1=low, 2=medium, 3=high, 4=critical)"
    )
    due_date: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime, nullable=True),
        description="Due date/time for task"
    )
    timezone: str = Field(
        default="UTC",
        sa_column=Column(String(100), nullable=False),
        description="Timezone for task scheduling"
    )
    recurrence_pattern: Optional[str] = Field(
        default=None,
        sa_column=Column(String(50), nullable=True),
        description="Recurrence pattern (daily, weekly, monthly_date, monthly_weekday, custom)"
    )
    recurrence_config: Optional[dict] = Field(
        default=None,
        sa_column=Column(JSON, nullable=True),
        description="Recurrence configuration JSON"
    )
    recurrence_end_date: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime, nullable=True),
        description="End date for recurrence"
    )
    parent_task_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=True, index=True),
        description="Parent task ID if this is a recurring instance"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column_kwargs={"onupdate": datetime.utcnow}
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Conversation(SQLModel, table=True):
    """Conversation model for storing chat sessions.

    Attributes:
        id: Primary key, UUID (unique per conversation).
        user_id: Owner of the conversation (from JWT user_id claim).
        created_at: Timestamp when conversation was created (UTC).
        updated_at: Timestamp when conversation was last updated (UTC).

    Relationships:
        messages: List of Message objects in this conversation.
    """

    __tablename__ = "conversation"

    id: Optional[UUID] = Field(
        default_factory=uuid4,
        primary_key=True,
        description="Unique conversation identifier (UUID)"
    )
    user_id: str = Field(
        sa_column=Column(String(255), nullable=False, index=True),
        description="Owner user ID from JWT user_id claim"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp of conversation creation (UTC)",
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp of last update (UTC, auto-updated)",
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )
    messages: Optional[list["Message"]] = Relationship(back_populates="conversation")

    class Config:
        """SQLModel configuration."""
        arbitrary_types_allowed = True


class Message(SQLModel, table=True):
    """Message model for storing chat messages and tool calls.

    Attributes:
        id: Primary key, UUID (unique per message).
        conversation_id: Foreign key to Conversation (UUID).
        user_id: Owner of the message (from JWT user_id claim, indexed for security).
        role: Message role ('user' or 'assistant').
        content: Message text content.
        tool_calls: Optional JSON data with tool call information.
        created_at: Timestamp when message was created (UTC).

    Relationships:
        conversation: Parent Conversation object.
    """

    __tablename__ = "message"

    id: Optional[UUID] = Field(
        default_factory=uuid4,
        primary_key=True,
        description="Unique message identifier (UUID)"
    )
    conversation_id: UUID = Field(
        sa_column=Column(Uuid, ForeignKey("conversation.id", ondelete="CASCADE"), nullable=False, index=True),
        description="Parent conversation ID"
    )
    user_id: str = Field(
        sa_column=Column(String(255), nullable=False, index=True),
        description="Owner user ID from JWT user_id claim (for security filtering)"
    )
    role: str = Field(
        sa_column=Column(String(50), nullable=False),
        description="Message role: 'user' or 'assistant'"
    )
    content: str = Field(
        sa_column=Column(Text, nullable=False),
        description="Message text content"
    )
    tool_calls: Optional[dict] = Field(
        default=None,
        sa_column=Column(JSON, nullable=True),
        description="Optional JSON object with tool call information"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp of message creation (UTC)",
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )
    conversation: Optional[Conversation] = Relationship(back_populates="messages")

    class Config:
        """SQLModel configuration."""
        arbitrary_types_allowed = True


class Reminder(SQLModel, table=True):
    """Reminder model for task notifications (Phase V).

    Attributes:
        id: Primary key.
        user_id: Owner of the reminder (from JWT user_id claim, indexed).
        task_id: Foreign key to Task.
        type: Reminder type (email, push, in_app).
        notify_before_minutes: Minutes before task due time to send reminder.
        timezone: Timezone for reminder calculation (pytz format).
        scheduled_time: When the reminder is scheduled to fire.
        status: Reminder status (pending, sent, failed).
        created_at: Timestamp of creation.
        updated_at: Timestamp of last update.

    Relationships:
        task: Parent Task object.
    """

    __tablename__ = "reminder"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(
        sa_column=Column(String(255), nullable=False, index=True),
        description="Owner user ID from JWT user_id claim"
    )
    task_id: int = Field(
        sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=False, index=True),
        description="Associated task ID"
    )
    type: str = Field(
        sa_column=Column(String(50), nullable=False),
        description="Reminder type: email, push, or in_app"
    )
    notify_before_minutes: int = Field(
        sa_column=Column(Integer, nullable=False),
        description="Minutes before due time to notify"
    )
    timezone: str = Field(
        default="UTC",
        sa_column=Column(String(100), nullable=False),
        description="Timezone for reminder calculation"
    )
    scheduled_time: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime, nullable=True),
        description="When reminder is scheduled to fire"
    )
    status: str = Field(
        default="pending",
        sa_column=Column(String(50), nullable=False),
        description="Status: pending, sent, or failed"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Tag(SQLModel, table=True):
    """Tag model for organizing tasks (Phase V).

    Attributes:
        id: Primary key.
        user_id: Owner of the tag (from JWT user_id claim, indexed).
        name: Unique tag name per user.
        color: Hex color code for tag display.
        created_at: Timestamp of creation.
        updated_at: Timestamp of last update.

    Relationships:
        tasks: Many-to-many relationship with Task through TaskTag.
    """

    __tablename__ = "tag"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(
        sa_column=Column(String(255), nullable=False, index=True),
        description="Owner user ID from JWT user_id claim"
    )
    name: str = Field(
        sa_column=Column(String(50), nullable=False),
        description="Tag name"
    )
    color: str = Field(
        default="#808080",
        sa_column=Column(String(7), nullable=False),
        description="Hex color code (e.g., #FF5733)"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class TaskTag(SQLModel, table=True):
    """Junction table for Task-Tag many-to-many relationship (Phase V).

    Attributes:
        task_id: Foreign key to Task.
        tag_id: Foreign key to Tag.
        created_at: When this assignment was created.
    """

    __tablename__ = "task_tag"

    task_id: int = Field(
        sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=False, primary_key=True, index=True)
    )
    tag_id: int = Field(
        sa_column=Column(Integer, ForeignKey("tag.id", ondelete="CASCADE"), nullable=False, primary_key=True, index=True)
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, nullable=False, default=datetime.utcnow)
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
