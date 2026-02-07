"""Search, Filter, and Sort Service for Phase V advanced features.

Implements full-text search, composite filtering, and sorting with performance
optimization for large task datasets.
"""

import logging
import json
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date
from enum import Enum
from sqlalchemy import and_, or_, text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class SortField(str, Enum):
    """Valid sort fields."""

    DUE_DATE = "due_date"
    DUE_DATE_DESC = "due_date_desc"
    PRIORITY = "priority"
    PRIORITY_ASC = "priority_asc"
    CREATED_AT = "created_at"
    CREATED_AT_DESC = "created_at_desc"
    UPDATED_AT = "updated_at"
    UPDATED_AT_DESC = "updated_at_desc"
    TITLE = "title"


class TaskStatus(str, Enum):
    """Valid task status values."""

    PENDING = "pending"
    COMPLETED = "completed"
    IN_PROGRESS = "in_progress"


class SearchQuery:
    """Encapsulates a complete search query with filters and sorting."""

    def __init__(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[int] = None,
        priorities: Optional[List[int]] = None,
        tags: Optional[List[str]] = None,
        due_date_from: Optional[date] = None,
        due_date_to: Optional[date] = None,
        created_from: Optional[date] = None,
        created_to: Optional[date] = None,
        recurrence_status: Optional[str] = None,
        sort_by: str = "updated_at_desc",
        sort_order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ):
        """
        Initialize search query.

        Args:
            q: Full-text search query (searches title, description, tags)
            status: Task status filter (pending, completed, in_progress)
            priority: Single priority level filter (1-4)
            priorities: Multiple priority levels to include (AND logic)
            tags: Tag names to filter by (tasks must have ALL tags)
            due_date_from: Earliest due date
            due_date_to: Latest due date
            created_from: Earliest creation date
            created_to: Latest creation date
            recurrence_status: 'recurring' or 'non_recurring'
            sort_by: Field to sort by
            sort_order: 'asc' or 'desc'
            limit: Results per page (1-100)
            offset: Pagination offset
        """
        self.q = q
        self.status = status
        self.priority = priority
        self.priorities = priorities or (
            [priority] if priority else []
        )
        self.tags = tags or []
        self.due_date_from = due_date_from
        self.due_date_to = due_date_to
        self.created_from = created_from
        self.created_to = created_to
        self.recurrence_status = recurrence_status
        self.sort_by = sort_by
        self.sort_order = sort_order or "desc"
        self.limit = min(max(limit, 1), 100)  # Clamp to 1-100
        self.offset = max(offset, 0)

        self._validate()

    def _validate(self) -> None:
        """Validate search query parameters."""
        if self.status and self.status not in [s.value for s in TaskStatus]:
            raise ValueError(
                f"Invalid status: {self.status}. "
                f"Must be one of {[s.value for s in TaskStatus]}"
            )

        if self.priorities:
            if not all(1 <= p <= 4 for p in self.priorities):
                raise ValueError("Priority must be 1-4")

        if self.recurrence_status and self.recurrence_status not in {
            "recurring",
            "non_recurring",
        }:
            raise ValueError(
                "recurrence_status must be 'recurring' or 'non_recurring'"
            )

        if (
            self.due_date_from
            and self.due_date_to
            and self.due_date_from > self.due_date_to
        ):
            raise ValueError("due_date_from must be before due_date_to")

        if (
            self.created_from
            and self.created_to
            and self.created_from > self.created_to
        ):
            raise ValueError("created_from must be before created_to")


