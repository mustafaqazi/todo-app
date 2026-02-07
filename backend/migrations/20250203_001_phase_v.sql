-- ============================================================================
-- Phase V Advanced Features Schema Migration
-- Idempotent: Safe to run multiple times
-- Date: 2025-02-03
-- ============================================================================

BEGIN;

-- ===== Section A: Recurring Tasks & Due Dates =====

-- Add recurrence columns to tasks table (if not exists)
ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_pattern VARCHAR(50);

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_config JSONB DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS parent_task_id INTEGER DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_start_date DATE DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS recurrence_end_date DATE DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS due_at TIMESTAMP WITH TIME ZONE DEFAULT NULL;

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS timezone VARCHAR(50) DEFAULT 'UTC';

-- Add foreign key constraint for parent_task_id if not exists
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.table_constraints
    WHERE table_name = 'tasks' AND constraint_name = 'fk_parent_task_id'
  ) THEN
    ALTER TABLE tasks ADD CONSTRAINT fk_parent_task_id
      FOREIGN KEY (parent_task_id) REFERENCES tasks(id) ON DELETE CASCADE;
  END IF;
END $$;

-- Create indices for recurrence queries
CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence_pattern ON tasks(recurrence_pattern)
WHERE recurrence_pattern IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);

-- Recurrence instances tracking table
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL,
  parent_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_date DATE NOT NULL,
  status VARCHAR(50) DEFAULT 'GENERATED',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(parent_task_id, instance_date)
);

CREATE INDEX IF NOT EXISTS idx_recurrence_instances_parent_task_id
  ON recurrence_instances(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_instance_task_id
  ON recurrence_instances(instance_task_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_user_id
  ON recurrence_instances(user_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instances_status
  ON recurrence_instances(status);

-- ===== Section B: Reminders & Notifications =====

CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  type VARCHAR(50) NOT NULL,
  notify_before_minutes INTEGER NOT NULL DEFAULT 15,
  timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
  scheduled_time TIMESTAMP WITH TIME ZONE NOT NULL,
  triggered_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
  status VARCHAR(50) DEFAULT 'SCHEDULED',
  failure_reason VARCHAR(500) DEFAULT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_reminders_task_id ON reminders(task_id);
CREATE INDEX IF NOT EXISTS idx_reminders_user_id ON reminders(user_id);
CREATE INDEX IF NOT EXISTS idx_reminders_scheduled_time ON reminders(scheduled_time);
CREATE INDEX IF NOT EXISTS idx_reminders_status ON reminders(status);

CREATE TABLE IF NOT EXISTS notifications (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  reminder_id INTEGER REFERENCES reminders(id) ON DELETE CASCADE,
  type VARCHAR(50) NOT NULL,
  recipient VARCHAR(255) NOT NULL,
  status VARCHAR(50) DEFAULT 'PENDING',
  sent_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_task_id ON notifications(task_id);
CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(status);

-- ===== Section C: Priority & Tags =====

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS priority INT DEFAULT 1
CHECK (priority >= 1 AND priority <= 4);

CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority DESC);

-- Tags table
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL,
  name VARCHAR(255) NOT NULL,
  color VARCHAR(7) DEFAULT '#0066CC',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

CREATE INDEX IF NOT EXISTS idx_tags_user_id ON tags(user_id);

-- Task-Tags junction table
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (task_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_task_tags_task_id ON task_tags(task_id);
CREATE INDEX IF NOT EXISTS idx_task_tags_tag_id ON task_tags(tag_id);

-- ===== Section D: Search & Performance =====

ALTER TABLE IF EXISTS tasks
ADD COLUMN IF NOT EXISTS search_vector TSVECTOR;

-- Trigram indices for ILIKE search
CREATE INDEX IF NOT EXISTS idx_tasks_title_trgm ON tasks USING GIN(title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_trgm ON tasks USING GIN(description gin_trgm_ops);

-- Full-text search vector index
CREATE INDEX IF NOT EXISTS idx_tasks_search_vector ON tasks USING GIN(search_vector);

-- Additional performance indices
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_user_id_status ON tasks(user_id, status);

-- ===== Trigger: Update search_vector on insert/update =====

DROP TRIGGER IF EXISTS tasks_search_update ON tasks;
DROP FUNCTION IF EXISTS update_search_vector();

CREATE OR REPLACE FUNCTION update_search_vector()
RETURNS TRIGGER AS $$
BEGIN
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_search_update BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION update_search_vector();

-- ===== Verification =====

SELECT 'Migration successful. Phase V schema applied.' AS status;

COMMIT;
