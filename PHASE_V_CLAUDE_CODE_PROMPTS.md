# Phase V: Claude Code Prompts - Ready to Use

Ye file har task ke liye tayyar Claude Code prompts contain karta hai. Bas copy-paste karo aur run karo!

---

## 🎯 Part A: Advanced Features (Week 2)

### Task 1: Database Migrations

**File:** `chat-api/migrations/20250203_001_recurring_tasks.sql`

```
Claude Code Prompt:

Generate comprehensive Neon PostgreSQL migration SQL for Phase V advanced features:

Requirements:
1. Add columns to tasks table:
   - recurrence_pattern VARCHAR(50): 'daily', 'weekly', 'monthly', 'custom'
   - recurrence_config JSONB: stores {days: [1,3,5], end_date: null, ...}
   - parent_task_id INTEGER: foreign key to parent recurring task
   - is_recurring BOOLEAN DEFAULT FALSE
   - due_at TIMESTAMP WITH TIME ZONE: when task is due
   - timezone VARCHAR(50) DEFAULT 'UTC': user's timezone
   - priority VARCHAR(20) DEFAULT 'medium': 'low', 'medium', 'high', 'urgent'
   - priority_color VARCHAR(10): color hint for UI (#FF5733, etc)

2. Create tags table:
   - id SERIAL PRIMARY KEY
   - user_id VARCHAR(255) NOT NULL
   - name VARCHAR(100) NOT NULL  
   - color VARCHAR(10): tag color
   - created_at TIMESTAMP
   - Unique constraint on (user_id, name)

3. Create task_tags junction table (many-to-many):
   - task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE
   - tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE
   - Primary key on (task_id, tag_id)

4. Create reminders table:
   - id SERIAL PRIMARY KEY
   - task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE
   - remind_at TIMESTAMP WITH TIME ZONE NOT NULL
   - reminder_type VARCHAR(50): 'at_due', '1_hour_before', '1_day_before'
   - status VARCHAR(20) DEFAULT 'scheduled': 'scheduled', 'sent', 'failed'
   - created_at TIMESTAMP

5. Create notifications table:
   - id SERIAL PRIMARY KEY
   - user_id VARCHAR(255) NOT NULL
   - task_id INTEGER
   - type VARCHAR(50): 'email', 'push', 'in_app'
   - message TEXT
   - sent_at TIMESTAMP
   - read_at TIMESTAMP
   - created_at TIMESTAMP

6. Create recurrence_instances table (track which tasks are instances of recurring):
   - id SERIAL PRIMARY KEY
   - parent_task_id INTEGER REFERENCES tasks(id)
   - instance_task_id INTEGER REFERENCES tasks(id)
   - created_at TIMESTAMP
   - completed_at TIMESTAMP

7. Create useful indices:
   - idx_tasks_due_at ON tasks(due_at)
   - idx_tasks_recurrence ON tasks(parent_task_id, is_recurring)
   - idx_tasks_priority ON tasks(priority)
   - idx_reminders_task ON reminders(task_id)
   - idx_notifications_user ON notifications(user_id)
   - idx_tags_user ON tags(user_id)

8. Use BEGIN/COMMIT transaction
9. Use IF NOT EXISTS for idempotency
10. Add comments explaining each section

Output format: PostgreSQL migration file with proper syntax
```

---

### Task 2: Recurring Tasks Logic

**File:** `chat-api/services/recurring_tasks.py`

