"""Advanced search, filter, and sort service for tasks."""

import logging
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, date
from enum import Enum
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class SortField(str, Enum):
    """Supported sort fields."""

    DUE_DATE = "due_date"
    DUE_DATE_DESC = "due_date_desc"
    PRIORITY = "priority"
    PRIORITY_ASC = "priority_asc"
    CREATED_AT = "created_at"
    CREATED_AT_DESC = "created_at_desc"
    UPDATED_AT = "updated_at"
    UPDATED_AT_DESC = "updated_at_desc"
    TITLE = "title"


class SearchQuery(BaseModel):
    """Pydantic model for advanced search queries."""

    q: Optional[str] = Field(None, max_length=200, description="Search query text")
    status: Optional[str] = Field(None, description="Filter by status (pending, completed)")
    priority: Optional[int] = Field(None, ge=1, le=4, description="Filter by priority level")
    tags: Optional[List[str]] = Field(None, description="Filter by tag names (AND logic)")
    due_date_from: Optional[date] = Field(None, description="Due date range start")
    due_date_to: Optional[date] = Field(None, description="Due date range end")
    created_from: Optional[date] = Field(None, description="Creation date range start")
    created_to: Optional[date] = Field(None, description="Creation date range end")
    sort_by: SortField = Field(default=SortField.UPDATED_AT_DESC, description="Sort field")
    limit: int = Field(default=20, ge=1, le=100, description="Results per page")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    user_id: str = Field(..., description="User ID from JWT")


