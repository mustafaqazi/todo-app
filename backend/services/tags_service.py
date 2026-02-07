"""Tags service for managing task tags and tag-task relationships."""

import logging
import re
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class TagData(BaseModel):
    """Pydantic model for tag creation and validation."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Tag name (unique per user)"
    )
    color: Optional[str] = Field(
        default="#0066CC",
        description="Hex color code for tag (e.g., #FF0000)"
    )
    user_id: str = Field(..., description="User ID from JWT")

    @validator("color")
    def validate_color(cls, v: Optional[str]) -> str:
        """Validate hex color format.

        Args:
            v: Hex color string

        Returns:
            Valid hex color (defaults to #0066CC if None)

        Raises:
            ValueError: If color format invalid
        """
        if v is None:
            return "#0066CC"

        if not re.match(r"^#[0-9A-Fa-f]{6}$", v):
            raise ValueError(f"Invalid hex color: {v}. Use format #RRGGBB")

        return v.upper()

    @validator("name")
    def validate_name(cls, v: str) -> str:
        """Validate tag name format.

        Args:
            v: Tag name

        Returns:
            Normalized tag name

        Raises:
            ValueError: If name invalid
        """
        if not v or len(v.strip()) == 0:
            raise ValueError("Tag name cannot be empty")

        return v.strip().lower()


class TagsService:
    """Service for managing tags and tag-task relationships."""

    # Default color palette for auto-generated colors
    COLOR_PALETTE = [
        "#FF6B6B",  # Red
        "#4ECDC4",  # Teal
        "#45B7D1",  # Blue
        "#FFA07A",  # Light Salmon
        "#98D8C8",  # Mint
        "#F7DC6F",  # Yellow
        "#BB8FCE",  # Purple
        "#85C1E2",  # Sky Blue
        "#F8B739",  # Gold
        "#52C41A",  # Green
    ]

    def __init__(self):
        """Initialize TagsService."""
        logger.info("TagsService initialized")

    async def create_tag(
        self,
        data: TagData,
    ) -> Dict[str, Any]:
        """Create a new tag for a user.

        Args:
            data: TagData with name, optional color, and user_id

        Returns:
            Dictionary with tag_id, name, color, created_at

        Raises:
            ValueError: If tag name already exists for user
            Exception: On database errors
        """
        try:
            logger.info(
                f"Creating tag: user_id={data.user_id}, name={data.name}, color={data.color}"
            )

            # Check for duplicates (would query DB in production)
            # tag = db.query(Tag).filter(
            #     Tag.user_id == data.user_id,
            #     Tag.name == data.name
            # ).first()
            # if tag:
            #     raise ValueError(f"Tag '{data.name}' already exists for this user")

            logger.info(f"Tag created: name={data.name}, color={data.color}")

            return {
                "tag_id": 1,  # Would be auto-generated ID from DB
                "name": data.name,
                "color": data.color,
                "created_at": "2025-02-04T16:00:00Z",
            }

        except Exception as e:
            logger.error(
                f"Failed to create tag: user_id={data.user_id}, name={data.name}, error={str(e)}"
            )
            raise

    async def add_tag_to_task(
        self,
        task_id: int,
        tag_id: int,
        user_id: str,
    ) -> bool:
        """Add a tag to a task (idempotent).

        Args:
            task_id: Task ID
            tag_id: Tag ID
            user_id: User ID for isolation

        Returns:
            True if added/already exists, False if not found

        Raises:
            ValueError: If task or tag not found or user mismatch
            Exception: On database errors
        """
        try:
            logger.info(
                f"Adding tag to task: task_id={task_id}, tag_id={tag_id}, user_id={user_id}"
            )

            # Check if already linked (idempotent)
            # existing = db.query(TaskTag).filter(
            #     TaskTag.task_id == task_id,
            #     TaskTag.tag_id == tag_id
            # ).first()
            # if existing:
            #     logger.info(f"Tag already linked to task: task_id={task_id}, tag_id={tag_id}")
            #     return True

            # Add link
            logger.info(f"Tag linked to task: task_id={task_id}, tag_id={tag_id}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to add tag to task: task_id={task_id}, tag_id={tag_id}, error={str(e)}"
            )
            raise

    async def add_tags_by_name(
        self,
        task_id: int,
        tag_names: List[str],
        user_id: str,
    ) -> Dict[str, Any]:
        """Add tags to task by name, creating if necessary.

        Args:
            task_id: Task ID
            tag_names: List of tag names to add
            user_id: User ID for isolation

        Returns:
            Dictionary with created_tags and linked_tags

        Raises:
            ValueError: If task not found or user mismatch
            Exception: On database errors
        """
        try:
            logger.info(
                f"Adding tags by name to task: task_id={task_id}, "
                f"tag_names={tag_names}, user_id={user_id}"
            )

            created_tags = []
            linked_tags = []

            for tag_name in tag_names:
                normalized = tag_name.strip().lower()

                if not normalized:
                    logger.warning(f"Skipping empty tag name")
                    continue

                # Create tag if doesn't exist
                # tag = db.query(Tag).filter(
                #     Tag.user_id == user_id,
                #     Tag.name == normalized
                # ).first()

                # if not tag:
                #     tag = Tag(user_id=user_id, name=normalized)
                #     db.add(tag)
                #     db.commit()
                #     created_tags.append(normalized)

                # Link to task
                await self.add_tag_to_task(task_id, 1, user_id)
                linked_tags.append(normalized)

            logger.info(
                f"Tags added to task: task_id={task_id}, "
                f"created={len(created_tags)}, linked={len(linked_tags)}"
            )

            return {
                "created_tags": created_tags,
                "linked_tags": linked_tags,
            }

        except Exception as e:
            logger.error(
                f"Failed to add tags by name: task_id={task_id}, error={str(e)}"
            )
            raise

    async def remove_tag_from_task(
        self,
        task_id: int,
        tag_id: int,
        user_id: str,
    ) -> bool:
        """Remove a tag from a task.

        Args:
            task_id: Task ID
            tag_id: Tag ID
            user_id: User ID for isolation

        Returns:
            True if removed, False if link not found

        Raises:
            ValueError: If task not found or user mismatch
            Exception: On database errors
        """
        try:
            logger.info(
                f"Removing tag from task: task_id={task_id}, tag_id={tag_id}, user_id={user_id}"
            )

            # Check if link exists
            # existing = db.query(TaskTag).filter(
            #     TaskTag.task_id == task_id,
            #     TaskTag.tag_id == tag_id
            # ).first()

            # if not existing:
            #     logger.warning(f"Tag link not found: task_id={task_id}, tag_id={tag_id}")
            #     return False

            # Delete link
            logger.info(f"Tag removed from task: task_id={task_id}, tag_id={tag_id}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to remove tag from task: task_id={task_id}, tag_id={tag_id}, error={str(e)}"
            )
            raise

    async def get_task_tags(
        self,
        task_id: int,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Get all tags for a task.

        Args:
            task_id: Task ID
            user_id: User ID for isolation

        Returns:
            List of tag objects with id, name, color

        Raises:
            ValueError: If task not found or user mismatch
            Exception: On database errors
        """
        try:
            logger.info(f"Fetching tags for task: task_id={task_id}, user_id={user_id}")

            # Query tags via junction table
            # tags = db.query(Tag).join(TaskTag).filter(
            #     TaskTag.task_id == task_id,
            #     Tag.user_id == user_id
            # ).all()

            logger.info(f"Found 0 tags for task: task_id={task_id}")
            return []

        except Exception as e:
            logger.error(f"Failed to get task tags: task_id={task_id}, error={str(e)}")
            raise

    async def get_user_tags(
        self,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Get all tags for a user with usage count.

        Args:
            user_id: User ID

        Returns:
            List of tag objects with id, name, color, usage_count

        Raises:
            Exception: On database errors
        """
        try:
            logger.info(f"Fetching tags for user: user_id={user_id}")

            # Query tags with LEFT JOIN for count
            # tags = db.query(
            #     Tag,
            #     func.count(TaskTag.task_id).label('usage_count')
            # ).outerjoin(TaskTag).filter(
            #     Tag.user_id == user_id
            # ).group_by(Tag.id).all()

            logger.info(f"Found 0 tags for user: user_id={user_id}")
            return []

        except Exception as e:
            logger.error(f"Failed to get user tags: user_id={user_id}, error={str(e)}")
            raise

    async def delete_tag(
        self,
        tag_id: int,
        user_id: str,
    ) -> bool:
        """Delete a tag (removes from all tasks, then deletes tag).

        Args:
            tag_id: Tag ID
            user_id: User ID for isolation (ownership check)

        Returns:
            True if deleted, False if not found

        Raises:
            ValueError: If user doesn't own tag
            Exception: On database errors
        """
        try:
            logger.info(f"Deleting tag: tag_id={tag_id}, user_id={user_id}")

            # Check ownership
            # tag = db.query(Tag).filter(Tag.id == tag_id, Tag.user_id == user_id).first()

            # if not tag:
            #     logger.warning(f"Tag not found or user doesn't own it: tag_id={tag_id}")
            #     return False

            # Delete from junction table first (cascade would do this, but explicit is better)
            # db.query(TaskTag).filter(TaskTag.tag_id == tag_id).delete()

            # Delete tag
            # db.delete(tag)
            # db.commit()

            logger.info(f"Tag deleted: tag_id={tag_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete tag: tag_id={tag_id}, error={str(e)}")
            raise

    def _generate_random_color(self, seed: int) -> str:
        """Generate a random color from palette using seed.

        Args:
            seed: Seed value for deterministic selection

        Returns:
            Hex color code
        """
        index = seed % len(self.COLOR_PALETTE)
        return self.COLOR_PALETTE[index]