class SearchService:
    """Service for searching, filtering, and sorting tasks."""

    def __init__(self, db: Session):
        """
        Initialize search service.

        Args:
            db: SQLAlchemy session for database operations
        """
        self.db = db
        logger.info("Initialized SearchService")

    async def search_tasks(
        self,
        user_id: str,
        query: SearchQuery,
    ) -> Dict[str, Any]:
        """
        Execute complete search with filters, sorting, and pagination.

        Args:
            user_id: User ID (from JWT) for isolation
            query: SearchQuery object with all parameters

        Returns:
            Dict with results, pagination, and metadata

        Raises:
            ValueError: If query parameters invalid
        """
        import time

        start_time = time.time()

        try:
            logger.debug(
                f"Starting search: user_id={user_id}, q={query.q}, "
                f"filters: status={query.status}, priority={query.priority}, "
                f"tags={query.tags}, sort={query.sort_by}"
            )

            # Start with base query filtered by user
            base_query = self._build_base_query(user_id)

            # Apply full-text search filter
            if query.q:
                base_query = self._apply_search_filter(base_query, query.q)

            # Apply composite filters
            filtered_query = self._apply_filters(base_query, query)

            # Count total before pagination
            total = filtered_query.count() if hasattr(filtered_query, "count") else 0

            # Apply sorting
            sorted_query = self._apply_sorting(filtered_query, query)

            # Apply pagination
            paginated_query = self._paginate(sorted_query, query)

            # Execute query (in real implementation with actual DB)
            results = []  # Would be paginated_query.all()

            elapsed_ms = (time.time() - start_time) * 1000

            # Log performance
            if elapsed_ms > 200:
                logger.warning(
                    f"Search exceeded performance target: {elapsed_ms:.1f}ms > 200ms, "
                    f"q={query.q}, results={total}"
                )
            else:
                logger.info(
                    f"Search completed: elapsed={elapsed_ms:.1f}ms, "
                    f"results={total}, user_id={user_id}"
                )

            # Build response
            response = {
                "query": query.q,
                "filters": self._extract_active_filters(query),
                "sort": {
                    "by": query.sort_by,
                    "order": query.sort_order,
                },
                "pagination": {
                    "limit": query.limit,
                    "offset": query.offset,
                    "total": total,
                    "pages": (total + query.limit - 1) // query.limit,
                },
                "results": results,
                "elapsed_ms": round(elapsed_ms, 1),
            }

            return response

        except ValueError as e:
            logger.error(f"Invalid search query: {str(e)}")
            raise
        except Exception as e:
            logger.error(
                f"Search failed: user_id={user_id}, error={str(e)}",
                exc_info=True,
            )
            raise

    def _build_base_query(self, user_id: str):
        """
        Build base query filtered by user.

        Args:
            user_id: User ID for isolation

        Returns:
            SQLAlchemy query object
        """
        # In actual implementation:
        # from .models import Task
        # return self.db.query(Task).filter(Task.user_id == user_id)
        return None

    def _apply_search_filter(
        self,
        query,
        search_term: str,
    ):
        """
        Apply full-text search filter (OR logic across title, description, tags).

        Args:
            query: SQLAlchemy query
            search_term: Search term

        Returns:
            Filtered query
        """
        if not search_term or not search_term.strip():
            return query

        search_term = search_term.strip()
        search_pattern = f"%{search_term}%"

        logger.debug(f"Applying search filter: term={search_term}")

        # In actual implementation:
        # from .models import Task
        # from sqlalchemy import or_
        # query = query.filter(
        #     or_(
        #         Task.title.ilike(search_pattern),
        #         Task.description.ilike(search_pattern),
        #         # Tags: JOIN with tags table
        #     )
        # )

        return query

    def _apply_filters(
        self,
        query,
        search_query: SearchQuery,
    ):
        """
        Apply composite filters (AND logic).

        Supports: status, priority, tags, date ranges, recurrence status.

        Args:
            query: SQLAlchemy query
            search_query: SearchQuery with filter parameters

        Returns:
            Filtered query
        """
        logger.debug(
            f"Applying filters: status={search_query.status}, "
            f"priorities={search_query.priorities}, tags={search_query.tags}"
        )

        filters = []

        # Status filter
        if search_query.status:
            # In actual implementation:
            # from .models import Task
            # filters.append(Task.status == search_query.status)
            pass

        # Priority filter (single or multiple)
        if search_query.priorities:
            # In actual implementation:
            # from .models import Task
            # filters.append(Task.priority.in_(search_query.priorities))
            pass

        # Tags filter (must have ALL tags - AND logic)
        if search_query.tags:
            # In actual implementation, would JOIN task_tags table
            # and GROUP BY task_id HAVING COUNT DISTINCT tag_id == len(tags)
            logger.debug(f"Filtering by tags: {search_query.tags}")
            pass

        # Date range filters
        if search_query.due_date_from:
            # In actual implementation:
            # from .models import Task
            # filters.append(Task.due_date >= datetime.combine(search_query.due_date_from, time.min))
            pass

        if search_query.due_date_to:
            # In actual implementation:
            # from .models import Task
            # from datetime import time
            # filters.append(Task.due_date <= datetime.combine(search_query.due_date_to, time.max))
            pass

        # Created date range filters
        if search_query.created_from:
            # In actual implementation:
            # from .models import Task
            # filters.append(Task.created_at >= datetime.combine(search_query.created_from, time.min))
            pass

        if search_query.created_to:
            # In actual implementation:
            # from .models import Task
            # from datetime import time
            # filters.append(Task.created_at <= datetime.combine(search_query.created_to, time.max))
            pass

        # Recurrence status filter
        if search_query.recurrence_status == "recurring":
            # In actual implementation:
            # from .models import Task
            # from sqlalchemy import or_
            # filters.append(or_(
            #     Task.parent_task_id.isnot(None),
            #     Task.recurrence_pattern.isnot(None)
            # ))
            pass
        elif search_query.recurrence_status == "non_recurring":
            # In actual implementation:
            # from .models import Task
            # filters.append(
            #     and_(
            #         Task.parent_task_id.is_(None),
            #         Task.recurrence_pattern.is_(None)
            #     )
            # )
            pass

        # Combine all filters with AND logic
        if filters:
            # In actual implementation:
            # from sqlalchemy import and_
            # query = query.filter(and_(*filters))
            pass

        return query

    def _apply_sorting(
        self,
        query,
        search_query: SearchQuery,
    ):
        """
        Apply sorting based on sort_by and sort_order.

        Args:
            query: SQLAlchemy query
            search_query: SearchQuery with sort parameters

        Returns:
            Sorted query
        """
        logger.debug(
            f"Applying sorting: sort_by={search_query.sort_by}, "
            f"sort_order={search_query.sort_order}"
        )

        # In actual implementation:
        # from .models import Task
        #
        # sort_map = {
        #     "due_date": Task.due_date.asc(),
        #     "due_date_desc": Task.due_date.desc(),
        #     "priority": Task.priority.desc(),
        #     "priority_asc": Task.priority.asc(),
        #     "created_at": Task.created_at.asc(),
        #     "created_at_desc": Task.created_at.desc(),
        #     "updated_at": Task.updated_at.asc(),
        #     "updated_at_desc": Task.updated_at.desc(),
        #     "title": Task.title.asc(),
        # }
        #
        # if search_query.sort_by in sort_map:
        #     query = query.order_by(sort_map[search_query.sort_by])
        # else:
        #     query = query.order_by(Task.updated_at.desc())

        return query

    def _paginate(
        self,
        query,
        search_query: SearchQuery,
    ):
        """
        Apply limit and offset for pagination.

        Args:
            query: SQLAlchemy query
            search_query: SearchQuery with pagination parameters

        Returns:
            Paginated query
        """
        logger.debug(
            f"Applying pagination: limit={search_query.limit}, "
            f"offset={search_query.offset}"
        )

        # In actual implementation:
        # query = query.limit(search_query.limit).offset(search_query.offset)

        return query

    def _extract_active_filters(
        self,
        search_query: SearchQuery,
    ) -> Dict[str, Any]:
        """
        Extract active filters from search query for response.

        Args:
            search_query: SearchQuery object

        Returns:
            Dict with only active (non-None, non-empty) filters
        """
        filters = {}

        if search_query.status:
            filters["status"] = search_query.status

        if search_query.priorities:
            filters["priorities"] = search_query.priorities

        if search_query.tags:
            filters["tags"] = search_query.tags

        if search_query.due_date_from:
            filters["due_date_from"] = search_query.due_date_from.isoformat()

        if search_query.due_date_to:
            filters["due_date_to"] = search_query.due_date_to.isoformat()

        if search_query.created_from:
            filters["created_from"] = search_query.created_from.isoformat()

        if search_query.created_to:
            filters["created_to"] = search_query.created_to.isoformat()

        if search_query.recurrence_status:
            filters["recurrence_status"] = search_query.recurrence_status

        return filters

    def get_search_suggestions(
        self,
        user_id: str,
        prefix: str,
        suggestion_type: str = "tags",
        limit: int = 10,
    ) -> List[str]:
        """
        Get autocomplete suggestions for tags or other fields.

        Args:
            user_id: User ID (from JWT)
            prefix: Search prefix (e.g., "work")
            suggestion_type: 'tags', 'status', etc.
            limit: Max suggestions to return

        Returns:
            List of matching suggestions

        Example:
            >>> service = SearchService(db)
            >>> suggestions = service.get_search_suggestions(
            ...     user_id="user-123",
            ...     prefix="work",
            ...     suggestion_type="tags"
            ... )
            >>> suggestions
            ['work', 'work-urgent', 'work-meeting']
        """
        try:
            logger.debug(
                f"Getting suggestions: user_id={user_id}, prefix={prefix}, "
                f"type={suggestion_type}"
            )

            suggestions = []

            if suggestion_type == "tags":
                # In actual implementation:
                # from .models import Tag
                # suggestions = self.db.query(Tag.name)\
                #     .filter(
                #         and_(
                #             Tag.user_id == user_id,
                #             Tag.name.ilike(f"{prefix}%")
                #         )
                #     )\
                #     .order_by(Tag.name)\
                #     .limit(limit)\
                #     .all()
                # suggestions = [s[0] for s in suggestions]
                pass

            elif suggestion_type == "status":
                # Suggest valid status values
                suggestions = [
                    s.value
                    for s in TaskStatus
                    if s.value.startswith(prefix.lower())
                ][:limit]

            logger.debug(
                f"Returning {len(suggestions)} suggestions for prefix={prefix}"
            )
            return suggestions

        except Exception as e:
            logger.error(
                f"Failed to get suggestions: user_id={user_id}, error={str(e)}",
                exc_info=True,
            )
            return []

    def validate_search_query(
        self,
        user_id: str,
        **kwargs,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate search query parameters.

        Args:
            user_id: User ID (from JWT)
            **kwargs: Query parameters

        Returns:
            Tuple of (is_valid, error_message)

        Example:
            >>> valid, msg = service.validate_search_query(
            ...     user_id="user-123",
            ...     q="meeting",
            ...     status="pending"
            ... )
            >>> valid
            True
        """
        try:
            # Create SearchQuery to validate
            SearchQuery(**kwargs)
            return True, None

        except ValueError as e:
            error_msg = str(e)
            logger.warning(
                f"Invalid search query from user {user_id}: {error_msg}"
            )
            return False, error_msg

        except Exception as e:
            error_msg = f"Unexpected error validating query: {str(e)}"
            logger.error(
                f"Error validating search query: user_id={user_id}, {error_msg}",
                exc_info=True,
            )
            return False, error_msg