```
Claude Code Prompt:

Create a comprehensive recurring tasks service module for FastAPI that handles:

1. Create RecurringTaskData Pydantic model:
   - recurrence_pattern: str (daily, weekly, monthly, custom)
   - recurrence_config: dict with pattern-specific settings
   - end_date: optional datetime

2. Implement function: create_recurring_task_logic(task_data: TaskCreate, user_id: str)
   - Extract recurrence_pattern and recurrence_config from task_data
   - Calculate first occurrence date (should be immediately if no due_at)
   - Store recurrence metadata
   - Mark task as is_recurring = True
   - Return task with recurrence info

3. Implement function: handle_recurring_task_completion(task_id: int, user_id: str)
   - Get completed task from database
   - Check if it has parent_task_id (is recurring occurrence) or is_recurring (is parent)
   - Get recurrence_config and recurrence_pattern
   - Use dateutil.rrule to calculate next occurrence date
   - Check if next occurrence is within end_date (if exists)
   - If yes: create new task instance with due_at = next occurrence
   - Store in recurrence_instances table
   - Return next_task_id

4. Implement helper function: build_rrule_from_pattern(pattern: str, config: dict, start_date: datetime)
   - pattern == 'daily': RRULE with FREQ=DAILY
   - pattern == 'weekly': RRULE with FREQ=WEEKLY, byweekday from config['days']
   - pattern == 'monthly': RRULE with FREQ=MONTHLY, bymonthday from config['day']
   - pattern == 'custom': use config['rrule_string']
   - Add until date from config['end_date'] if exists
   - Return rrule object

5. Implement function: get_recurring_task_instances(parent_task_id: int)
   - Join tasks with recurrence_instances table
   - Return all instances (past and future) with metadata

6. Implement function: cancel_future_occurrences(parent_task_id: int, start_from_date: datetime)
   - Find all future occurrences after start_from_date
   - Delete them from database
   - Return count of cancelled tasks

7. Error handling:
   - Raise ValueError for invalid recurrence_pattern
   - Raise ValueError for invalid config format
   - Catch database errors and log

8. Add docstrings for all functions with examples
9. Add type hints throughout
10. Add logger for debugging

Dependencies to import: dateutil.rrule, datetime, logging, sqlalchemy ORM
```

---

### Task 3: Due Dates & Reminders

**File:** `chat-api/services/reminders.py`

```
Claude Code Prompt:

Create a comprehensive reminders service module that handles scheduling and Dapr Jobs API:

1. Create ReminderData Pydantic model:
   - task_id: int
   - due_at: datetime with timezone
   - user_timezone: str (default 'UTC')
   - reminder_type: str ('at_due', '1_hour_before', '1_day_before', 'custom')
   - custom_minutes_before: int (optional, for custom reminders)
   - notification_channels: list[str] (['email', 'push'])

2. Implement function: parse_due_at_from_message(message: str) -> Optional[datetime]
   - Use regex to find date/time patterns
   - Support formats: "tomorrow 3pm", "next monday", "2025-02-10", "in 5 days"
   - Convert to UTC datetime
   - Return None if no date found

3. Implement function: calculate_reminder_times(due_at: datetime, reminder_type: str) -> list[datetime]
   - 'at_due': [due_at]
   - '1_hour_before': [due_at - 1 hour]
   - '1_day_before': [due_at - 1 day]
   - 'multiple': [due_at, due_at - 1 hour, due_at - 1 day]
   - Handle timezone conversions properly
   - Return sorted list of reminder datetimes

4. Implement function: schedule_reminder_via_dapr(reminder_data: ReminderData, dapr_host: str = 'http://localhost:3500')
   - Use httpx.AsyncClient to call Dapr Jobs API
   - Endpoint: {dapr_host}/v1.0-alpha1/jobs/reminder-task-{task_id}
   - Post body with dueTime in ISO format and data payload
   - Handle both exact time and interval-based scheduling
   - Log job_id for tracking
   - Raise exception if scheduling fails
   - Return job_id

5. Implement function: convert_timezone(dt: datetime, from_tz: str, to_tz: str) -> datetime
   - Use pytz for timezone conversion
   - Handle edge cases (DST transitions)
   - Return datetime in target timezone

6. Implement function: cancel_scheduled_reminder(job_id: str, dapr_host: str)
   - Call Dapr Jobs API to cancel
   - Handle already-cancelled jobs gracefully

7. Implement function: reschedule_reminder(task_id: int, new_due_at: datetime)
   - Cancel old reminder
   - Schedule new reminder
   - Update database

8. Database operations:
   - Save reminder to reminders table with status='scheduled'
   - Update status to 'sent' or 'failed' after notification
   - Query past reminders for audit

9. Error handling:
   - Invalid timezone → use UTC fallback
   - Dapr unavailable → store as pending and retry
   - Past due_at → send immediately

10. Add logging throughout
11. Add comprehensive docstrings with examples
12. Add type hints and validation

Dependencies: httpx, datetime, pytz, dateutil, pydantic
```

---

### Task 4: Priority & Tags System

**File:** `chat-api/services/tags_service.py` and `priority_service.py`

