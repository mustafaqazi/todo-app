# Phase V Database Schema

## Schema Changes

### 1. Task Table - Enhanced

**Original Fields:**
- id (PK)
- user_id (indexed)
- title (varchar 200)
- description (text)
- completed (boolean)
- created_at (datetime)
- updated_at (datetime)

**New Phase V Fields:**
- priority (integer, nullable) - Priority level 1-4
- due_date (datetime, nullable) - Due date/time
- timezone (varchar 100) - Default "UTC"
- recurrence_pattern (varchar 50, nullable) - Pattern type
- recurrence_config (json, nullable) - Recurrence configuration
- recurrence_end_date (datetime, nullable) - End date for recurrence
- parent_task_id (integer, FK to task, nullable, indexed) - For recurring instances

**Indexes:**
```sql
CREATE INDEX idx_task_user_id ON task(user_id);
CREATE INDEX idx_task_parent_task_id ON task(parent_task_id);
```

**SQLModel Definition:**
```python
class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(sa_column=Column(String(255), nullable=False, index=True))
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    completed: bool = Field(default=False)
    priority: Optional[int] = Field(default=None, ge=1, le=4)
    due_date: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True))
    timezone: str = Field(default="UTC", sa_column=Column(String(100), nullable=False))
    recurrence_pattern: Optional[str] = Field(default=None, sa_column=Column(String(50), nullable=True))
    recurrence_config: Optional[dict] = Field(default=None, sa_column=Column(JSON, nullable=True))
    recurrence_end_date: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True))
    parent_task_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=True, index=True))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})
```

---

### 2. Reminder Table - New

**Purpose:** Store task reminders with type, timing, and scheduling info

**Columns:**
```sql
CREATE TABLE reminder (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    user_id VARCHAR(255) NOT NULL INDEX,
    task_id INTEGER NOT NULL INDEX,
    type VARCHAR(50) NOT NULL,  -- 'email', 'push', 'in_app'
    notify_before_minutes INTEGER NOT NULL,  -- 0-10080 (7 days)
    timezone VARCHAR(100) NOT NULL,  -- pytz timezone
    scheduled_time DATETIME,  -- Calculated: task.due_date - notify_before_minutes
    status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- 'pending', 'sent', 'failed'
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES task(id) ON DELETE CASCADE
);
```

**Indexes:**
```sql
CREATE INDEX idx_reminder_user_id ON reminder(user_id);
CREATE INDEX idx_reminder_task_id ON reminder(task_id);
CREATE INDEX idx_reminder_scheduled_time ON reminder(scheduled_time);
CREATE INDEX idx_reminder_status ON reminder(status);
```

**SQLModel Definition:**
```python
class Reminder(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(sa_column=Column(String(255), nullable=False, index=True))
    task_id: int = Field(sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=False, index=True))
    type: str = Field(sa_column=Column(String(50), nullable=False))  # email, push, in_app
    notify_before_minutes: int = Field(sa_column=Column(Integer, nullable=False))
    timezone: str = Field(default="UTC", sa_column=Column(String(100), nullable=False))
    scheduled_time: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True))
    status: str = Field(default="pending", sa_column=Column(String(50), nullable=False))
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, nullable=False, default=datetime.utcnow))
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, nullable=False, default=datetime.utcnow))
```

---

### 3. Tag Table - New

**Purpose:** Store user-created tags for task organization

**Columns:**
```sql
CREATE TABLE tag (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    user_id VARCHAR(255) NOT NULL INDEX,
    name VARCHAR(50) NOT NULL,
    color VARCHAR(7) NOT NULL DEFAULT '#808080',  -- Hex color code
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_tag_name (user_id, name)
);
```

**Indexes:**
```sql
CREATE INDEX idx_tag_user_id ON tag(user_id);
CREATE UNIQUE INDEX idx_tag_user_name ON tag(user_id, name);
```

**SQLModel Definition:**
```python
class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(sa_column=Column(String(255), nullable=False, index=True))
    name: str = Field(sa_column=Column(String(50), nullable=False))
    color: str = Field(default="#808080", sa_column=Column(String(7), nullable=False))
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, nullable=False, default=datetime.utcnow))
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, nullable=False, default=datetime.utcnow))
```

