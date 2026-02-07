"""Tags and priority API endpoints (T022-T023)."""

import logging
from typing import List, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.future import select
from sqlalchemy import func
from sqlmodel import Session
from datetime import datetime

from db import get_session
from dependencies import get_current_user
from src.models import Task, Tag, TaskTag
from src.schemas.tags import (
    TagCreate,
    TagResponse,
    PriorityRequest,
    PriorityResponse,
    TagAssignmentRequest,
    TagAssignmentResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["tags-and-priority"])


@router.post("/tags", status_code=201, response_model=TagResponse)
async def create_tag(
    tag_data: TagCreate,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TagResponse:
    """
    Create a new tag.

    Creates a user-specific tag that can be assigned to tasks for organization
    and filtering. Tag names must be unique per user.

    Args:
        tag_data: TagCreate with name and optional color
        current_user: Current authenticated user
        session: Database session

    Returns:
        TagResponse with created tag

    Raises:
        400: Tag already exists for user or invalid color
        401: Unauthorized
        422: Validation error
    """
    try:
        # Check if tag with same name already exists for this user
        existing_query = select(Tag).where(
            Tag.user_id == current_user["user_id"],
            Tag.name == tag_data.name,
        )
        result = await session.execute(existing_query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Tag '{tag_data.name}' already exists for this user"
            )

        # Create tag
        db_tag = Tag(
            user_id=current_user["user_id"],
            name=tag_data.name,
            color=tag_data.color or "#808080",
        )

        session.add(db_tag)
        await session.commit()
        await session.refresh(db_tag)

        logger.info(
            f"Created tag '{tag_data.name}' (ID: {db_tag.id}) for user {current_user['user_id']}"
        )

        return TagResponse(
            id=db_tag.id,
            user_id=db_tag.user_id,
            name=db_tag.name,
            color=db_tag.color,
            usage_count=0,
            created_at=db_tag.created_at,
            updated_at=db_tag.updated_at,
        )
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Validation error creating tag: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating tag: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create tag: {str(e)}"
        )