```
Claude Code Prompt:

Create tags and priority management services:

TAGS SERVICE (tags_service.py):
=================================

1. Create TagData Pydantic model:
   - name: str (required, 1-100 chars)
   - color: str (optional, hex color #123456)
   - description: str (optional)

2. Implement function: create_tag(user_id: str, tag_name: str, color: Optional[str]) -> dict
   - Validate tag_name (no duplicates per user, max 100 chars)
   - Default color if not provided
   - Save to database
   - Return tag dict

3. Implement function: add_tag_to_task(task_id: int, tag_id: int) -> bool
   - Check if already added
   - Add to task_tags junction table
   - Return success

4. Implement function: add_tags_to_task_by_name(task_id: int, user_id: str, tag_names: list[str]) -> list[int]
   - For each tag_name:
     - Try to find existing tag by user_id + name
     - If not exists, create new tag
     - Add to task
   - Return list of tag_ids

5. Implement function: remove_tag_from_task(task_id: int, tag_id: int) -> bool
   - Delete from task_tags table
   - Return success

6. Implement function: get_task_tags(task_id: int) -> list[dict]
   - Query task_tags with tags details
   - Return with name and color

7. Implement function: get_user_tags(user_id: str) -> list[dict]
   - Get all tags for user with usage count
   - Sort by usage (most used first)
   - Return list

8. Implement function: delete_tag(user_id: str, tag_id: int) -> bool
   - Only delete if user owns tag
   - Remove from all tasks
   - Delete tag
   - Return success


PRIORITY SERVICE (priority_service.py):
=======================================

1. Create PriorityConfig with color mappings:
   - low: #808080 (gray)
   - medium: #FFA500 (orange)
   - high: #FF6B6B (red)
   - urgent: #8B0000 (dark red)

2. Implement function: parse_priority_from_message(message: str) -> str
   - Look for keywords: "urgent", "ASAP", "high priority", "low priority", etc
   - Default to 'medium'
   - Return priority value

3. Implement function: set_task_priority(task_id: int, priority: str) -> dict
   - Validate priority in ['low', 'medium', 'high', 'urgent']
   - Update database
   - Return updated task

4. Implement function: get_priority_color(priority: str) -> str
   - Return hex color for priority level
   - Used by frontend for UI coloring

5. Implement function: get_priority_number(priority: str) -> int
   - low: 1, medium: 2, high: 3, urgent: 4
   - Used for sorting

6. Add utility function: sort_tasks_by_priority(tasks: list[dict], ascending: bool = False) -> list[dict]
   - Sort by priority_number
   - ascending=False for urgent first
   - Return sorted list

Dependencies: pydantic, sqlalchemy, logger
```

---

### Task 5: Search, Filter, Sort

**File:** `chat-api/services/search_service.py`

```
Claude Code Prompt:

Create advanced search, filter, and sort service:

1. Create SearchQuery Pydantic model:
   - q: Optional[str] = None (search text)
   - status: Optional[str] = None (pending, completed, archived)
   - priority: Optional[list[str]] = None (filter by priorities)
   - tags: Optional[list[str]] = None (filter by tag names)
   - due_date_from: Optional[date] = None
   - due_date_to: Optional[date] = None
   - created_by: Optional[str] = None
   - sort_by: str = 'created_at' (priority, due_at, created_at, updated_at)
   - sort_order: str = 'desc' (asc, desc)
   - page: int = 1
   - page_size: int = 20

2. Implement function: full_text_search(query: str, user_id: str) -> list[dict]
   - Use PostgreSQL ILIKE for simple search or trigram for advanced
   - Search in: title, description
   - Filter by user_id
   - Support wildcards (*, ?)
   - Return matching tasks

3. Implement function: build_filter_query(filters: SearchQuery, base_query) -> query
   - Start with base query (tasks by user_id)
   - Add where clauses for each filter:
     - status: tasks.status = filter.status
     - priority: tasks.priority IN (priorities)
     - tags: join with task_tags and filter
     - due_date_from: tasks.due_at >= date
     - due_date_to: tasks.due_at <= date
     - created_by: tasks.created_by = created_by
   - Combine with AND logic
   - Return modified query

4. Implement function: apply_sorting(query, sort_by: str, sort_order: str) -> query
   - sort_by = 'priority': order by priority_number
   - sort_by = 'due_at': order by due_at NULLS LAST
   - sort_by = 'created_at': order by created_at
   - sort_by = 'updated_at': order by updated_at
   - sort_order = 'asc': ascending order
   - sort_order = 'desc': descending order (default)
   - Return sorted query

5. Implement function: paginate(query, page: int, page_size: int) -> dict
   - Calculate offset = (page - 1) * page_size
   - Apply limit and offset
   - Return {items: [...], total: count, page: page, pages: ceil(count/size)}

6. Implement main function: search_tasks(user_id: str, search_params: SearchQuery) -> dict
   - Build base query for user_id
   - Apply full-text search if q provided
   - Apply filters
   - Apply sorting
   - Apply pagination
   - Return {tasks: [...], total: int, page: int, pages: int}

7. Implement function: get_search_suggestions(user_id: str, prefix: str) -> list[str]
   - Get distinct tags starting with prefix
   - Get distinct search terms from history
   - Return deduplicated suggestions

8. Add caching:
   - Cache search results for 5 minutes
   - Invalidate on task creation/update
   - Use key: f"search:{user_id}:{query_hash}"

9. Performance:
   - Add database indices if missing
   - Use EXPLAIN ANALYZE for query optimization
   - Log slow queries (>100ms)

10. Error handling:
   - Invalid sort_by → default to created_at
   - Invalid page → return page 1
   - Empty results → return empty list with total: 0

Dependencies: sqlalchemy, pydantic, hashlib (for caching)
```

