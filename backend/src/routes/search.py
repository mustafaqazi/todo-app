"""Search and filter API endpoints (T025-T026)."""

import logging
import time
from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.future import select
from sqlalchemy import func
from sqlmodel import Session

from db import get_session
from dependencies import get_current_user
from src.models import Task
from src.schemas.search import (
    SearchRequest,
    SearchResponse,
    TaskSearchResult,
    FilterConfig,
    SortOption,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["search"])


@router.get("/tasks/search", response_model=SearchResponse)
async def search_tasks(
    q: str = Query(None, description="Search query (searches title, description)"),
    status_filter: str = Query(None, description="Filter by status (pending, completed)"),
    priority: int = Query(None, ge=1, le=4, description="Filter by priority (1-4)"),
    sort: str = Query("due_date", description="Sort field (due_date, priority, created_at, title)"),
    sort_order: str = Query("asc", description="Sort order (asc, desc)"),
    limit: int = Query(20, ge=1, le=100, description="Results per page (1-100)"),
    offset: int = Query(0, ge=0, description="Results to skip"),
    current_user: Dict[str, str] = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> SearchResponse:
    """
    Search and filter tasks with advanced options.

    Performs full-text search across task title and description, with optional
    filtering by status, priority, and date range. Supports sorting and pagination.

    Query Parameters:
        q: Search term (optional)
        status_filter: "pending" or "completed" (optional)
        priority: 1-4 (optional)
        sort: "due_date", "priority", "created_at", or "title" (default: "due_date")
        sort_order: "asc" or "desc" (default: "asc")
        limit: 1-100, default 20
        offset: Default 0

    Args:
        q: Search query string
        status_filter: Status filter
        priority: Priority filter
        sort: Sort field
        sort_order: Sort order
        limit: Result limit
        offset: Pagination offset
        current_user: Current authenticated user
        session: Database session

    Returns:
        SearchResponse with matched tasks, total count, and query time

    Raises:
        400: Invalid filter or sort parameters
        401: Unauthorized
    """
    start_time = time.time()

    try:
        # Build base query (user isolation)
        query = select(Task).where(Task.user_id == current_user["user_id"])

        # Apply search filter
        if q:
            q_lower = f"%{q.lower()}%"
            query = query.where(
                (Task.title.ilike(q_lower)) | (Task.description.ilike(q_lower))
            )
            logger.debug(f"Search query: '{q}' for user {current_user['user_id']}")

        # Apply status filter
        if status_filter:
            if status_filter == "pending":
                query = query.where(Task.completed == False)
            elif status_filter == "completed":
                query = query.where(Task.completed == True)
            elif status_filter != "all":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Status must be 'pending', 'completed', or 'all'"
                )

        # Apply priority filter (if model supports)
        if priority and hasattr(Task, "priority"):
            query = query.where(Task.priority == priority)

        # Get total count before pagination
        count_query = select(func.count(Task.id)).select_from(Task).where(
            Task.user_id == current_user["user_id"]
        )
        if q:
            count_query = count_query.where(
                (Task.title.ilike(f"%{q.lower()}%")) |
                (Task.description.ilike(f"%{q.lower()}%"))
            )
        if status_filter and status_filter != "all":
            if status_filter == "pending":
                count_query = count_query.where(Task.completed == False)
            else:
                count_query = count_query.where(Task.completed == True)
        if priority and hasattr(Task, "priority"):
            count_query = count_query.where(Task.priority == priority)

        result_count = await session.execute(count_query)
        total = result_count.scalar() or 0

        # Apply sorting
        if sort == "priority" and hasattr(Task, "priority"):
            query = query.order_by(
                Task.priority.desc() if sort_order == "desc" else Task.priority
            )
        elif sort == "created_at":
            query = query.order_by(
                Task.created_at.desc() if sort_order == "desc" else Task.created_at
            )
        elif sort == "title":
            query = query.order_by(
                Task.title.desc() if sort_order == "desc" else Task.title
            )
        else:  # due_date or default
            query = query.order_by(
                Task.updated_at.desc() if sort_order == "desc" else Task.updated_at
            )

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute query
        result = await session.execute(query)
        tasks = result.scalars().all()

        # Format response
        task_results = [
            TaskSearchResult(
                id=task.id,
                user_id=task.user_id,
                title=task.title,
                description=task.description,
                completed=task.completed,
                priority=getattr(task, "priority", None),
                due_at=getattr(task, "due_at", None),
                tags=getattr(task, "tags", []),
                created_at=task.created_at,
                updated_at=task.updated_at,
            )
            for task in tasks
        ]

        query_time_ms = (time.time() - start_time) * 1000

        logger.info(
            f"Search completed for user {current_user['user_id']}: "
            f"query='{q}' status={status_filter} priority={priority} "
            f"results={len(task_results)} total={total} time={query_time_ms:.1f}ms"
        )

        return SearchResponse(
            tasks=task_results,
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + limit) < total,
            query_time_ms=query_time_ms,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Search failed: {str(e)}"
        )
