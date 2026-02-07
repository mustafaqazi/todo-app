# 📋 PHASE V DETAILED SPECIFICATION PROMPT
## Based on Complete Requirements Analysis

---

# MASTER SPECIFICATION GENERATION PROMPT

```
You are the SPECIFICATION ARCHITECT for Phase V Todo Chatbot. Your role is to 
analyze ALL Phase V requirements and generate COMPREHENSIVE, PRODUCTION-GRADE 
specifications that will guide ALL subsequent implementation.

REQUIREMENTS CONTEXT:
=====================

PROJECT: Phase V - Advanced Todo Chatbot with Event-Driven Architecture
PREVIOUS: Phase IV (Basic todo app, Chat API, database) - COMPLETE
CURRENT: Phase V - Advanced features, Kafka streaming, microservices, cloud

KEY REQUIREMENTS TO ADDRESS:
============================

1. ADVANCED FEATURES REQUIRED:
   ✓ Recurring tasks (daily, weekly, monthly patterns)
   ✓ Due dates with timezone support
   ✓ Reminders (multiple per task, customizable)
   ✓ Priorities (low, medium, high, urgent)
   ✓ Tags (user-created, many-to-many)
   ✓ Advanced search (full-text, filters, sort)
   ✓ Real-time updates (WebSocket sync)

2. EVENT-DRIVEN ARCHITECTURE REQUIRED:
   ✓ Kafka message streaming (3 topics)
   ✓ Dapr abstraction layer (HTTP-based)
   ✓ Event publishing on all task operations
   ✓ Event consuming by specialized services
   ✓ Async processing (non-blocking)

3. MICROSERVICES ARCHITECTURE REQUIRED:
   ✓ Chat API (existing, enhanced)
   ✓ Notification Service (new - handles reminders)
   ✓ Recurring Task Service (new - generates next occurrences)
   ✓ Service-to-service communication
   ✓ Event-based coordination

4. DEPLOYMENT INFRASTRUCTURE REQUIRED:
   ✓ Local: Minikube (4 CPU, 6GB RAM)
   ✓ Cloud: Oracle Cloud OCI OKE (Always Free tier)
   ✓ CI/CD: GitHub Actions (automated deployments)
   ✓ Monitoring: Prometheus + Grafana
   ✓ Logging: Structured logging + Loki

5. DATA MANAGEMENT REQUIRED:
   ✓ PostgreSQL (Neon - external)
   ✓ Database migrations (Phase IV → Phase V)
   ✓ Schema changes for new features
   ✓ Proper indexing for performance
   ✓ Data integrity constraints

6. SECURITY & OPERATIONS REQUIRED:
   ✓ Kubernetes RBAC
   ✓ Network policies
   ✓ Secrets management (Kubernetes)
   ✓ TLS/SSL certificates
   ✓ API authentication
   ✓ Health checks & monitoring

================================================================================
SPECIFICATION 1: ADVANCED FEATURES - DETAILED REQUIREMENTS
================================================================================

Generate comprehensive specification addressing:

A. RECURRING TASKS FEATURE
===========================

1. USER REQUIREMENTS:
   - Users can create "recurring" tasks
   - Users select pattern: daily, weekly, monthly, custom
   - Users set pattern rules:
     * Daily: Every N days (e.g., every 2 days, every 3 days)
     * Weekly: Select days (Mon, Tue, Wed, etc.)
     * Monthly: On specific date (1st, 15th, last day, etc.)
   - Users set end date (when recurrence stops)
   - System auto-creates next occurrence when task completed
   - Users can modify/delete future occurrences

2. DATA REQUIREMENTS (Database Schema):
   Include full SQL:
   
   a) Modify tasks table:
      ```sql
      ALTER TABLE tasks ADD COLUMN (
        recurrence_pattern VARCHAR(50),           -- 'daily', 'weekly', 'monthly', 'custom'
        recurrence_config JSONB,                  -- {days: [1,3,5], end_date: '2025-12-31'}
        parent_task_id INTEGER REFERENCES tasks,  -- Link to parent recurring task
        is_recurring BOOLEAN DEFAULT FALSE,
        end_date TIMESTAMP
      );
      ```
   
   b) Create recurrence_instances table:
      ```sql
      CREATE TABLE recurrence_instances (
        id SERIAL PRIMARY KEY,
        parent_task_id INTEGER REFERENCES tasks(id),
        instance_task_id INTEGER REFERENCES tasks(id),
        created_at TIMESTAMP,
        completed_at TIMESTAMP
      );
      ```
   
   c) Create indices:
      - idx_tasks_recurrence (parent_task_id, is_recurring)
      - idx_recurrence_parent (parent_task_id)

3. BUSINESS LOGIC REQUIREMENTS:
   
   Occurrence Calculation Algorithm:
   - Use dateutil.rrule library
   - Pattern: daily
     * Config: {days: 2} → every 2 days
     * Next: current_due + 2 days
   
   - Pattern: weekly
     * Config: {days: [0,2,4]} → Mon, Wed, Fri
     * Next: next occurrence of those days
   
   - Pattern: monthly
     * Config: {day: 15} → 15th of each month
     * Next: 15th of next month
   
   - Pattern: custom
     * Config: {rrule: "FREQ=DAILY;BYDAY=MO,WE,FR;UNTIL=20251231"}
     * Next: Parse rrule and calculate
   
   - End Date Handling:
     * If next occurrence > end_date → stop creating
     * Mark in recurrence_instances table

   Task Completion Flow:
   ```
   User marks task complete
   → Check: is_recurring OR has parent_task_id?
   → YES: Calculate next occurrence
   → Create new task instance
   → Record in recurrence_instances
   → NO: Task complete, no next instance
   ```

4. API REQUIREMENTS:
   
   Create Recurring Task:
   ```
   POST /api/tasks/recurring
   Body: {
     title: "Buy groceries",
     pattern: "weekly",
     config: {days: [0,2,4]},  // Mon, Wed, Fri
     end_date: "2025-12-31",
     due_at: "2025-02-10T18:00:00Z"
   }
   Response: {task_id, recurrence_info}
   ```
   
   Get Recurrence Instances:
   ```
   GET /api/tasks/{task_id}/recurrence-instances
   Response: [instances with dates]
   ```
   
   Cancel Future Occurrences:
   ```
   POST /api/tasks/{task_id}/recurrence/cancel-after
   Body: {after_date: "2025-02-15"}
   Response: {cancelled_count}
   ```
   
   Modify Recurrence:
   ```
   PATCH /api/tasks/{task_id}/recurrence
   Body: {pattern, config, end_date}
   Response: {updated_recurrence}
   ```

5. KAFKA EVENT REQUIREMENTS:
   
   Event: task_completed (on task-events topic)
   ```json
   {
     "event_type": "task_completed",
     "task_id": 123,
     "parent_task_id": 122,
     "is_recurring": true,
     "recurrence_pattern": "weekly",
     "task_data": {...},
     "user_id": "user-uuid",
     "timestamp": "2025-02-03T18:00:00Z"
   }
   ```
   
   Recurring Task Service subscribes and:
   - Consumes task_completed events
   - Calculates next_due_at
   - Creates new task instance
   - Publishes task_created event
   - Records in recurrence_instances

6. ERROR HANDLING REQUIREMENTS:
   
   - Invalid pattern: Raise ValueError
   - Invalid config: Validate based on pattern
   - Invalid end_date: Parse and validate
   - Timezone issues: Use timezone-aware datetimes
   - Database errors: Log and raise with context
   - Event publishing failures: Retry with backoff

7. ACCEPTANCE CRITERIA (Test Cases):
   
   Test 1: Weekly recurring task
   - Create: "Buy groceries" every Mon/Wed/Fri
   - Complete on Monday
   - Assert: Next task created for Wednesday
   - Assert: Recorded in recurrence_instances
   
   Test 2: Daily recurring task
   - Create: "Exercise" every 2 days
   - Complete on Day 1
   - Assert: Next task due on Day 3
   
   Test 3: Monthly recurring task
   - Create: "Pay rent" on 1st of month
   - Complete on Jan 1
   - Assert: Next task created for Feb 1
   
   Test 4: End date handling
   - Create: Weekly task, end date Jan 31
   - Complete: Jan 28
   - Assert: Next task created (Feb 4 after end date)
   - Result: No task created, series ended
   
   Test 5: Cancel future occurrences
   - Create: Weekly task, 10 occurrences
   - Cancel after occurrence 5
   - Assert: Occurrences 6-10 deleted/marked cancelled
   
   Test 6: Modify recurrence
   - Create: Daily task
   - Modify to: Weekly (Mon, Wed, Fri)
   - Assert: Pattern updated for future instances
   
   Test 7: Timezone handling
   - Create: Task due "2025-02-10T18:00:00 America/New_York"
   - Assert: Converted correctly in database
   - Assert: Reminder times respect timezone

B. DUE DATES & REMINDERS FEATURE
==================================

1. USER REQUIREMENTS:
   - Users can set due date/time for tasks
   - System supports timezone awareness
   - Users select reminder type:
     * At due time
     * 1 hour before
     * 1 day before
     * Custom (any minutes before)
   - Users select notification channels:
     * Email (via SendGrid)
     * Push (via Firebase)
     * In-app (saved to notifications table)
   - System sends notifications at scheduled time
   - Users can snooze reminders

2. DATA REQUIREMENTS (Database Schema):
   
   a) Modify tasks table:
      ```sql
      ALTER TABLE tasks ADD COLUMN (
        due_at TIMESTAMP WITH TIME ZONE,
        timezone VARCHAR(50) DEFAULT 'UTC'
      );
      ```
   
   b) Create reminders table:
      ```sql
      CREATE TABLE reminders (
        id SERIAL PRIMARY KEY,
        task_id INTEGER REFERENCES tasks(id),
        remind_at TIMESTAMP WITH TIME ZONE,
        reminder_type VARCHAR(50),  -- 'at_due', '1_hour_before', '1_day_before', 'custom'
        status VARCHAR(20) DEFAULT 'scheduled',  -- 'scheduled', 'sent', 'failed', 'snoozed'
        created_at TIMESTAMP,
        updated_at TIMESTAMP,
        retry_count INTEGER DEFAULT 0
      );
      ```
   
   c) Create notifications table:
      ```sql
      CREATE TABLE notifications (
        id SERIAL PRIMARY KEY,
        user_id VARCHAR(255),
        task_id INTEGER,
        type VARCHAR(50),  -- 'email', 'push', 'in_app'
        message TEXT,
        sent_at TIMESTAMP,
        read_at TIMESTAMP,
        created_at TIMESTAMP
      );
      ```
   
   d) Create indices:
      - idx_tasks_due_at (due_at)
      - idx_reminders_task_status (task_id, status)
      - idx_reminders_remind_at (remind_at)
      - idx_notifications_user (user_id)

3. TIMEZONE HANDLING REQUIREMENTS:
   
   - Store due_at in UTC (database)
   - Store user_timezone separately
   - Convert for display in user's timezone
   - Calculate reminder times in user's timezone
   
   Example:
   ```
   User timezone: America/New_York (UTC-5)
   Task due: 2025-02-10 18:00:00 EST (23:00:00 UTC)
   Database stores: 2025-02-10 23:00:00+00:00
   Remind 1 hour before: 2025-02-10 22:00:00+00:00 (17:00:00 EST)
   Display to user: 2025-02-10 18:00:00 (user's timezone)
   ```

4. REMINDER SCHEDULING REQUIREMENTS:
   
   Integration with Dapr Jobs API:
   ```
   For each reminder:
   - Call Dapr Jobs API
   - POST /v1.0-alpha1/jobs/reminder-{task_id}-{user_id}
   - Body: {dueTime: "2025-02-10T22:00:00Z", data: {...}}
   - Dapr will call /api/jobs/trigger at scheduled time
   ```
   
   Dapr Jobs API Flow:
   ```
   1. Schedule set: POST /jobs/reminder-123
      → Dapr stores job
   2. At due time: Dapr calls webhook
      → POST /api/jobs/trigger with job data
   3. Service processes:
      → Send emails
      → Send push notifications
      → Update reminder status
      → Save in notifications table
   ```

5. NOTIFICATION REQUIREMENTS:
   
   Email via SendGrid:
   ```
   From: noreply@todoapp.com
   To: user_email (from users table)
   Subject: "Reminder: {task_title}"
   Body: "Your task '{task_title}' is due {due_time}"
   HTML: Formatted email template
   ```
   
   Push Notification (Firebase):
   ```
   Title: "Task Reminder"
   Body: "{task_title} is due {due_time}"
   Data: {task_id, action: "open-task"}
   ```
   
   In-App Notification:
   ```
   Save to notifications table:
   - user_id
   - task_id
   - type: 'in_app'
   - message: "Task reminder: {task_title}"
   - created_at: now
   ```

6. ERROR HANDLING REQUIREMENTS:
   
   - Invalid due_at: Validate datetime format
   - Invalid timezone: Fallback to UTC
   - SendGrid failure: Retry 3x with exponential backoff
   - Firebase failure: Log, retry later
   - Dapr Jobs API failure: Log and retry
   - Already sent reminders: Track status to avoid duplicates
   - Database errors: Transactional rollback

7. ACCEPTANCE CRITERIA (Test Cases):
   
   Test 1: Basic reminder at due time
   - Set due_at: 2025-02-10 18:00:00
   - Set reminder: at_due
   - Assert: Scheduled for exact time
   - Assert: Email sent at that time
   
   Test 2: Reminder 1 hour before
   - Set due_at: 2025-02-10 18:00:00
   - Set reminder: 1_hour_before
   - Assert: Scheduled for 17:00:00
   
   Test 3: Timezone conversion
   - User timezone: Asia/Karachi (UTC+5)
   - Set due_at: 2025-02-10 18:00:00 PKT
   - Reminder: 1 hour before
   - Assert: Scheduled correctly in UTC
   - Assert: Email received at user's local 17:00 PKT
   
   Test 4: Multiple reminders per task
   - Set reminders: at_due, 1_hour_before, 1_day_before
   - Assert: All 3 scheduled correctly
   - Assert: All 3 sent at correct times
   
   Test 5: Snooze reminder
   - Reminder sent at 17:00
   - User snoozes 15 minutes
   - Assert: New reminder at 17:15
   
   Test 6: Notification in all channels
   - Set channels: email, push, in_app
   - Assert: Email sent
   - Assert: Push notification sent
   - Assert: In-app notification saved

C. PRIORITY & TAGS FEATURE
============================

1. USER REQUIREMENTS:
   - Users select priority: low, medium, high, urgent
   - System uses priority for sorting
   - System colors code by priority
   - Users create custom tags
   - Users add multiple tags per task
   - Users filter by tags
   - System shows tag suggestions

2. DATA REQUIREMENTS (Database Schema):
   
   a) Modify tasks table:
      ```sql
      ALTER TABLE tasks ADD COLUMN (
        priority VARCHAR(20) DEFAULT 'medium',
        priority_color VARCHAR(10),
        CHECK (priority IN ('low', 'medium', 'high', 'urgent'))
      );
      ```
   
   b) Create tags table:
      ```sql
      CREATE TABLE tags (
        id SERIAL PRIMARY KEY,
        user_id VARCHAR(255),
        name VARCHAR(100),
        color VARCHAR(10),
        created_at TIMESTAMP,
        UNIQUE(user_id, name)
      );
      ```
   
   c) Create task_tags junction table:
      ```sql
      CREATE TABLE task_tags (
        task_id INTEGER REFERENCES tasks(id),
        tag_id INTEGER REFERENCES tags(id),
        PRIMARY KEY (task_id, tag_id)
      );
      ```
   
   d) Create indices:
      - idx_tasks_priority (priority)
      - idx_tags_user (user_id)
      - idx_task_tags_task (task_id)

3. PRIORITY MAPPING:
   
   Priority: low
   - Level: 1
   - Color: #808080 (gray)
   - UI: Small icon, normal weight
   
   Priority: medium
   - Level: 2
   - Color: #FFA500 (orange)
   - UI: Medium icon, normal weight
   
   Priority: high
   - Level: 3
   - Color: #FF6B6B (red)
   - UI: Larger icon, bold text
   
   Priority: urgent
   - Level: 4
   - Color: #8B0000 (dark red)
   - UI: Largest icon, bold text, alert style

4. TAGS MANAGEMENT:
   
   Create tag:
   ```
   POST /api/tags
   Body: {name: "work", color: "#4CAF50"}
   Response: {tag_id, name, color}
   ```
   
   Add tag to task:
   ```
   POST /api/tasks/{task_id}/tags
   Body: {tag_id: 5}
   Response: {success}
   ```
   
   Add tags by name (auto-create):
   ```
   POST /api/tasks/{task_id}/tags/by-name
   Body: {tags: ["work", "urgent", "shopping"]}
   Response: {created: [], added: []}
   ```
   
   Get task tags:
   ```
   GET /api/tasks/{task_id}/tags
   Response: [{id, name, color, usage_count}, ...]
   ```
   
   Delete tag:
   ```
   DELETE /api/tags/{tag_id}
   Response: {removed_from_tasks: 5}
   ```

5. ERROR HANDLING:
   
   - Duplicate tag name: Return existing tag
   - Invalid color: Validate hex format
   - Delete tag in use: Remove from all tasks first
   - Invalid priority: Validate from enum
   - Database errors: Proper rollback

6. ACCEPTANCE CRITERIA:
   
   Test 1: Set priority
   - Create task with priority: "high"
   - Assert: priority_color set to #FF6B6B
   - Assert: Displays in red in UI
   
   Test 2: Create tag
   - Create tag: "work"
   - Assert: Stored in tags table
   - Assert: Associated with user_id
   
   Test 3: Add tags to task
   - Add 3 tags: "work", "urgent", "shopping"
   - Assert: All 3 in task_tags junction
   - Assert: Returns tag details
   
   Test 4: Filter by tag
   - Add tag "shopping" to 5 tasks
   - Filter: tag = "shopping"
   - Assert: Returns 5 tasks
   
   Test 5: Tag suggestions
   - User has tags: "work", "workout"
   - Type prefix: "wo"
   - Assert: Suggestions show "work", "workout"

D. SEARCH, FILTER, SORT FEATURE
==================================

1. USER REQUIREMENTS:
   - Full-text search in title and description
   - Filter by status, priority, tags, date range
   - Sort by priority, due_at, created_at, updated_at
   - Pagination with page and page_size
   - Combine multiple filters with AND logic
   - Performance targets: <200ms response time

2. SEARCH SPECIFICATION:
   
   Full-Text Search:
   - Search keywords in: title, description
   - Case-insensitive search
   - Support partial matches
   - Relevance scoring (optional)
   
   Example:
   ```
   Search: "buy"
   Results:
   - "buy groceries" (matches title)
   - "need to buy milk" (matches description)
   - "buying vegetables" (partial match)
   ```

3. FILTER SPECIFICATION:
   
   All filters combined with AND logic:
   
   a) Status filter:
      - Values: pending, completed, archived
      - Single or multiple selection
      - Example: status = 'pending' AND status = 'completed'
   
   b) Priority filter:
      - Values: low, medium, high, urgent
      - Multiple selection
      - Example: priority IN ('high', 'urgent')
   
   c) Tags filter:
      - Multiple tags selectable
      - AND logic: task must have ALL selected tags
      - Example: tags = 'work' AND tags = 'urgent'
   
   d) Date range filter:
      - Due date from: start date
      - Due date to: end date
      - Example: due_at >= '2025-02-01' AND due_at <= '2025-02-28'
   
   e) Created by filter:
      - Filter by user_id
      - Single user

4. SORT SPECIFICATION:
   
   Priority sort:
   ```
   Sort by: priority
   Order: urgent → high → medium → low (or reverse)
   Implementation: ORDER BY CASE priority WHEN 'urgent' THEN 4 ...
   ```
   
   Due date sort:
   ```
   Sort by: due_at
   Order: ascending (soonest first) or descending (latest first)
   NULL handling: NULLS LAST (tasks without due date at end)
   ```
   
   Created/Updated sort:
   ```
   Sort by: created_at or updated_at
   Order: ascending (oldest first) or descending (newest first)
   ```

5. PAGINATION SPECIFICATION:
   
   Request format:
   ```
   GET /api/tasks/search?q=buy&status=pending&priority=high&page=1&page_size=20
   ```
   
   Response format:
   ```json
   {
     "tasks": [...],
     "total": 150,
     "page": 1,
     "page_size": 20,
     "pages": 8
   }
   ```
   
   Calculation:
   ```
   offset = (page - 1) * page_size
   limit = page_size
   total_pages = ceil(total / page_size)
   ```

6. PERFORMANCE REQUIREMENTS:
   
   - Response time target: <200ms
   - Database indices required:
     * idx_tasks_title_search (title with trigram)
     * idx_tasks_description_search (description with trigram)
     * idx_tasks_priority (priority)
     * idx_tasks_due_at (due_at)
     * idx_tasks_status (status)
     * idx_task_tags_task (for tag filtering)
   
   - Caching strategy:
     * Cache search results for 5 minutes
     * Invalidate on create/update/delete
     * Cache key: hash(query + filters + page)

7. ACCEPTANCE CRITERIA:
   
   Test 1: Full-text search
   - Search: "grocery"
   - Assert: Returns tasks with "grocery" in title or description
   - Assert: Response time <200ms
   
   Test 2: Multiple filters (AND logic)
   - Filter: status=pending AND priority=high AND tag=work
   - Assert: Returns only tasks matching ALL criteria
   
   Test 3: Priority sort
   - Sort: priority DESC
   - Assert: Order is urgent → high → medium → low
   
   Test 4: Date range filter
   - Filter: due_at between 2025-02-01 and 2025-02-28
   - Assert: Returns only tasks in date range
   
   Test 5: Pagination
   - Total tasks: 150, page_size: 20, page: 2
   - Assert: Returns items 21-40
   - Assert: total=150, pages=8
   
   Test 6: Complex query
   - Search: "buy" + status=pending + priority IN (high, urgent) + tag=shopping + date range + sort by due_at
   - Assert: All filters applied correctly
   - Assert: Results sorted by due_at
   - Assert: Paginated correctly
   - Assert: Response time <200ms

================================================================================
SPECIFICATION 2: KAFKA EVENT-DRIVEN ARCHITECTURE
================================================================================

[This section would continue with complete Kafka requirements...]

Generate comprehensive Kafka specification addressing:

1. KAFKA TOPICS DEFINITION:
   - task-events (3 partitions, 1 replica Minikube / 3 production)
   - reminders (2 partitions)
   - task-updates (2 partitions)
   - Complete topic configuration
   - Retention policies
   - Partition strategy

2. EVENT SCHEMAS:
   - TaskEvent (created, updated, completed, deleted)
   - ReminderEvent (scheduled)
   - TaskUpdateEvent (for WebSocket)
   - Complete JSON examples (50+ lines each)

3. PRODUCER-CONSUMER MAPPING:
   - Chat API → publishes events
   - Recurring Task Service → consumes, processes, republishes
   - Notification Service → consumes reminders
   - Event flow diagrams

4. DAPR INTEGRATION:
   - Pub/Sub abstraction
   - HTTP API usage
   - No direct Kafka client needed
   - Simplifies implementation

5. ERROR HANDLING:
   - Dead letter queues
   - Retry logic
   - Error monitoring
   - Recovery procedures

================================================================================
SPECIFICATION 3: DAPR INTEGRATION
================================================================================

[Continue with Dapr components...]

================================================================================
SPECIFICATION 4: MINIKUBE DEPLOYMENT
================================================================================

[Continue with local K8s setup...]

================================================================================
SPECIFICATION 5: OCI DEPLOYMENT
================================================================================

[Continue with cloud setup...]

================================================================================
OUTPUT REQUIREMENTS
================================================================================

Generate 5 COMPREHENSIVE specification files:

FILE 1: ADVANCED_FEATURES.spec.md (3000+ lines)
- Recurring tasks (complete)
- Due dates & reminders (complete)
- Priority & tags (complete)
- Search/filter/sort (complete)
- Database schemas (complete SQL)
- API specifications (complete)
- Event schemas (complete JSON)
- Error handling (all scenarios)
- Acceptance criteria (30+ test cases)

FILE 2: KAFKA_ARCHITECTURE.spec.md (2000+ lines)
- Topics definition
- Event schemas
- Producer-consumer mapping
- Partition strategy
- Retention policies
- Error handling
- Monitoring & alerting

FILE 3: DAPR_INTEGRATION.spec.md (1500+ lines)
- Components needed
- HTTP API patterns
- Configuration files
- Local vs cloud differences
- Service communication

FILE 4: MINIKUBE_DEPLOYMENT.spec.md (2000+ lines)
- Prerequisites
- Cluster setup
- Kafka deployment
- Service deployment
- Verification steps
- Complete commands

FILE 5: OCI_DEPLOYMENT.spec.md (2500+ lines)
- Infrastructure setup
- OKE cluster creation
- CI/CD pipeline
- Monitoring setup
- Cost optimization

================================================================================
QUALITY REQUIREMENTS
================================================================================

Each specification MUST include:

✓ Complete, detailed requirements
✓ Database schemas with SQL
✓ API specifications with examples
✓ Event schemas with JSON examples
✓ Business logic algorithms
✓ Error handling scenarios
✓ Performance requirements & targets
✓ Security requirements
✓ Acceptance criteria (20+ per feature)
✓ Integration points & flows
✓ Monitoring & alerting needs
✓ Complete command examples
✓ Troubleshooting guides

NO specification is complete without ALL of above elements.

================================================================================
START GENERATION
================================================================================

Generate all 5 specification files with COMPLETE detail.
Each file must be comprehensive and standalone.
NO gaps, NO missing information.
All ready to hand to implementation team.

GO!
```

---

END OF SPECIFICATION PROMPT