---

## 🔄 Part B: Kafka Integration (Week 3)

### Task 6: Kafka Event Publishing

**File:** `chat-api/services/kafka_publisher.py`

```
Claude Code Prompt:

Create Kafka publisher service using Dapr Pub/Sub abstraction:

1. Create EventType Enum:
   - task_created
   - task_updated
   - task_completed
   - task_deleted
   - recurring_task_spawned
   - reminder_due
   - task_tagged

2. Create BaseEvent Pydantic model:
   - event_type: str
   - event_id: str (UUID, auto-generated)
   - user_id: str
   - timestamp: datetime (auto-set to UTC now)
   - metadata: dict (optional extra data)

3. Create TaskEvent model (extends BaseEvent):
   - task_id: int
   - task_data: dict (full task object)
   - changes: dict (optional, what changed)

4. Create ReminderEvent model (extends BaseEvent):
   - task_id: int
   - task_title: str
   - due_at: datetime
   - remind_at: datetime
   - user_id: str
   - notification_channels: list[str]

5. Implement KafkaPublisher class:
   - __init__(dapr_host: str = 'http://localhost:3500')
   - async publish_event(topic: str, event: BaseEvent) -> bool:
     - Serialize event to JSON
     - Call Dapr Pub/Sub API: POST /v1.0/publish/{pubsub}/{topic}
     - Handle connection errors (retry 3 times with exponential backoff)
     - Log published event
     - Return success status
   
   - async publish_task_event(event_type: str, task_id: int, task_data: dict, user_id: str, changes: Optional[dict] = None) -> bool:
     - Create TaskEvent
     - Publish to 'task-events' topic
     - Return success

   - async publish_reminder_event(task_id: int, title: str, due_at: datetime, remind_at: datetime, user_id: str, channels: list[str]) -> bool:
     - Create ReminderEvent
     - Publish to 'reminders' topic
     - Return success

   - async publish_task_update(task_id: int, changes: dict, user_id: str) -> bool:
     - For real-time WebSocket sync
     - Publish to 'task-updates' topic
     - Return success

6. Error handling:
   - DaprUnavailableError → log error, raise exception
   - SerializationError → log and skip
   - NetworkError → retry with backoff
   - Timeout → log warning, continue

7. Logging:
   - Log published events at info level
   - Log errors at error level
   - Include event_id for tracing

8. Testing helpers:
   - Mock Dapr responses
   - Verify event structure
   - Verify topic names

Dependencies: httpx, pydantic, uuid, datetime, json
```

---

### Task 7: Notification Service Consumer

**File:** `notification-service/main.py`

