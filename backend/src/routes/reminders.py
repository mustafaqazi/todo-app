"""Reminder API endpoints (T019-T020)."""

import logging
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.future import select
from sqlmodel import Session
from datetime import datetime, timedelta
import pytz

from db import get_session
from dependencies import get_current_user
from src.models import Task, Reminder
from src.schemas.reminders import (
    ReminderCreate,
    ReminderUpdate,
    ReminderResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["reminders"])


@router.post("/tasks/{task_id}/reminders", status_code=201, response_model=ReminderResponse)
async def create_reminder(
    task_id: int,
    reminder_data: ReminderCreate,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ReminderResponse:
    """
    Create a new reminder for a task.

    Sets up a reminder that will notify the user before the task's due date.
    Supports email, push notifications, and in-app notifications.

    Args:
        task_id: ID of task to set reminder for
        reminder_data: ReminderCreate with type and notify_before_minutes
        current_user: Current authenticated user
        session: Database session

    Returns:
        ReminderResponse with created reminder details

    Raises:
        400: Invalid reminder type or configuration
        401: Unauthorized
        403: Task does not belong to user
        404: Task not found
        422: Validation error
    """
    try:
        # Verify task ownership and get due_date for scheduling
        query = select(Task).where(
            Task.id == task_id,
            Task.user_id == current_user["user_id"],
        )
        result = await session.execute(query)
        task = result.scalar_one_or_none()

        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )

        # Calculate scheduled_time based on due_date and notify_before_minutes
        scheduled_time = None
        if task.due_date:
            scheduled_time = task.due_date - timedelta(minutes=reminder_data.notify_before_minutes)

        # Create reminder
        db_reminder = Reminder(
            user_id=current_user["user_id"],
            task_id=task_id,
            type=reminder_data.type.value,
            notify_before_minutes=reminder_data.notify_before_minutes,
            timezone=reminder_data.timezone,
            scheduled_time=scheduled_time,
            status="pending",
        )

        session.add(db_reminder)
        await session.commit()
        await session.refresh(db_reminder)

        logger.info(
            f"Created {reminder_data.type.value} reminder {db_reminder.id} for task {task_id} "
            f"by user {current_user['user_id']}"
        )

        return ReminderResponse(
            id=db_reminder.id,
            user_id=db_reminder.user_id,
            task_id=db_reminder.task_id,
            type=db_reminder.type,
            notify_before_minutes=db_reminder.notify_before_minutes,
            timezone=db_reminder.timezone,
            scheduled_for=db_reminder.scheduled_time,
            created_at=db_reminder.created_at,
            updated_at=db_reminder.updated_at,
        )
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Validation error creating reminder: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating reminder: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create reminder: {str(e)}"
        )


@router.get("/tasks/{task_id}/reminders", response_model=List[ReminderResponse])
async def list_reminders(
    task_id: int,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> List[ReminderResponse]:
    """
    List all reminders for a task.

    Retrieves all active reminders configured for a specific task.

    Args:
        task_id: Task ID to list reminders for
        current_user: Current authenticated user
        session: Database session

    Returns:
        List of ReminderResponse objects

    Raises:
        403: Task does not belong to user
        404: Task not found
    """
    try:
        # Verify task ownership
        task_query = select(Task).where(
            Task.id == task_id,
            Task.user_id == current_user["user_id"],
        )
        result = await session.execute(task_query)
        task = result.scalar_one_or_none()

        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )

        # Query reminders for this task
        reminders_query = select(Reminder).where(
            Reminder.task_id == task_id,
            Reminder.user_id == current_user["user_id"],
        ).order_by(Reminder.created_at)

        result = await session.execute(reminders_query)
        reminders = result.scalars().all()

        logger.info(
            f"Listed {len(reminders)} reminders for task {task_id} "
            f"by user {current_user['user_id']}"
        )

        return [
            ReminderResponse(
                id=reminder.id,
                user_id=reminder.user_id,
                task_id=reminder.task_id,
                type=reminder.type,
                notify_before_minutes=reminder.notify_before_minutes,
                timezone=reminder.timezone,
                scheduled_for=reminder.scheduled_time,
                created_at=reminder.created_at,
                updated_at=reminder.updated_at,
            )
            for reminder in reminders
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing reminders: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list reminders"
        )


@router.put("/reminders/{reminder_id}", response_model=ReminderResponse)
async def update_reminder(
    reminder_id: int,
    reminder_data: ReminderUpdate,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ReminderResponse:
    """
    Update an existing reminder.

    Modifies reminder type, timing, or timezone configuration.

    Args:
        reminder_id: Reminder ID to update
        reminder_data: ReminderUpdate with changes
        current_user: Current authenticated user
        session: Database session

    Returns:
        ReminderResponse with updated reminder

    Raises:
        400: Invalid configuration
        403: Reminder does not belong to user
        404: Reminder not found
    """
    try:
        # Fetch reminder and verify ownership
        query = select(Reminder).where(
            Reminder.id == reminder_id,
            Reminder.user_id == current_user["user_id"],
        )
        result = await session.execute(query)
        reminder = result.scalar_one_or_none()

        if not reminder:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reminder not found"
            )

        # Update fields if provided
        if reminder_data.type:
            reminder.type = reminder_data.type.value
        if reminder_data.notify_before_minutes is not None:
            reminder.notify_before_minutes = reminder_data.notify_before_minutes

            # Recalculate scheduled_time if minutes changed
            if reminder.task_id:
                task_query = select(Task).where(Task.id == reminder.task_id)
                task_result = await session.execute(task_query)
                task = task_result.scalar_one_or_none()
                if task and task.due_date:
                    reminder.scheduled_time = task.due_date - timedelta(
                        minutes=reminder_data.notify_before_minutes
                    )

        if reminder_data.timezone:
            reminder.timezone = reminder_data.timezone

        reminder.updated_at = datetime.utcnow()
        await session.commit()
        await session.refresh(reminder)

        logger.info(
            f"Updated reminder {reminder_id} by user {current_user['user_id']}"
        )

        return ReminderResponse(
            id=reminder.id,
            user_id=reminder.user_id,
            task_id=reminder.task_id,
            type=reminder.type,
            notify_before_minutes=reminder.notify_before_minutes,
            timezone=reminder.timezone,
            scheduled_for=reminder.scheduled_time,
            created_at=reminder.created_at,
            updated_at=reminder.updated_at,
        )
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Validation error updating reminder: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error updating reminder: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update reminder: {str(e)}"
        )


@router.delete("/reminders/{reminder_id}", status_code=204)
async def delete_reminder(
    reminder_id: int,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    """
    Delete a reminder.

    Removes a reminder configuration. User will no longer be notified
    for the associated task.

    Args:
        reminder_id: Reminder ID to delete
        current_user: Current authenticated user
        session: Database session

    Raises:
        403: Reminder does not belong to user
        404: Reminder not found
    """
    try:
        # Fetch reminder and verify ownership
        query = select(Reminder).where(
            Reminder.id == reminder_id,
            Reminder.user_id == current_user["user_id"],
        )
        result = await session.execute(query)
        reminder = result.scalar_one_or_none()

        if not reminder:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reminder not found"
            )

        # Delete reminder
        await session.delete(reminder)
        await session.commit()

        logger.info(
            f"Deleted reminder {reminder_id} by user {current_user['user_id']}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting reminder: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete reminder"
        )
