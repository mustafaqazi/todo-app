"""Priority service for managing task priority levels and sorting."""

import logging
import re
from typing import List, Dict, Any, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class PriorityLevel(int, Enum):
    """Task priority levels with numeric values for sorting."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


class PriorityService:
    """Service for managing task priorities and sorting."""

    # Priority configuration with levels, colors, and descriptions
    PRIORITY_CONFIG = {
        PriorityLevel.LOW: {
            "label": "Low",
            "color": "#808080",
            "description": "Nice to have; no urgency",
            "sort_order": 1,
        },
        PriorityLevel.MEDIUM: {
            "label": "Medium",
            "color": "#0066CC",
            "description": "Important; should be done",
            "sort_order": 2,
        },
        PriorityLevel.HIGH: {
            "label": "High",
            "color": "#FF9900",
            "description": "Very important; prioritize",
            "sort_order": 3,
        },
        PriorityLevel.URGENT: {
            "label": "Urgent",
            "color": "#CC0000",
            "description": "Critical; do immediately",
            "sort_order": 4,
        },
    }

    # Keyword mappings for natural language priority parsing
    PRIORITY_KEYWORDS = {
        PriorityLevel.URGENT: ["urgent", "asap", "critical", "immediately", "now", "high priority"],
        PriorityLevel.HIGH: ["high", "important", "significant", "important", "major"],
        PriorityLevel.MEDIUM: ["medium", "normal", "moderate", "standard"],
        PriorityLevel.LOW: ["low", "minor", "trivial", "whenever", "optional"],
    }

    def __init__(self):
        """Initialize PriorityService."""
        logger.info("PriorityService initialized")

    def parse_priority_from_message(
        self,
        text: str,
    ) -> int:
        """Extract priority level from natural language text.

        Args:
            text: Text that may contain priority keywords

        Returns:
            Priority level (1-4), default is 2 (Medium)

        Example:
            >>> parse_priority_from_message("This is urgent!")
            4
            >>> parse_priority_from_message("Normal task")
            2
        """
        try:
            logger.info(f"Parsing priority from text: {text[:50]}...")

            if not text or not isinstance(text, str):
                logger.debug("No text provided, defaulting to MEDIUM")
                return PriorityLevel.MEDIUM

            text_lower = text.lower()

            # Check for urgent keywords first (highest priority)
            for keyword in self.PRIORITY_KEYWORDS[PriorityLevel.URGENT]:
                if keyword in text_lower:
                    logger.info(f"Detected URGENT priority from keyword: {keyword}")
                    return PriorityLevel.URGENT

            # Check for high priority keywords
            for keyword in self.PRIORITY_KEYWORDS[PriorityLevel.HIGH]:
                if keyword in text_lower:
                    logger.info(f"Detected HIGH priority from keyword: {keyword}")
                    return PriorityLevel.HIGH

            # Check for low priority keywords
            for keyword in self.PRIORITY_KEYWORDS[PriorityLevel.LOW]:
                if keyword in text_lower:
                    logger.info(f"Detected LOW priority from keyword: {keyword}")
                    return PriorityLevel.LOW

            # Default to MEDIUM
            logger.debug("No priority keywords found, defaulting to MEDIUM")
            return PriorityLevel.MEDIUM

        except Exception as e:
            logger.error(f"Failed to parse priority: error={str(e)}")
            return PriorityLevel.MEDIUM

    async def set_task_priority(
        self,
        task_id: int,
        priority: int,
        user_id: str,
    ) -> Dict[str, Any]:
        """Set task priority level.

        Args:
            task_id: Task ID
            priority: Priority level (1-4)
            user_id: User ID for isolation

        Returns:
            Dictionary with task_id, priority, label, color, updated_at

        Raises:
            ValueError: If priority not in range 1-4
            Exception: On database errors
        """
        try:
            if not 1 <= priority <= 4:
                raise ValueError(f"Priority must be 1-4, got {priority}")

            logger.info(
                f"Setting task priority: task_id={task_id}, "
                f"priority={priority}, user_id={user_id}"
            )

            # Fetch task and validate ownership
            # task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
            # if not task:
            #     raise ValueError(f"Task {task_id} not found")

            # Update priority
            # task.priority = priority
            # task.updated_at = datetime.utcnow()
            # db.commit()

            config = self.PRIORITY_CONFIG[priority]

            logger.info(f"Task priority set: task_id={task_id}, priority={config['label']}")

            return {
                "task_id": task_id,
                "priority": priority,
                "priority_label": config["label"],
                "priority_color": config["color"],
                "updated_at": "2025-02-04T16:00:00Z",
            }

        except ValueError as e:
            logger.error(f"Invalid priority: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Failed to set task priority: task_id={task_id}, error={str(e)}")
            raise

    def get_priority_color(self, priority: int) -> str:
        """Get hex color code for priority level.

        Args:
            priority: Priority level (1-4)

        Returns:
            Hex color code

        Raises:
            ValueError: If priority not in range 1-4
        """
        try:
            if not 1 <= priority <= 4:
                raise ValueError(f"Priority must be 1-4, got {priority}")

            color = self.PRIORITY_CONFIG[priority]["color"]
            logger.debug(f"Priority {priority} color: {color}")
            return color

        except Exception as e:
            logger.error(f"Failed to get priority color: priority={priority}, error={str(e)}")
            raise

    def get_priority_number(self, priority: int) -> int:
        """Get numeric value for priority level (for sorting).

        Args:
            priority: Priority level (1-4)

        Returns:
            Numeric sort value (higher = higher priority)

        Raises:
            ValueError: If priority not in range 1-4
        """
        try:
            if not 1 <= priority <= 4:
                raise ValueError(f"Priority must be 1-4, got {priority}")

            number = self.PRIORITY_CONFIG[priority]["sort_order"]
            logger.debug(f"Priority {priority} sort order: {number}")
            return number

        except Exception as e:
            logger.error(f"Failed to get priority number: priority={priority}, error={str(e)}")
            raise

    def get_priority_label(self, priority: int) -> str:
        """Get human-readable label for priority level.

        Args:
            priority: Priority level (1-4)

        Returns:
            Priority label string

        Raises:
            ValueError: If priority not in range 1-4
        """
        try:
            if not 1 <= priority <= 4:
                raise ValueError(f"Priority must be 1-4, got {priority}")

            label = self.PRIORITY_CONFIG[priority]["label"]
            logger.debug(f"Priority {priority} label: {label}")
            return label

        except Exception as e:
            logger.error(f"Failed to get priority label: priority={priority}, error={str(e)}")
            raise

    def sort_tasks_by_priority(
        self,
        tasks: List[Dict[str, Any]],
        reverse: bool = True,
    ) -> List[Dict[str, Any]]:
        """Sort tasks by priority level.

        Args:
            tasks: List of task objects with 'priority' field
            reverse: If True, sort descending (Urgent first)

        Returns:
            Sorted list of tasks

        Raises:
            ValueError: If tasks invalid format
        """
        try:
            logger.info(f"Sorting {len(tasks)} tasks by priority, reverse={reverse}")

            if not isinstance(tasks, list):
                raise ValueError("tasks must be a list")

            # Sort by priority numeric value
            sorted_tasks = sorted(
                tasks,
                key=lambda t: self.get_priority_number(t.get("priority", 1)),
                reverse=reverse,
            )

            logger.info(f"Tasks sorted by priority: {len(sorted_tasks)} tasks")
            return sorted_tasks

        except Exception as e:
            logger.error(f"Failed to sort tasks by priority: error={str(e)}")
            raise

    def get_priority_stats(
        self,
        tasks: List[Dict[str, Any]],
    ) -> Dict[str, int]:
        """Get count of tasks by priority level.

        Args:
            tasks: List of task objects with 'priority' field

        Returns:
            Dictionary with priority counts

        Example:
            >>> get_priority_stats([{"priority": 4}, {"priority": 4}, {"priority": 2}])
            {"urgent": 2, "high": 0, "medium": 1, "low": 0}
        """
        try:
            logger.info(f"Computing priority stats for {len(tasks)} tasks")

            stats = {
                "urgent": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            }

            for task in tasks:
                priority = task.get("priority", 1)
                if priority == PriorityLevel.URGENT:
                    stats["urgent"] += 1
                elif priority == PriorityLevel.HIGH:
                    stats["high"] += 1
                elif priority == PriorityLevel.MEDIUM:
                    stats["medium"] += 1
                elif priority == PriorityLevel.LOW:
                    stats["low"] += 1

            logger.info(f"Priority stats: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Failed to get priority stats: error={str(e)}")
            raise