```
Claude Code Prompt:

Create Notification Service as FastAPI app consuming Kafka events:

1. Setup FastAPI app with Dapr integration:
   - Create app = FastAPI()
   - Setup logging
   - Setup environment variables

2. Implement Dapr subscription endpoint:
   - @app.post("/dapr/subscribe")
   - Return [{
       "pubsub": "kafka-pubsub",
       "topic": "reminders",
       "route": "/api/reminder"
     }]

3. Implement reminder consumer handler:
   - @app.post("/api/reminder")
   - async def handle_reminder_event(request: Request)
   - Receive reminder event from Kafka
   - Extract: task_id, title, due_at, user_id, channels
   - Schedule notification via Dapr Jobs API
   - Return {"status": "scheduled"}

4. Implement Dapr Jobs API scheduler:
   - async def schedule_notification(reminder_event: dict)
   - Call: POST /v1.0-alpha1/jobs/reminder-{task_id}
   - Body: {
       "dueTime": "2025-02-10T18:00:00Z",
       "data": {
         "task_id": task_id,
         "user_id": user_id,
         "type": "reminder"
       }
     }
   - Log job creation
   - Return job_id

5. Implement job trigger endpoint (called by Dapr at scheduled time):
   - @app.post("/api/jobs/trigger")
   - async def handle_job_trigger(request: Request)
   - Receive triggered job data
   - Call send_notification()
   - Return {"status": "SUCCESS"}

6. Implement notification sending:
   - async def send_notification(user_id: str, task_id: int, channels: list[str])
   - Get user preferences from DB
   - Get task details from DB
   
   For each channel:
   - 'email': Use SendGrid API
     - from: noreply@todoapp.com
     - to: user.email
     - subject: f"Reminder: {task.title}"
     - body: HTML template with task details
   
   - 'push': Use Firebase Cloud Messaging (optional)
     - send push notification to user device
   
   - 'in_app': Save to notifications table
     - Mark as unread
   
   - Log each sent notification
   - Update reminders table status

7. Database setup:
   - Connect to Neon DB
   - Models: Users, Reminders, Notifications
   - Track sent notifications

8. Error handling:
   - SendGrid API errors → retry with backoff
   - Missing user email → skip email, try others
   - DB errors → log and continue
   - Job trigger with no task → log and ignore

9. Configuration:
   - SENDGRID_API_KEY from environment/secrets
   - NEON_DATABASE_URL from environment/secrets
   - DAPR_HOST = 'http://localhost:3500'
   - LOG_LEVEL = 'INFO'

10. Health check endpoint:
    - @app.get("/health")
    - Return {"status": "healthy"}

Dependencies: fastapi, httpx, sendgrid, sqlalchemy, pydantic, python-dotenv
```

---

### Task 8: Recurring Task Service Consumer

**File:** `recurring-task-service/main.py`

```
Claude Code Prompt:

Create Recurring Task Service as FastAPI app that consumes task completion events:

1. Setup FastAPI app:
   - Create app = FastAPI()
   - Setup logging
   - Connect to Neon DB

2. Implement Dapr subscription endpoint:
   - @app.post("/dapr/subscribe")
   - Return [{
       "pubsub": "kafka-pubsub",
       "topic": "task-events",
       "route": "/api/task-event"
     }]

3. Implement task event consumer:
   - @app.post("/api/task-event")
   - async def handle_task_event(request: Request)
   - Receive event from Kafka
   - Extract: event_type, task_id, task_data, user_id
   - Only process 'completed' events
   - Check if task.is_recurring or has parent_task_id
   - If yes: create next occurrence
   - Return {"status": "processed"}

4. Implement next occurrence calculation:
   - async def calculate_next_occurrence(parent_task_id: int) -> Optional[datetime]
   - Get parent task with recurrence_pattern and recurrence_config
   - Build rrule from pattern
   - Calculate next date after today
   - Check if within end_date (if exists)
   - Return datetime or None

5. Implement task instance creation:
   - async def create_task_instance(parent_task_id: int, next_due_at: datetime, user_id: str) -> int
   - Create new task:
     - title: same as parent
     - description: same as parent
     - priority: same as parent
     - due_at: next_due_at
     - parent_task_id: parent_task_id
     - is_recurring: False (instances are not recurring)
     - status: 'pending'
   - Save to database
   - Create entry in recurrence_instances table
   - Return new_task_id

6. Implement event publishing (for Chat API to know about new task):
   - async def publish_task_created_event(new_task_id: int, user_id: str)
   - Use httpx to call Dapr Pub/Sub
   - Publish to 'task-events' topic with event_type='created'
   - Include full task_data
   - Log published event

7. Database operations:
   - Query tasks by id
   - Insert new task instances
   - Insert recurrence_instances record
   - Handle concurrent updates safely

8. Error handling:
   - Invalid parent task → log and skip
   - Invalid recurrence config → log and skip
   - DB errors → log, retry later
   - No more occurrences → clean up, don't create

9. Logging:
   - Log each processed event
   - Log created task instances
   - Log errors with context

10. Health check:
    - @app.get("/health")
    - Return {"status": "healthy", "last_processed": timestamp}

11. Metrics endpoint (optional):
    - Track tasks processed per hour
    - Track errors
    - Expose metrics for Prometheus

Dependencies: fastapi, httpx, sqlalchemy, pydantic, dateutil, logging
```

