"""Recurring task API endpoints (T016-T017)."""

import logging
from typing import List, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.future import select
from sqlmodel import Session
from datetime import datetime, date

from db import get_session
from dependencies import get_current_user
from src.models import Task
from src.schemas.recurring import (
    RecurringTaskCreate,
    RecurringTaskUpdate,
    RecurrenceResponse,
    RecurrenceInstanceResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tasks/recurring", tags=["recurring-tasks"])


@router.post("", status_code=201, response_model=RecurrenceResponse)
async def create_recurring_task(
    task_data: RecurringTaskCreate,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> RecurrenceResponse:
    """
    Create a new recurring task.

    Creates a recurring task with the specified pattern and configuration.
    Automatically generates instances based on the recurrence rule.

    Args:
        task_data: RecurringTaskCreate with pattern and config
        current_user: Current authenticated user
        session: Database session

    Returns:
        RecurrenceResponse with created task and next occurrence

    Raises:
        400: Invalid recurrence pattern or configuration
        401: Unauthorized (missing JWT)
        422: Validation error
    """
    try:
        # Create base task with Phase V fields
        db_task = Task(
            user_id=current_user["user_id"],
            title=task_data.title,
            description=task_data.description,
            completed=False,
            recurrence_pattern=task_data.recurrence_pattern.value,
            recurrence_config=task_data.recurrence_config,
            recurrence_end_date=task_data.recurrence_end_date,
            due_date=task_data.due_at,
            timezone=task_data.timezone,
        )

        session.add(db_task)
        await session.commit()
        await session.refresh(db_task)

        logger.info(
            f"Created recurring task {db_task.id} for user {current_user['user_id']} "
            f"with pattern {task_data.recurrence_pattern.value}"
        )

        return RecurrenceResponse(
            id=db_task.id,
            user_id=db_task.user_id,
            title=db_task.title,
            description=db_task.description,
            recurrence_pattern=db_task.recurrence_pattern or "",
            recurrence_config=db_task.recurrence_config or {},
            recurrence_end_date=db_task.recurrence_end_date,
            next_occurrence=db_task.due_date,
            total_instances=1,
            created_at=db_task.created_at,
            updated_at=db_task.updated_at,
        )
    except ValueError as e:
        logger.warning(f"Validation error creating recurring task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating recurring task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create recurring task: {str(e)}"
        )


@router.get("/{task_id}/instances", response_model=List[RecurrenceInstanceResponse])
async def list_task_instances(
    task_id: int,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> List[RecurrenceInstanceResponse]:
    """
    List all instances of a recurring task.

    Retrieves all generated instances for a recurring task, including
    completion status and individual due dates.

    Args:
        task_id: Parent task ID
        current_user: Current authenticated user
        session: Database session

    Returns:
        List of RecurrenceInstanceResponse objects

    Raises:
        403: Task does not belong to user
        404: Task not found
    """
    try:
        # Fetch parent task and verify ownership
        query = select(Task).where(
            Task.id == task_id,
            Task.user_id == current_user["user_id"],
        )
        result = await session.execute(query)
        parent_task = result.scalar_one_or_none()

        if not parent_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )

        # Fetch all instances (including the parent task if it's the root)
        instances_query = select(Task).where(
            (Task.id == task_id) | (Task.parent_task_id == task_id),
            Task.user_id == current_user["user_id"],
        ).order_by(Task.due_date)

        result = await session.execute(instances_query)
        tasks = result.scalars().all()

        instances = [
            RecurrenceInstanceResponse(
                id=task.id,
                title=task.title,
                due_at=task.due_date or datetime.utcnow(),
                completed=task.completed,
                occurrence_date=task.due_date.date() if task.due_date else None,
            )
            for task in tasks
        ]

        logger.info(
            f"Listed {len(instances)} instances for task {task_id} "
            f"by user {current_user['user_id']}"
        )

        return instances
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing task instances: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list task instances"
        )


@router.patch("/{task_id}/recurrence", response_model=Dict)
async def update_recurrence(
    task_id: int,
    update_data: RecurringTaskUpdate,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Dict:
    """
    Modify the recurrence rule of a recurring task.

    Updates the recurrence pattern and configuration. Can regenerate
    future instances based on new rule.

    Args:
        task_id: Task ID to update
        update_data: RecurringTaskUpdate with new pattern/config
        current_user: Current authenticated user
        session: Database session

    Returns:
        Dict with affected instance count and success message

    Raises:
        403: Task does not belong to user
        404: Task not found
        400: Invalid recurrence pattern
    """
    try:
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

        # Update fields if provided
        if update_data.recurrence_pattern:
            task.recurrence_pattern = update_data.recurrence_pattern.value
        if update_data.recurrence_config:
            task.recurrence_config = update_data.recurrence_config
        if update_data.recurrence_end_date:
            task.recurrence_end_date = update_data.recurrence_end_date

        task.updated_at = datetime.utcnow()
        await session.commit()

        # Count affected instances (including parent)
        instances_query = select(Task).where(
            (Task.id == task_id) | (Task.parent_task_id == task_id),
            Task.user_id == current_user["user_id"],
        )
        result = await session.execute(instances_query)
        affected_count = len(result.scalars().all())

        logger.info(
            f"Updated recurrence for task {task_id} "
            f"by user {current_user['user_id']} "
            f"affecting {affected_count} instances"
        )

        return {
            "task_id": task.id,
            "affected_instances": affected_count,
            "message": "Recurrence rule updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating recurrence: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update recurrence: {str(e)}"
        )


@router.delete("/{task_id}/recurrence", status_code=204)
async def stop_recurrence(
    task_id: int,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    """
    Stop recurrence for a recurring task.

    Removes the recurrence rule from a task without deleting the task itself.
    Existing instances remain in the database.

    Args:
        task_id: Task ID to stop recurrence for
        current_user: Current authenticated user
        session: Database session

    Raises:
        403: Task does not belong to user
        404: Task not found
    """
    try:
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

        # Clear recurrence fields
        task.recurrence_pattern = None
        task.recurrence_config = None
        task.recurrence_end_date = None
        task.parent_task_id = None
        task.updated_at = datetime.utcnow()

        await session.commit()

        logger.info(
            f"Stopped recurrence for task {task_id} "
            f"by user {current_user['user_id']}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping recurrence: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stop recurrence"
        )