---

### 4. TaskTag Table - New (Junction)

**Purpose:** Many-to-many relationship between tasks and tags

**Columns:**
```sql
CREATE TABLE task_tag (
    task_id INTEGER PRIMARY KEY,
    tag_id INTEGER PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES task(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tag(id) ON DELETE CASCADE
);
```

**Indexes:**
```sql
CREATE INDEX idx_task_tag_task ON task_tag(task_id);
CREATE INDEX idx_task_tag_tag ON task_tag(tag_id);
```

**SQLModel Definition:**
```python
class TaskTag(SQLModel, table=True):
    task_id: int = Field(sa_column=Column(Integer, ForeignKey("task.id", ondelete="CASCADE"), nullable=False, primary_key=True, index=True))
    tag_id: int = Field(sa_column=Column(Integer, ForeignKey("tag.id", ondelete="CASCADE"), nullable=False, primary_key=True, index=True))
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, nullable=False, default=datetime.utcnow))
```

---

## Data Integrity

### Foreign Key Constraints

1. **Task.parent_task_id → Task.id**
   - ON DELETE CASCADE: Delete parent task deletes all recurring instances
   - ON UPDATE CASCADE: Maintain referential integrity

2. **Reminder.task_id → Task.id**
   - ON DELETE CASCADE: Delete task deletes all associated reminders
   - ON UPDATE CASCADE: Maintain referential integrity

3. **TaskTag.task_id → Task.id**
   - ON DELETE CASCADE: Delete task removes all tag assignments
   - ON UPDATE CASCADE: Maintain referential integrity

4. **TaskTag.tag_id → Tag.id**
   - ON DELETE CASCADE: Delete tag removes all task assignments
   - ON UPDATE CASCADE: Maintain referential integrity

### Unique Constraints

- **Tag.user_id + Tag.name**: Prevent duplicate tag names per user
  ```sql
  UNIQUE KEY unique_user_tag_name (user_id, name)
  ```

- **TaskTag.task_id + TaskTag.tag_id**: Prevent duplicate assignments (composite primary key)

---

## Query Patterns

### User Isolation
All queries include user_id filter to prevent cross-user data leaks:
```sql
SELECT * FROM task WHERE user_id = ? AND id = ?;
SELECT * FROM reminder WHERE user_id = ? AND id = ?;
SELECT * FROM tag WHERE user_id = ? AND id = ?;
```

### Tag Usage Count
Count how many tasks use each tag:
```sql
SELECT tag_id, COUNT(task_id) as usage_count
FROM task_tag
WHERE tag_id IN (SELECT id FROM tag WHERE user_id = ?)
GROUP BY tag_id;
```

### Recurring Task Instances
Get all instances of a recurring task:
```sql
SELECT * FROM task
WHERE (id = ? OR parent_task_id = ?)
AND user_id = ?
ORDER BY due_date ASC;
```

### Advanced Search
Multi-filter search with pagination:
```sql
SELECT * FROM task
WHERE user_id = ?
  AND (title ILIKE ? OR description ILIKE ?)  -- Full-text search
  AND completed = ?  -- Status filter
  AND priority = ?  -- Priority filter
  AND due_date >= ? AND due_date <= ?  -- Date range
ORDER BY due_date ASC
LIMIT ? OFFSET ?;
```

### Reminder Scheduling
Find reminders to send:
```sql
SELECT * FROM reminder
WHERE status = 'pending'
  AND scheduled_time <= NOW()
ORDER BY scheduled_time ASC;
```

---

## Migration Strategy (Alembic)

### Create Migration
```bash
alembic revision --autogenerate -m "Add Phase V fields: reminders, tags, recurrence"
```