@router.get("/tags", response_model=List[TagResponse])
async def list_tags(
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> List[TagResponse]:
    """
    List all tags for the user.

    Returns all tags created by the user, sorted by usage count (descending).
    Includes the count of tasks each tag is assigned to.

    Args:
        current_user: Current authenticated user
        session: Database session

    Returns:
        List of TagResponse objects with usage counts

    Raises:
        401: Unauthorized
    """
    try:
        # Query tags with usage count (via TaskTag relationship)
        tags_query = select(Tag).where(
            Tag.user_id == current_user["user_id"],
        ).order_by(Tag.created_at.desc())

        result = await session.execute(tags_query)
        tags = result.scalars().all()

        # Build response with usage counts
        responses = []
        for tag in tags:
            # Count how many tasks use this tag
            count_query = select(func.count(TaskTag.task_id)).where(
                TaskTag.tag_id == tag.id
            )
            count_result = await session.execute(count_query)
            usage_count = count_result.scalar() or 0

            responses.append(
                TagResponse(
                    id=tag.id,
                    user_id=tag.user_id,
                    name=tag.name,
                    color=tag.color,
                    usage_count=usage_count,
                    created_at=tag.created_at,
                    updated_at=tag.updated_at,
                )
            )

        # Sort by usage count descending
        responses.sort(key=lambda t: t.usage_count or 0, reverse=True)

        logger.info(f"Listed {len(responses)} tags for user {current_user['user_id']}")
        return responses
    except Exception as e:
        logger.error(f"Error listing tags: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list tags"
        )


@router.post("/tasks/{task_id}/tags", response_model=TagAssignmentResponse)
async def assign_tags_to_task(
    task_id: int,
    request_data: TagAssignmentRequest,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TagAssignmentResponse:
    """
    Assign tags to a task.

    Assigns one or more tags to a task. Supports bulk assignment via tag IDs.
    Idempotent: assigning an already-assigned tag has no effect.

    Args:
        task_id: Task ID to assign tags to
        request_data: TagAssignmentRequest with tag_ids
        current_user: Current authenticated user
        session: Database session

    Returns:
        TagAssignmentResponse with assigned tags

    Raises:
        400: Invalid tag IDs or not owned by user
        403: Task does not belong to user
        404: Task or tag not found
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

        # Verify all tags belong to user and collect them
        tags_query = select(Tag).where(
            Tag.id.in_(request_data.tag_ids),
            Tag.user_id == current_user["user_id"],
        )
        result = await session.execute(tags_query)
        tags = result.scalars().all()

        if len(tags) != len(request_data.tag_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more tags not found or do not belong to this user"
            )

        # Assign tags (idempotent - skip if already assigned)
        assigned_tags = []
        for tag in tags:
            # Check if assignment already exists
            existing = select(TaskTag).where(
                TaskTag.task_id == task_id,
                TaskTag.tag_id == tag.id,
            )
            result = await session.execute(existing)
            if not result.scalar_one_or_none():
                # Create assignment
                task_tag = TaskTag(task_id=task_id, tag_id=tag.id)
                session.add(task_tag)

            assigned_tags.append(
                TagResponse(
                    id=tag.id,
                    user_id=tag.user_id,
                    name=tag.name,
                    color=tag.color,
                    usage_count=None,
                    created_at=tag.created_at,
                    updated_at=tag.updated_at,
                )
            )

        await session.commit()

        logger.info(
            f"Assigned {len(assigned_tags)} tags to task {task_id} "
            f"by user {current_user['user_id']}"
        )

        return TagAssignmentResponse(
            task_id=task_id,
            tags=assigned_tags,
            assigned_count=len(assigned_tags),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error assigning tags: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to assign tags: {str(e)}"
        )


@router.delete("/tasks/{task_id}/tags/{tag_id}", status_code=204)
async def remove_tag_from_task(
    task_id: int,
    tag_id: int,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    """
    Remove a tag from a task.

    Deletes the assignment between a task and a tag. The tag itself is not deleted.

    Args:
        task_id: Task ID
        tag_id: Tag ID to remove
        current_user: Current authenticated user
        session: Database session

    Raises:
        403: Task does not belong to user or tag not owned by user
        404: Task, tag, or assignment not found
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

        # Verify tag belongs to user
        tag_query = select(Tag).where(
            Tag.id == tag_id,
            Tag.user_id == current_user["user_id"],
        )
        result = await session.execute(tag_query)
        tag = result.scalar_one_or_none()

        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tag not found or does not belong to this user"
            )

        # Delete the assignment
        task_tag_query = select(TaskTag).where(
            TaskTag.task_id == task_id,
            TaskTag.tag_id == tag_id,
        )
        result = await session.execute(task_tag_query)
        task_tag = result.scalar_one_or_none()

        if not task_tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tag is not assigned to this task"
            )

        await session.delete(task_tag)
        await session.commit()

        logger.info(
            f"Removed tag {tag_id} from task {task_id} by user {current_user['user_id']}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing tag: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to remove tag"
        )


@router.put("/tasks/{task_id}/priority", response_model=PriorityResponse)
async def set_task_priority(
    task_id: int,
    priority_data: PriorityRequest,
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PriorityResponse:
    """
    Set the priority level of a task.

    Updates task priority to one of four levels (1=low, 2=medium, 3=high, 4=critical).

    Args:
        task_id: Task ID to update
        priority_data: PriorityRequest with priority level (1-4)
        current_user: Current authenticated user
        session: Database session

    Returns:
        PriorityResponse with updated priority

    Raises:
        400: Invalid priority level
        403: Task does not belong to user
        404: Task not found
    """
    try:
        # Verify task ownership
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

        # Update priority
        task.priority = priority_data.priority
        task.updated_at = datetime.utcnow()
        await session.commit()
        await session.refresh(task)

        logger.info(
            f"Set task {task_id} priority to {priority_data.priority} "
            f"by user {current_user['user_id']}"
        )

        return PriorityResponse(
            task_id=task.id,
            priority=task.priority,
            updated_at=task.updated_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting priority: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to set priority: {str(e)}"
        )