---

## 🐳 Part C: Kubernetes Deployment (Weeks 4-5)

### Task 9: Minikube Automation Script

**File:** `scripts/setup-minikube.sh`

```
Claude Code Prompt:

Create comprehensive bash script for Minikube setup and teardown:

SETUP SECTION (setup-minikube.sh):
==================================

1. Check prerequisites:
   - Check if minikube installed
   - Check if docker installed
   - Check if kubectl installed
   - Check if dapr CLI installed
   - Check if helm installed

2. Start Minikube:
   - minikube start --cpus=4 --memory=6144 --disk-size=20000mb
   - Wait for cluster ready
   - Print cluster info

3. Enable add-ons:
   - minikube addons enable ingress
   - minikube addons enable ingress-dns (optional)

4. Install Dapr:
   - dapr init -k --namespace dapr-system
   - Wait for pods to be ready
   - Verify dapr status -k

5. Create namespaces:
   - kubectl create namespace kafka
   - kubectl create namespace dapr-components
   - kubectl create namespace todo-app
   - kubectl create namespace monitoring

6. Print access instructions:
   - Print how to access services via port-forward
   - Print Minikube dashboard command
   - Print next steps

Features:
- Error checking after each step
- Color-coded output (green=success, red=error, yellow=info)
- Logging to setup.log file
- Rollback on failure (optional)
- Dry-run mode (--dry-run flag)

TEARDOWN SECTION (cleanup-minikube.sh):
========================================

1. Delete namespaces:
   - kubectl delete namespace kafka
   - kubectl delete namespace todo-app
   - etc

2. Stop Minikube:
   - minikube stop

3. Optional: Delete Minikube cluster
   - minikube delete

Usage examples in comments:
- ./scripts/setup-minikube.sh  # Full setup
- ./scripts/setup-minikube.sh --dry-run  # Test mode
- ./scripts/cleanup-minikube.sh  # Teardown
```

---

### Task 10: Kafka Deployment Manifests

**File:** `k8s/kafka/kafka-cluster.yaml` and `topics.yaml`

```
Claude Code Prompt:

Create Kubernetes manifests for Kafka using Strimzi operator:

KAFKA CLUSTER MANIFEST:
========================

Generate kafka-cluster.yaml with:

1. Install Strimzi Operator:
   - kubectl apply -f https://github.com/strimzi/strimzi-kafka-operator/releases/download/0.37.0/strimzi-cluster-operator-0.37.0.yaml -n kafka

2. Kafka Cluster definition:
   - namespace: kafka
   - name: taskflow-kafka
   - replicas: 1
   - listeners:
     - name: plain
       port: 9092
       type: internal
       tls: false
   - storage: ephemeral
   - zookeeper: 1 replica, ephemeral storage
   - config: standard Kafka broker settings

3. Kafka Topics manifest:
   - task-events: 3 partitions, 1 replica
   - reminders: 2 partitions, 1 replica
   - task-updates: 2 partitions, 1 replica
   - audit-log: 1 partition, 1 replica
   - retention: 7 days

Include:
- Kind: Kafka
- Kind: KafkaTopic
- Annotations for monitoring
- Resource limits

TOPICS MANIFEST (topics.yaml):
==============================

3 KafkaTopic resources:

1. task-events:
   - 3 partitions (for parallelism)
   - retention.ms: 604800000 (7 days)
   - min.insync.replicas: 1

2. reminders:
   - 2 partitions
   - retention.ms: 259200000 (3 days)
   - compression.type: snappy

3. task-updates:
   - 2 partitions
   - retention.ms: 86400000 (1 day - real-time sync only)

Include YAML comments explaining each setting
```

---

### Task 11: Dapr Components Configuration