### Migration Script Template
```python
def upgrade():
    # Add columns to task table
    op.add_column('task', sa.Column('priority', sa.Integer(), nullable=True))
    op.add_column('task', sa.Column('due_date', sa.DateTime(), nullable=True))
    op.add_column('task', sa.Column('timezone', sa.String(100), nullable=False, server_default='UTC'))
    op.add_column('task', sa.Column('recurrence_pattern', sa.String(50), nullable=True))
    op.add_column('task', sa.Column('recurrence_config', sa.JSON(), nullable=True))
    op.add_column('task', sa.Column('recurrence_end_date', sa.DateTime(), nullable=True))
    op.add_column('task', sa.Column('parent_task_id', sa.Integer(), nullable=True))

    # Create new tables
    op.create_table(
        'reminder',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(255), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('notify_before_minutes', sa.Integer(), nullable=False),
        sa.Column('timezone', sa.String(100), nullable=False),
        sa.Column('scheduled_time', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['task_id'], ['task.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_reminder_user_id', 'user_id'),
        sa.Index('idx_reminder_task_id', 'task_id'),
    )

    op.create_table(
        'tag',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(255), nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('color', sa.String(7), nullable=False, server_default='#808080'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'name', name='unique_user_tag_name'),
        sa.Index('idx_tag_user_id', 'user_id'),
    )

    op.create_table(
        'task_tag',
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['task_id'], ['task.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tag.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('task_id', 'tag_id'),
        sa.Index('idx_task_tag_task', 'task_id'),
        sa.Index('idx_task_tag_tag', 'tag_id'),
    )

def downgrade():
    # Drop new tables (reverse order)
    op.drop_table('task_tag')
    op.drop_table('tag')
    op.drop_table('reminder')

    # Drop new columns from task
    op.drop_column('task', 'parent_task_id')
    op.drop_column('task', 'recurrence_end_date')
    op.drop_column('task', 'recurrence_config')
    op.drop_column('task', 'recurrence_pattern')
    op.drop_column('task', 'timezone')
    op.drop_column('task', 'due_date')
    op.drop_column('task', 'priority')
```

---

## Performance Optimization

### Recommended Indexes

**High Priority (Create Immediately):**
- user_id on Task, Reminder, Tag (user isolation)
- task_id on Reminder, TaskTag (foreign keys)
- tag_id on TaskTag (foreign key)

**Medium Priority (For Production):**
- scheduled_time on Reminder (for reminder scheduling)
- priority on Task (for filtering)
- due_date on Task (for sorting)
- (user_id, created_at) on Task (for listing recent tasks)
- (user_id, completed) on Task (for status filtering)

**Low Priority (Based on Usage):**
- (user_id, priority) on Task (combined filter)
- status on Reminder (for reminder worker)

### Query Optimization Tips

1. **Pagination**: Always use LIMIT/OFFSET, not all-at-once loading
2. **Eager Loading**: Load related objects in single query where possible
3. **Index Coverage**: Ensure WHERE clause columns are indexed
4. **Full-Text Search**: Consider PostgreSQL pg_trgm for ILIKE performance
5. **Caching**: Cache tag lists (20-30 items per user), short TTL

### Typical Query Performance

| Query Type | Expected Time | Notes |
|------------|---------------|-------|
| Get task by ID (indexed) | <1ms | User isolation enforced |
| List user's tasks (100 items) | <5ms | LIMIT 100 OFFSET 0 |
| List tags with count | <10ms | JOIN with COUNT aggregate |
| Search tasks (full-text) | <50ms | May need full-text index for large datasets |
| Get reminders to send | <5ms | Efficient scheduled_time index |

---

## Data Retention & Cleanup

### Archive Strategy
- Keep reminders with status='sent' for 90 days (for audit)
- Archive old completed tasks after 1 year (optional)
- Keep recurring task history for audit trail

### Cleanup Queries
```sql
-- Archive old sent reminders
DELETE FROM reminder
WHERE status = 'sent'
AND updated_at < DATE_SUB(NOW(), INTERVAL 90 DAY);

-- Delete old recurrence instances (keeping parent)
DELETE FROM task
WHERE parent_task_id IS NOT NULL
AND completed = true
AND due_date < DATE_SUB(NOW(), INTERVAL 1 YEAR);
```

---

## Backup & Recovery

### Critical Data
1. User tasks (no duplicates, backup frequently)
2. Reminders (time-sensitive, ensure consistency)
3. Tags (low volume, include in standard backups)

### Recommended Backup Frequency
- Daily: Full database backup
- Hourly: Transaction logs (for point-in-time recovery)
- Weekly: Archive backups to cold storage

### Recovery Testing
- Test backup restore monthly
- Verify data integrity after restore
- Document RTO/RPO requirements