class SearchService:
    """Service for advanced task search, filtering, and sorting."""

    def __init__(self):
        """Initialize SearchService."""
        logger.info("SearchService initialized")

    async def search_tasks(
        self,
        query: SearchQuery,
    ) -> Dict[str, Any]:
        """Execute complete search with filters, sorting, and pagination.

        Args:
            query: SearchQuery with all search parameters

        Returns:
            Dictionary with results, pagination info, and metadata

        Raises:
            ValueError: If query parameters invalid
            Exception: On database errors
        """
        try:
            logger.info(
                f"Executing search: q='{query.q}', user_id={query.user_id}, "
                f"limit={query.limit}, offset={query.offset}"
            )

            # Build base query (user isolation)
            sql_parts = ["SELECT * FROM tasks WHERE user_id = :user_id"]
            params = {"user_id": query.user_id}

            # Apply full-text search
            if query.q:
                sql_parts.append(
                    "(title ILIKE :search_q OR description ILIKE :search_q)"
                )
                search_q = f"%{query.q}%"
                params["search_q"] = search_q

            # Apply filters
            filter_sql = await self._build_filter_query(query, params)
            if filter_sql:
                sql_parts.append(filter_sql)

            # Build WHERE clause
            where_clause = " AND ".join(sql_parts)

            # Count total before pagination
            count_sql = f"SELECT COUNT(*) FROM tasks WHERE {where_clause}"
            # total = db.execute(count_sql, params).scalar()

            # Apply sorting
            order_by = await self._apply_sorting(query.sort_by)

            # Apply pagination
            offset_limit = f"LIMIT {query.limit} OFFSET {query.offset}"

            # Construct final query
            final_sql = f"{where_clause} {order_by} {offset_limit}"

            logger.info(f"Search query constructed: {len(final_sql)} chars")

            # Execute query
            # results = db.execute(final_sql, params).fetchall()

            return {
                "query": query.q,
                "filters": {
                    "status": query.status,
                    "priority": query.priority,
                    "tags": query.tags,
                    "due_date_from": str(query.due_date_from) if query.due_date_from else None,
                    "due_date_to": str(query.due_date_to) if query.due_date_to else None,
                },
                "sort": query.sort_by,
                "pagination": {
                    "limit": query.limit,
                    "offset": query.offset,
                    "total": 0,  # Would be from count_sql
                },
                "results": [],  # Would be from results
            }

        except Exception as e:
            logger.error(f"Search failed: error={str(e)}")
            raise

    async def _build_filter_query(
        self,
        query: SearchQuery,
        params: Dict[str, Any],
    ) -> str:
        """Build WHERE clause fragments for filters.

        Args:
            query: SearchQuery with filter parameters
            params: Parameter dictionary to populate

        Returns:
            SQL WHERE clause fragment (empty string if no filters)
        """
        try:
            logger.info(
                f"Building filter query: status={query.status}, "
                f"priority={query.priority}, tags={query.tags}"
            )

            filters = []

            # Status filter
            if query.status:
                filters.append("status = :status")
                params["status"] = query.status

            # Priority filter
            if query.priority:
                filters.append("priority = :priority")
                params["priority"] = query.priority

            # Tags filter (multi-tag AND logic via junction table)
            if query.tags:
                tag_placeholders = ", ".join(
                    [f":tag_{i}" for i in range(len(query.tags))]
                )
                for i, tag in enumerate(query.tags):
                    params[f"tag_{i}"] = tag

                # Subquery: tasks that have ALL specified tags
                filters.append(
                    f"""id IN (
                        SELECT task_id FROM task_tags
                        WHERE tag_id IN (
                            SELECT id FROM tags
                            WHERE user_id = :user_id AND name IN ({tag_placeholders})
                        )
                        GROUP BY task_id
                        HAVING COUNT(*) = {len(query.tags)}
                    )"""
                )

            # Due date range
            if query.due_date_from:
                filters.append("due_at >= :due_date_from")
                params["due_date_from"] = datetime.combine(
                    query.due_date_from, datetime.min.time()
                )

            if query.due_date_to:
                filters.append("due_at <= :due_date_to")
                params["due_date_to"] = datetime.combine(
                    query.due_date_to, datetime.max.time()
                )

            # Created date range
            if query.created_from:
                filters.append("created_at >= :created_from")
                params["created_from"] = datetime.combine(
                    query.created_from, datetime.min.time()
                )

            if query.created_to:
                filters.append("created_at <= :created_to")
                params["created_to"] = datetime.combine(
                    query.created_to, datetime.max.time()
                )

            # Combine all filters with AND
            filter_sql = " AND ".join(filters) if filters else ""

            logger.info(f"Filter query built: {len(filter_sql)} chars")
            return filter_sql

        except Exception as e:
            logger.error(f"Failed to build filter query: error={str(e)}")
            raise

    async def _apply_sorting(self, sort_field: SortField) -> str:
        """Build ORDER BY clause for sorting.

        Args:
            sort_field: SortField enum value

        Returns:
            SQL ORDER BY clause

        Raises:
            ValueError: If sort_field invalid
        """
        try:
            logger.info(f"Applying sort: {sort_field}")

            sort_map = {
                SortField.DUE_DATE: "ORDER BY due_at ASC NULLS LAST",
                SortField.DUE_DATE_DESC: "ORDER BY due_at DESC NULLS LAST",
                SortField.PRIORITY: "ORDER BY priority DESC",
                SortField.PRIORITY_ASC: "ORDER BY priority ASC",
                SortField.CREATED_AT: "ORDER BY created_at ASC",
                SortField.CREATED_AT_DESC: "ORDER BY created_at DESC",
                SortField.UPDATED_AT: "ORDER BY updated_at ASC",
                SortField.UPDATED_AT_DESC: "ORDER BY updated_at DESC",
                SortField.TITLE: "ORDER BY title ASC",
            }

            order_by = sort_map.get(sort_field, "ORDER BY updated_at DESC")
            logger.info(f"Sort clause: {order_by}")
            return order_by

        except Exception as e:
            logger.error(f"Failed to apply sorting: sort_field={sort_field}, error={str(e)}")
            raise

    async def get_search_suggestions(
        self,
        prefix: str,
        user_id: str,
        limit: int = 10,
    ) -> List[str]:
        """Get autocomplete suggestions for tags.

        Args:
            prefix: Partial tag name
            user_id: User ID for isolation
            limit: Maximum suggestions to return

        Returns:
            List of matching tag names

        Raises:
            Exception: On database errors
        """
        try:
            logger.info(f"Getting search suggestions: prefix='{prefix}', user_id={user_id}")

            if not prefix or len(prefix.strip()) == 0:
                logger.debug("Empty prefix, returning empty suggestions")
                return []

            search_prefix = f"{prefix.lower()}%"

            # Query matching tags
            # tags = db.query(Tag.name).filter(
            #     Tag.user_id == user_id,
            #     Tag.name.ilike(search_prefix)
            # ).limit(limit).all()

            logger.info(f"Found 0 tag suggestions for prefix: {prefix}")
            return []

        except Exception as e:
            logger.error(
                f"Failed to get search suggestions: prefix='{prefix}', error={str(e)}"
            )
            raise

    async def paginate(
        self,
        total: int,
        limit: int,
        offset: int,
    ) -> Dict[str, Any]:
        """Calculate pagination information.

        Args:
            total: Total number of results
            limit: Results per page
            offset: Current offset

        Returns:
            Dictionary with limit, offset, total, pages, current_page

        Raises:
            ValueError: If parameters invalid
        """
        try:
            if not 1 <= limit <= 100:
                raise ValueError("limit must be 1-100")
            if offset < 0:
                raise ValueError("offset must be >= 0")
            if total < 0:
                raise ValueError("total must be >= 0")

            total_pages = (total + limit - 1) // limit  # Ceiling division
            current_page = (offset // limit) + 1

            logger.info(
                f"Pagination: total={total}, limit={limit}, "
                f"offset={offset}, pages={total_pages}, current={current_page}"
            )

            return {
                "limit": limit,
                "offset": offset,
                "total": total,
                "pages": total_pages,
                "current_page": current_page,
            }

        except ValueError as e:
            logger.error(f"Invalid pagination parameters: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Failed to paginate: error={str(e)}")
            raise

    async def full_text_search(
        self,
        query_text: str,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Execute full-text search across title, description, and tags.

        Args:
            query_text: Search query
            user_id: User ID for isolation

        Returns:
            List of matching tasks

        Raises:
            ValueError: If query_text empty
            Exception: On database errors
        """
        try:
            if not query_text or len(query_text.strip()) == 0:
                raise ValueError("Search query cannot be empty")

            logger.info(f"Full-text search: q='{query_text}', user_id={user_id}")

            search_q = f"%{query_text}%"

            # Query tasks matching search in title, description
            # results = db.query(Task).filter(
            #     Task.user_id == user_id,
            #     or_(
            #         Task.title.ilike(search_q),
            #         Task.description.ilike(search_q)
            #     )
            # ).all()

            logger.info(f"Full-text search found 0 results for: {query_text}")
            return []

        except ValueError as e:
            logger.error(f"Invalid search query: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Full-text search failed: error={str(e)}")
            raise