**File:** `k8s/dapr/components.yaml`

```
Claude Code Prompt:

Create Dapr component manifests for local Minikube:

Include 3 component YAML files:

1. kafka-pubsub.yaml:
   - Component name: kafka-pubsub
   - Type: pubsub.kafka
   - Metadata:
     - brokers: taskflow-kafka-kafka-brokers.kafka:9092
     - consumerGroup: todo-service
     - clientID: todo-service-client
     - authType: none
     - maxPollRecords: 10

2. statestore.yaml:
   - Component name: statestore
   - Type: state.postgresql
   - Metadata:
     - connectionString: "host=neon.postgres... (from secret)"
     - tableName: dapr_state
     - cleanupInterval: 5m

3. kubernetes-secrets.yaml:
   - Component name: kubernetes-secrets
   - Type: secretstores.kubernetes
   - No metadata needed

All components:
- namespace: dapr-components
- Apply with: kubectl apply -f k8s/dapr/
- Verify with: kubectl get components -n dapr-components
```

---

### Task 12: Chat API Dockerfile & Deployment

**File:** `Dockerfile` and `k8s/deployments/chat-api.yaml`

```
Claude Code Prompt:

Create Dockerfile and Kubernetes deployment for Chat API:

DOCKERFILE:
===========

Multi-stage build:

Stage 1 (builder):
- FROM python:3.11-slim
- WORKDIR /build
- Copy requirements.txt
- pip install --no-cache-dir -r requirements.txt

Stage 2 (runtime):
- FROM python:3.11-slim (fresh image)
- WORKDIR /app
- Copy --from=builder /usr/local/lib/python3.11/site-packages
- Copy source code
- Expose port 8000
- CMD: uvicorn main:app --host 0.0.0.0 --port 8000

Optimizations:
- Use .dockerignore
- Multi-stage for smaller size
- No root user (create app user)
- Health check instruction

DEPLOYMENT MANIFEST:
====================

k8s/deployments/chat-api.yaml:

1. Deployment spec:
   - name: chat-api
   - namespace: todo-app
   - replicas: 1
   - selector: app: chat-api
   
2. Pod template:
   - Dapr annotations:
     - dapr.io/enabled: "true"
     - dapr.io/app-id: "chat-api"
     - dapr.io/app-port: "8000"
   
3. Container spec:
   - image: your-registry/chat-api:latest
   - ports: 8000
   - env:
     - NEON_DATABASE_URL (from secret)
     - OPENAI_API_KEY (from secret)
     - DAPR_HOST: http://localhost:3500
   - resources:
     - requests: cpu=500m, memory=512Mi
     - limits: cpu=1000m, memory=1Gi
   - livenessProbe: /health (15s)
   - readinessProbe: /ready (10s)

4. Service:
   - type: LoadBalancer
   - port: 8000
   - targetPort: 8000

Include volume mounts if needed for configs
```

---

## 📊 More Tasks Available

The file covers key tasks. For remaining tasks (13-24), follow similar pattern with Claude Code prompts for:

- Notification Service Dockerfile & Deployment
- Recurring Task Service Dockerfile & Deployment  
- OCI Infrastructure Setup
- Redpanda Cloud Configuration
- GitHub Actions CI/CD Pipeline
- Prometheus Monitoring
- Loki Logging
- Testing Strategies
- Production Checklist

---

## 🚀 How to Use These Prompts

```bash
# For each task:

1. Read the prompt carefully
2. Copy the entire prompt to Claude Code
3. Include context: "I'm building a Todo Chatbot with Phase V deployment"
4. Add any specific requirements
5. Review generated code
6. Test locally
7. Commit to git
8. Move to next task

Example execution:
# Task 1: Database Migrations
claude --code "Generate comprehensive Neon PostgreSQL migration..." 

# Task 2: Recurring Tasks Logic
claude --code "Create a comprehensive recurring tasks service module..."
```

---

## 💡 Pro Tips

1. **Keep specs nearby:** Reference spec files while coding
2. **Test incrementally:** Don't wait for all code to test each piece
3. **Use git branches:** feature/phase-v-task-N branches
4. **Document as you go:** Update README with progress
5. **Commit often:** Atomic commits with clear messages
6. **Ask for help:** If Claude output needs refinement, iterate

---

**Ready to start? Pick Task 1 and let's go! 🚀**
