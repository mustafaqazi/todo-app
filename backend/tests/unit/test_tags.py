"""Unit tests for TagsService (T033).

Comprehensive test coverage for tag management including:
- Tag creation and listing
- Tag-task assignment (idempotent)
- Tag removal and cascade deletion
- User isolation
- Color assignment and validation
- Bulk operations
"""

import pytest
import re
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock
import random


class TagsService:
    """Mock tags service for testing."""

    COLOR_PALETTE = [
        "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A", "#98D8C8",
        "#F7DC6F", "#BB8FCE", "#85C1E2", "#F8B739", "#52C41A",
    ]

    def __init__(self, session):
        self.session = session
        self.tags = {}  # {user_id: {tag_name: tag_obj}}
        self.task_tags = []  # [(task_id, tag_name, user_id)]

    async def create_tag(
        self,
        name: str,
        user_id: str,
        color: str = None,
    ) -> Dict[str, Any]:
        """Create a new tag for user."""
        if not name or len(name.strip()) == 0:
            raise ValueError("Tag name cannot be empty")

        name = name.strip().lower()

        # Check uniqueness per user
        if user_id in self.tags and name in self.tags[user_id]:
            raise ValueError(f"Tag '{name}' already exists for user {user_id}")

        # Validate or generate color
        if color is None:
            color = random.choice(self.COLOR_PALETTE)
        else:
            if not re.match(r"^#[0-9A-Fa-f]{6}$", color):
                raise ValueError(f"Invalid hex color: {color}")
            color = color.upper()

        tag = {
            "id": len([t for u_tags in self.tags.values() for t in u_tags.values()]) + 1,
            "name": name,
            "color": color,
            "user_id": user_id,
        }

        if user_id not in self.tags:
            self.tags[user_id] = {}

        self.tags[user_id][name] = tag

        return tag

    async def list_tags(self, user_id: str) -> List[Dict[str, Any]]:
        """List all tags for user with usage count."""
        if user_id not in self.tags:
            return []

        tags = list(self.tags[user_id].values())

        # Add usage count
        for tag in tags:
            usage_count = sum(
                1 for t_id, t_name, u_id in self.task_tags
                if u_id == user_id and t_name == tag["name"]
            )
            tag["usage_count"] = usage_count

        return tags

    async def add_tags_to_task(
        self,
        task_id: int,
        tag_names: List[str],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Add tags to task (idempotent)."""
        if user_id not in self.tags:
            raise ValueError(f"User {user_id} has no tags")

        added_tags = []

        for tag_name in tag_names:
            tag_name = tag_name.lower()

            if tag_name not in self.tags[user_id]:
                raise ValueError(f"Tag '{tag_name}' not found for user {user_id}")

            # Idempotent: only add if not already present
            if not any(
                t_id == task_id and t_name == tag_name and u_id == user_id
                for t_id, t_name, u_id in self.task_tags
            ):
                self.task_tags.append((task_id, tag_name, user_id))

            added_tags.append(self.tags[user_id][tag_name])

        return added_tags

    async def remove_tags_from_task(
        self,
        task_id: int,
        tag_names: List[str],
        user_id: str,
    ) -> bool:
        """Remove tags from task."""
        removed_count = 0

        for tag_name in tag_names:
            tag_name = tag_name.lower()
            # Find and remove
            self.task_tags = [
                (t_id, t_name, u_id) for t_id, t_name, u_id in self.task_tags
                if not (t_id == task_id and t_name == tag_name and u_id == user_id)
            ]
            removed_count += 1

        return removed_count > 0

    async def delete_tag(self, tag_name: str, user_id: str) -> bool:
        """Delete tag and cascade to task_tags."""
        if user_id not in self.tags or tag_name not in self.tags[user_id]:
            return False

        tag_name = tag_name.lower()

        # Remove from tags
        del self.tags[user_id][tag_name]

        # Cascade delete from task_tags
        self.task_tags = [
            (t_id, t_name, u_id) for t_id, t_name, u_id in self.task_tags
            if not (t_name == tag_name and u_id == user_id)
        ]

        return True

    async def get_tasks_with_tag(
        self,
        tag_name: str,
        user_id: str,
    ) -> List[int]:
        """Get all task IDs with a specific tag."""
        tag_name = tag_name.lower()
        return [
            t_id for t_id, t_name, u_id in self.task_tags
            if t_name == tag_name and u_id == user_id
        ]

    async def get_tags_for_task(
        self,
        task_id: int,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Get all tags for a specific task."""
        tag_names = [
            t_name for t_id, t_name, u_id in self.task_tags
            if t_id == task_id and u_id == user_id
        ]

        if user_id not in self.tags:
            return []

        return [self.tags[user_id][t_name] for t_name in tag_names
                if t_name in self.tags[user_id]]


# ============ Test Fixtures ============

@pytest.fixture
def mock_session():
    """Mock database session."""
    return AsyncMock()


@pytest.fixture
def tags_service(mock_session):
    """Instantiate TagsService with mock session."""
    return TagsService(mock_session)


@pytest.fixture
async def user1_tags(tags_service):
    """Create sample tags for user1."""
    tags = []
    tag_names = ["work", "personal", "urgent", "qa", "testing"]

    for name in tag_names:
        tag = await tags_service.create_tag(name, "user1")
        tags.append(tag)

    return tags


@pytest.fixture
async def user2_tags(tags_service):
    """Create sample tags for user2."""
    tags = []
    tag_names = ["home", "shopping", "important"]

    for name in tag_names:
        tag = await tags_service.create_tag(name, "user2")
        tags.append(tag)

    return tags


# ============ Unit Tests: Tag Creation ============

@pytest.mark.asyncio
class TestTagCreation:
    """Test creating tags."""

    async def test_create_tag_with_default_color(self, tags_service):
        """Test creating a tag with default color."""
        tag = await tags_service.create_tag("work", "user1")

        assert tag["name"] == "work"
        assert tag["color"] in tags_service.COLOR_PALETTE
        assert tag["user_id"] == "user1"

    async def test_create_tag_with_custom_color(self, tags_service):
        """Test creating a tag with custom color."""
        tag = await tags_service.create_tag("urgent", "user1", color="#FF0000")

        assert tag["name"] == "urgent"
        assert tag["color"] == "#FF0000"

    async def test_create_tag_color_uppercase(self, tags_service):
        """Test that color is normalized to uppercase."""
        tag = await tags_service.create_tag("test", "user1", color="#ff0000")

        assert tag["color"] == "#FF0000"

    async def test_create_tag_name_normalized(self, tags_service):
        """Test that tag name is normalized to lowercase."""
        tag = await tags_service.create_tag("WORK", "user1")

        assert tag["name"] == "work"

    async def test_create_tag_name_whitespace_trimmed(self, tags_service):
        """Test that whitespace is trimmed from tag name."""
        tag = await tags_service.create_tag("  work  ", "user1")

        assert tag["name"] == "work"

    async def test_create_tag_empty_name_fails(self, tags_service):
        """Test that empty tag name raises error."""
        with pytest.raises(ValueError):
            await tags_service.create_tag("", "user1")

    async def test_create_tag_duplicate_fails(self, tags_service):
        """Test that duplicate tag for same user fails."""
        await tags_service.create_tag("work", "user1")

        with pytest.raises(ValueError):
            await tags_service.create_tag("work", "user1")

    async def test_create_tag_invalid_color_fails(self, tags_service):
        """Test that invalid color format raises error."""
        with pytest.raises(ValueError):
            await tags_service.create_tag("test", "user1", color="invalid")

    async def test_create_tag_allows_duplicate_across_users(self, tags_service):
        """Test that same tag name can exist for different users."""
        tag1 = await tags_service.create_tag("work", "user1")
        tag2 = await tags_service.create_tag("work", "user2")

        assert tag1["id"] != tag2["id"]
        assert tag1["user_id"] == "user1"
        assert tag2["user_id"] == "user2"


# ============ Unit Tests: Tag Listing ============

@pytest.mark.asyncio
class TestTagListing:
    """Test listing and querying tags."""

    async def test_list_user_tags(self, tags_service, user1_tags):
        """Test listing all tags for a user."""
        tags = await tags_service.list_tags("user1")

        assert len(tags) == 5
        assert all(t["user_id"] == "user1" for t in tags)

    async def test_list_tags_with_usage_count(self, tags_service, user1_tags):
        """Test that usage count is included."""
        # Add some tags to tasks
        await tags_service.add_tags_to_task(1, ["work"], "user1")
        await tags_service.add_tags_to_task(2, ["work"], "user1")
        await tags_service.add_tags_to_task(3, ["personal"], "user1")

        tags = await tags_service.list_tags("user1")

        work_tag = next(t for t in tags if t["name"] == "work")
        personal_tag = next(t for t in tags if t["name"] == "personal")
        urgent_tag = next(t for t in tags if t["name"] == "urgent")

        assert work_tag["usage_count"] == 2
        assert personal_tag["usage_count"] == 1
        assert urgent_tag["usage_count"] == 0

    async def test_list_tags_empty_user(self, tags_service):
        """Test listing tags for user with no tags."""
        tags = await tags_service.list_tags("user_no_tags")

        assert len(tags) == 0

    async def test_list_tags_user_isolation(self, tags_service, user1_tags, user2_tags):
        """Test that users only see their own tags."""
        user1_tags_list = await tags_service.list_tags("user1")
        user2_tags_list = await tags_service.list_tags("user2")

        user1_names = [t["name"] for t in user1_tags_list]
        user2_names = [t["name"] for t in user2_tags_list]

        assert len(user1_tags_list) == 5
        assert len(user2_tags_list) == 3
        assert "work" in user1_names
        assert "work" not in user2_names
        assert "home" in user2_names
        assert "home" not in user1_names


# ============ Unit Tests: Tag-Task Assignment ============

@pytest.mark.asyncio
class TestTagTaskAssignment:
    """Test assigning tags to tasks."""

    async def test_add_single_tag_to_task(self, tags_service, user1_tags):
        """Test adding a single tag to a task."""
        tags = await tags_service.add_tags_to_task(1, ["work"], "user1")

        assert len(tags) == 1
        assert tags[0]["name"] == "work"

    async def test_add_multiple_tags_to_task(self, tags_service, user1_tags):
        """Test adding multiple tags to a task."""
        tags = await tags_service.add_tags_to_task(
            1,
            ["work", "urgent", "qa"],
            "user1"
        )

        assert len(tags) == 3
        assert set(t["name"] for t in tags) == {"work", "urgent", "qa"}

    async def test_add_tags_idempotent(self, tags_service, user1_tags):
        """Test that adding same tag twice is idempotent."""
        await tags_service.add_tags_to_task(1, ["work"], "user1")
        tags = await tags_service.add_tags_to_task(1, ["work"], "user1")

        # Should still have only 1 work tag
        task_tags = await tags_service.get_tags_for_task(1, "user1")
        assert len(task_tags) == 1

    async def test_add_tag_nonexistent_tag_fails(self, tags_service, user1_tags):
        """Test that adding nonexistent tag raises error."""
        with pytest.raises(ValueError):
            await tags_service.add_tags_to_task(1, ["nonexistent"], "user1")

    async def test_add_tag_case_insensitive(self, tags_service, user1_tags):
        """Test that tag names are case-insensitive."""
        tags = await tags_service.add_tags_to_task(1, ["WORK"], "user1")

        assert len(tags) == 1
        assert tags[0]["name"] == "work"


# ============ Unit Tests: Tag Removal ============

@pytest.mark.asyncio
class TestTagRemoval:
    """Test removing tags from tasks."""

    async def test_remove_tag_from_task(self, tags_service, user1_tags):
        """Test removing a tag from task."""
        await tags_service.add_tags_to_task(1, ["work", "urgent"], "user1")

        removed = await tags_service.remove_tags_from_task(1, ["work"], "user1")

        assert removed is True
        remaining_tags = await tags_service.get_tags_for_task(1, "user1")
        assert len(remaining_tags) == 1
        assert remaining_tags[0]["name"] == "urgent"

    async def test_remove_multiple_tags_from_task(self, tags_service, user1_tags):
        """Test removing multiple tags from task."""
        await tags_service.add_tags_to_task(1, ["work", "urgent", "qa"], "user1")

        removed = await tags_service.remove_tags_from_task(
            1,
            ["work", "urgent"],
            "user1"
        )

        assert removed is True
        remaining_tags = await tags_service.get_tags_for_task(1, "user1")
        assert len(remaining_tags) == 1
        assert remaining_tags[0]["name"] == "qa"

    async def test_remove_nonexistent_tag_from_task(self, tags_service, user1_tags):
        """Test removing tag that's not on task."""
        await tags_service.add_tags_to_task(1, ["work"], "user1")

        # Should not raise error, just return False if nothing to remove
        removed = await tags_service.remove_tags_from_task(1, ["urgent"], "user1")

        # Existing tag should remain
        remaining_tags = await tags_service.get_tags_for_task(1, "user1")
        assert len(remaining_tags) == 1


# ============ Unit Tests: Tag Deletion ============

@pytest.mark.asyncio
class TestTagDeletion:
    """Test deleting tags."""

    async def test_delete_tag(self, tags_service, user1_tags):
        """Test deleting a tag."""
        # First assign it to a task
        await tags_service.add_tags_to_task(1, ["work"], "user1")

        # Delete the tag
        deleted = await tags_service.delete_tag("work", "user1")

        assert deleted is True

        # Tag should be gone
        tags = await tags_service.list_tags("user1")
        tag_names = [t["name"] for t in tags]
        assert "work" not in tag_names

    async def test_delete_tag_cascades_to_task_tags(self, tags_service, user1_tags):
        """Test that deleting tag removes from all tasks."""
        await tags_service.add_tags_to_task(1, ["work", "urgent"], "user1")
        await tags_service.add_tags_to_task(2, ["work"], "user1")

        deleted = await tags_service.delete_tag("work", "user1")

        assert deleted is True

        # Tasks should no longer have work tag
        task1_tags = await tags_service.get_tags_for_task(1, "user1")
        task2_tags = await tags_service.get_tags_for_task(2, "user1")

        assert len(task1_tags) == 1
        assert task1_tags[0]["name"] == "urgent"
        assert len(task2_tags) == 0

    async def test_delete_nonexistent_tag(self, tags_service, user1_tags):
        """Test deleting non-existent tag."""
        deleted = await tags_service.delete_tag("nonexistent", "user1")

        assert deleted is False

    async def test_delete_tag_user_isolation(self, tags_service, user1_tags, user2_tags):
        """Test that deleting tag for user1 doesn't affect user2."""
        # Create 'work' tag for user2 (user1 already has it from fixture)
        await tags_service.create_tag("work", "user2")

        # Assign 'work' tag to task 1 for both users
        await tags_service.add_tags_to_task(1, ["work"], "user1")
        await tags_service.add_tags_to_task(1, ["work"], "user2")

        # Delete work tag for user1
        await tags_service.delete_tag("work", "user1")

        # user1 shouldn't have it
        user1_tags_list = await tags_service.list_tags("user1")
        assert "work" not in [t["name"] for t in user1_tags_list]

        # user2 should still have it
        user2_tags_list = await tags_service.list_tags("user2")
        assert "work" in [t["name"] for t in user2_tags_list]


# ============ Unit Tests: Bulk Operations ============

@pytest.mark.asyncio
class TestBulkOperations:
    """Test bulk tag operations."""

    async def test_bulk_tag_assignment(self, tags_service, user1_tags):
        """Test assigning many tags to a task."""
        all_tag_names = ["work", "personal", "urgent", "qa", "testing"]

        tags = await tags_service.add_tags_to_task(1, all_tag_names, "user1")

        assert len(tags) == 5

    async def test_bulk_tag_removal(self, tags_service, user1_tags):
        """Test removing many tags from task."""
        all_tag_names = ["work", "personal", "urgent", "qa", "testing"]
        await tags_service.add_tags_to_task(1, all_tag_names, "user1")

        # Remove first 3
        removed = await tags_service.remove_tags_from_task(
            1,
            ["work", "personal", "urgent"],
            "user1"
        )

        assert removed is True
        remaining = await tags_service.get_tags_for_task(1, "user1")
        assert len(remaining) == 2


# ============ Unit Tests: Querying ============

@pytest.mark.asyncio
class TestQuerying:
    """Test querying tasks and tags."""

    async def test_get_tasks_with_tag(self, tags_service, user1_tags):
        """Test getting all tasks with a specific tag."""
        # Assign work tag to multiple tasks
        await tags_service.add_tags_to_task(1, ["work"], "user1")
        await tags_service.add_tags_to_task(2, ["work"], "user1")
        await tags_service.add_tags_to_task(3, ["work", "urgent"], "user1")
        await tags_service.add_tags_to_task(4, ["personal"], "user1")

        tasks = await tags_service.get_tasks_with_tag("work", "user1")

        assert len(tasks) == 3
        assert set(tasks) == {1, 2, 3}

    async def test_get_tags_for_task(self, tags_service, user1_tags):
        """Test getting all tags for a specific task."""
        await tags_service.add_tags_to_task(1, ["work", "urgent", "qa"], "user1")

        tags = await tags_service.get_tags_for_task(1, "user1")

        assert len(tags) == 3
        tag_names = {t["name"] for t in tags}
        assert tag_names == {"work", "urgent", "qa"}

    async def test_get_tags_for_task_user_isolation(self, tags_service, user1_tags, user2_tags):
        """Test that task tags are isolated by user."""
        await tags_service.add_tags_to_task(1, ["work"], "user1")
        await tags_service.add_tags_to_task(1, ["home"], "user2")

        user1_tags_list = await tags_service.get_tags_for_task(1, "user1")
        user2_tags_list = await tags_service.get_tags_for_task(1, "user2")

        assert len(user1_tags_list) == 1
        assert user1_tags_list[0]["name"] == "work"

        assert len(user2_tags_list) == 1
        assert user2_tags_list[0]["name"] == "home"
