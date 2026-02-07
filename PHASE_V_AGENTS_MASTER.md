# Phase V: Agent Orchestration System

## 🤖 Master Agent Architecture

Mustafa, ye **5 specialized agents** hain jo Phase V ko ultra-fast complete karengen:

```
┌─────────────────────────────────────────────────────────┐
│         PHASE V MASTER ORCHESTRATOR AGENT               │
│     (Coordinates all sub-agents, tracks progress)       │
└──────────┬──────────────────────────────────────────────┘
           │
    ┌──────┴──────┬──────────────┬──────────────┬──────────────┐
    │             │              │              │              │
    ▼             ▼              ▼              ▼              ▼
┌────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
│ SPEC   │  │ FEATURES │  │  KAFKA   │  │  KUBE    │  │  CLOUD   │
│ AGENT  │  │  AGENT   │  │  AGENT   │  │  AGENT   │  │  AGENT   │
└────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────┘
 Week 1      Week 2       Week 3-4       Week 4       Week 5-6

Workflow: SPEC → FEATURES → KAFKA → KUBE → CLOUD → READY!
```

---

## 🎯 Agent Workflow Overview

```
Day 1 (SPEC AGENT creates specs)
  ↓
Days 2-5 (FEATURES AGENT implements everything)
  ↓
Days 6-7 (KAFKA AGENT integrates Kafka)
  ↓
Days 8-10 (KUBE AGENT deploys to Minikube)
  ↓
Days 11-13 (CLOUD AGENT deploys to OCI)
  ↓
Days 14+ (VALIDATION & TESTING)
  ↓
PHASE V COMPLETE! ✅
```

---

# 🔧 Agent 1: SPEC AGENT

## Purpose
Generate all Phase V specifications in parallel

## Input
```yaml
project_context:
  name: "Todo Chatbot"
  phase: 5
  previous_phase_status: "Complete"
  tech_stack: "FastAPI, Neon DB, Kafka, Dapr, Kubernetes"
```

## Output
Generate these 5 spec files simultaneously:

### 1. ADVANCED_FEATURES.spec.md
### 2. KAFKA_ARCHITECTURE.spec.md
### 3. DAPR_INTEGRATION.spec.md
### 4. MINIKUBE_DEPLOYMENT.spec.md
### 5. OCI_DEPLOYMENT.spec.md

## Agent Prompt

```markdown
You are the SPEC AGENT for Phase V Todo Chatbot. Your job is to create 
comprehensive specifications that guide implementation.

Create 5 specification documents simultaneously:

SPEC 1: ADVANCED_FEATURES.spec.md
=====================================
Define in detail:
1. Recurring Tasks:
   - Database schema changes (recurrence_pattern, config, parent_task_id)
   - Recurrence patterns: daily, weekly, monthly, custom
   - API endpoints: create, update, delete occurrences
   - Event schemas for Kafka

2. Due Dates & Reminders:
   - Database schema (due_at, timezone, reminders table)
   - Timezone handling
   - Reminder types: at_due, 1_hour_before, 1_day_before
   - Dapr Jobs API integration

3. Priority & Tags:
   - Priority levels: low, medium, high, urgent
   - Tag management (CRUD)
   - Task-tag many-to-many relationship
   - Color coding for UI

4. Search/Filter/Sort:
   - Full-text search in title, description
   - Filters: status, priority, tags, date range
   - Sort: priority, due_at, created_at
   - Pagination

For each feature:
- Include database schema with SQL examples
- API endpoints with request/response examples
- Event schemas (JSON)
- Acceptance criteria
- Error handling scenarios

SPEC 2: KAFKA_ARCHITECTURE.spec.md
===================================
Define:
1. Kafka Topics:
   - task-events: 3 partitions, 1 replica
   - reminders: 2 partitions
   - task-updates: 2 partitions
   - audit-log: 1 partition

2. Event Schemas (JSON):
   - TaskEvent (created, updated, completed, deleted)
   - ReminderEvent (with timezone, channels)
   - TaskUpdateEvent (for WebSocket sync)
   - AuditLogEvent

3. Producer-Consumer Mapping:
   - Chat API → publishes task-events
   - Chat API → publishes reminders
   - Recurring Task Service → consumes task-events
   - Notification Service → consumes reminders
   - WebSocket Service → consumes task-updates

4. Error Handling:
   - Dead letter queue strategy
   - Retry logic
   - Logging & monitoring

For each topic:
- Include complete JSON examples
- Document partition strategy
- Explain consumer group design

SPEC 3: DAPR_INTEGRATION.spec.md
=================================
Define:
1. Dapr Components:
   - kafka-pubsub: Kafka abstraction
   - statestore: PostgreSQL state management
   - kubernetes-secrets: Secret management
   - Jobs API: Scheduled reminders

2. Service-to-Service Communication:
   - Chat API → Notification Service
   - Chat API → Recurring Task Service
   - How services discover each other

3. Configuration:
   - YAML manifests for each component
   - Secret references
   - Namespace setup

4. Local vs Cloud Differences:
   - Minikube: What works locally
   - OCI: Cloud-specific setup

For each component:
- Include complete YAML
- Document all metadata fields
- Error handling approach

SPEC 4: MINIKUBE_DEPLOYMENT.spec.md
====================================
Define:
1. Prerequisites:
   - Docker Desktop
   - Minikube installation
   - kubectl access
   - Dapr CLI
   - Helm

2. Cluster Setup:
   - Cluster resource allocation (4 CPUs, 6GB RAM)
   - Add-ons (ingress, storage)
   - Namespace creation

3. Infrastructure Components:
   - Strimzi Kafka operator installation
   - Kafka cluster deployment
   - Dapr initialization
   - Dapr component deployment

4. Application Deployment:
   - Docker image building
   - Image tagging
   - Service deployments
   - Port forwarding for local access

5. Verification Steps:
   - Cluster health checks
   - Component status verification
   - Service accessibility tests

Include:
- Complete kubectl commands
- YAML manifests for all resources
- Troubleshooting steps

SPEC 5: OCI_DEPLOYMENT.spec.md
===============================
Define:
1. OCI Account Setup:
   - Always Free tier resources
   - Compute allocation
   - Network setup

2. OKE Cluster:
   - Cluster creation steps
   - Node pool configuration
   - Network policies

3. Managed Services:
   - Redpanda Cloud setup (or Strimzi on OKE)
   - Neon DB external access
   - OCI Container Registry

4. Infrastructure Setup:
   - Load Balancer configuration
   - Ingress with TLS
   - DNS setup (optional)

5. CI/CD Pipeline:
   - GitHub Actions workflow
   - Build stage
   - Push stage
   - Deploy stage

6. Monitoring & Logging:
   - Prometheus deployment
   - Loki setup
   - Grafana dashboards

Include:
- Step-by-step CLI commands
- OCI Console screenshots descriptions
- Configuration files
- Best practices

FOR ALL SPECS:
- Use clear markdown formatting
- Include code examples
- Document all fields
- Add acceptance criteria
- Include troubleshooting
- Cross-reference between specs

Output format: 5 separate markdown files ready for GitHub /specs/phase-v/
```

## Success Criteria
✅ All 5 specs created  
✅ Cross-references validated  
✅ All code examples tested  
✅ Ready for FEATURES AGENT

---

# 🚀 Agent 2: FEATURES AGENT

## Purpose
Implement all advanced features in parallel

## Input
- ADVANCED_FEATURES.spec.md from SPEC AGENT
- Chat API codebase from Phase IV

## Output
```
chat-api/
├── migrations/
│   └── 20250203_001_recurring_tasks.sql
├── services/
│   ├── recurring_tasks.py
│   ├── reminders.py
│   ├── tags_service.py
│   └── search_service.py
└── kafka_publisher.py
```

## Agent Prompt

```markdown
You are the FEATURES AGENT. Your job is to implement all Phase V advanced 
features FAST but CLEAN.

CRITICAL: Generate production-ready code with proper error handling.

Task 1: DATABASE MIGRATIONS
============================
Create: chat-api/migrations/20250203_001_recurring_tasks.sql

Based on ADVANCED_FEATURES spec, generate:
- Alter tasks table (recurrence_pattern, config, parent_task_id, is_recurring, due_at, timezone, priority, priority_color)
- Create tags table (id, user_id, name, color, created_at)
- Create task_tags junction (task_id, tag_id)
- Create reminders table (id, task_id, remind_at, type, status)
- Create notifications table (id, user_id, task_id, type, message, sent_at, read_at)
- Create recurrence_instances (parent_task_id, instance_task_id, created_at, completed_at)
- Add indices for performance

Requirements:
- Use BEGIN/COMMIT transaction
- Use IF NOT EXISTS for idempotency
- Add UNIQUE constraints where needed
- Include ON DELETE CASCADE for foreign keys
- Add CHECK constraints for enums
- Include helpful comments

Task 2: RECURRING TASKS SERVICE
================================
Create: chat-api/services/recurring_tasks.py

Implement:
1. RecurringTaskData model:
   - recurrence_pattern: str
   - recurrence_config: dict
   - end_date: Optional[datetime]

2. create_recurring_task(task_data, user_id) -> dict:
   - Extract recurrence info
   - Validate pattern
   - Mark is_recurring = True
   - Return task with recurrence metadata

3. handle_recurring_task_completion(task_id, user_id) -> Optional[int]:
   - Get completed task
   - Check if recurring or has parent
   - Build rrule from pattern/config
   - Calculate next occurrence
   - Create new task instance
   - Return new_task_id

4. build_rrule_from_pattern(pattern, config, start_date) -> rrule:
   - Pattern: daily, weekly, monthly, custom
   - Config: {days: [1,3,5], end_date: null}
   - Return rrule object ready to use

5. get_recurring_instances(parent_task_id) -> list:
   - Return all instances with details

6. cancel_future_occurrences(parent_task_id, start_from) -> int:
   - Delete future occurrences
   - Return count

Error handling:
- Invalid pattern → ValueError
- Invalid config → ValueError
- Database errors → log & raise

Task 3: REMINDERS & DUE DATES
==============================
Create: chat-api/services/reminders.py

Implement:
1. ReminderData model:
   - task_id, due_at, timezone, reminder_type
   - notification_channels, custom_minutes_before

2. parse_due_at_from_message(message: str) -> Optional[datetime]:
   - Support: "tomorrow 3pm", "next monday", "2025-02-10", "in 5 days"
   - Convert to UTC
   - Handle relative dates

3. calculate_reminder_times(due_at, reminder_type) -> list:
   - at_due: [due_at]
   - 1_hour_before: [due_at - 1h]
   - 1_day_before: [due_at - 1d]
   - multiple: all three
   - Handle timezone conversions

4. schedule_reminder_via_dapr(reminder_data, dapr_host) -> str:
   - POST to Dapr Jobs API
   - Body: {dueTime, data}
   - Handle failures gracefully
   - Return job_id

5. convert_timezone(dt, from_tz, to_tz) -> datetime:
   - Use pytz
   - Handle DST

6. cancel_scheduled_reminder(job_id) -> bool:
   - Cancel via Dapr

7. reschedule_reminder(task_id, new_due_at) -> bool:
   - Cancel old, schedule new

Database:
- Save reminders with status='scheduled'
- Update to 'sent' or 'failed' after

Task 4: PRIORITY & TAGS
=======================
Create: chat-api/services/tags_service.py
Create: chat-api/services/priority_service.py

TAGS SERVICE:
1. TagData model: name, color, description

2. create_tag(user_id, name, color) -> dict:
   - Validate name unique per user
   - Set default color
   - Save & return

3. add_tag_to_task(task_id, tag_id) -> bool:
   - Add to task_tags junction
   - Return success

4. add_tags_by_name(task_id, user_id, names: list) -> list:
   - For each name: find or create tag
   - Add to task
   - Return tag_ids

5. remove_tag_from_task(task_id, tag_id) -> bool:
   - Delete from junction
   - Return success

6. get_task_tags(task_id) -> list:
   - Join with details
   - Return list

7. get_user_tags(user_id) -> list:
   - With usage count
   - Sort by frequency

8. delete_tag(user_id, tag_id) -> bool:
   - Only if user owns
   - Remove from all tasks
   - Delete tag

PRIORITY SERVICE:
1. PriorityConfig enum:
   - low: #808080
   - medium: #FFA500
   - high: #FF6B6B
   - urgent: #8B0000

2. parse_priority_from_message(message) -> str:
   - Look for keywords
   - Default to medium

3. set_task_priority(task_id, priority) -> dict:
   - Validate priority value
   - Update & return task

4. get_priority_color(priority) -> str:
   - Return hex color

5. get_priority_number(priority) -> int:
   - low: 1, medium: 2, high: 3, urgent: 4

6. sort_tasks_by_priority(tasks, ascending) -> list:
   - Sort by number
   - Return sorted

Task 5: SEARCH/FILTER/SORT
==========================
Create: chat-api/services/search_service.py

Implement:
1. SearchQuery model:
   - q: str (search text)
   - status, priority, tags, due_date_from/to
   - created_by, sort_by, sort_order, page, page_size

2. full_text_search(query, user_id) -> list:
   - ILIKE search in title, description
   - Filter by user_id
   - Support wildcards
   - Return tasks

3. build_filter_query(filters, base_query) -> query:
   - Add WHERE clauses for each filter
   - status = X
   - priority IN (...)
   - tags JOIN
   - due_date range
   - created_by = X
   - Combine with AND

4. apply_sorting(query, sort_by, order) -> query:
   - priority: by priority_number
   - due_at: NULLS LAST
   - created_at, updated_at: by timestamp
   - asc/desc

5. paginate(query, page, size) -> dict:
   - offset = (page-1) * size
   - limit, offset
   - Return {items, total, page, pages}

6. search_tasks(user_id, params: SearchQuery) -> dict:
   - Build base query
   - Apply search
   - Apply filters
   - Apply sort
   - Apply pagination
   - Return results

7. get_search_suggestions(user_id, prefix) -> list:
   - Tag suggestions
   - Search history
   - Deduplicate

Add caching:
- Cache for 5 minutes
- Key: f"search:{user_id}:{query_hash}"
- Invalidate on create/update

Task 6: KAFKA PUBLISHER
=======================
Create: chat-api/kafka_publisher.py

Implement:
1. EventType enum:
   - task_created, task_updated, task_completed, deleted
   - recurring_task_spawned, reminder_due, task_tagged

2. BaseEvent model:
   - event_type, event_id (UUID), user_id, timestamp, metadata

3. TaskEvent(BaseEvent):
   - task_id, task_data, changes

4. ReminderEvent(BaseEvent):
   - task_id, title, due_at, remind_at, channels

5. KafkaPublisher class:
   - __init__(dapr_host)
   - async publish_event(topic, event) -> bool:
     - POST to Dapr Pub/Sub
     - Retry 3x with backoff
     - Log event
     - Return success
   
   - async publish_task_event(type, task_id, data, user_id, changes) -> bool:
     - Create TaskEvent
     - Publish to 'task-events'
   
   - async publish_reminder(task_id, title, due_at, remind_at, user_id, channels) -> bool:
     - Create ReminderEvent
     - Publish to 'reminders'
   
   - async publish_update(task_id, changes, user_id) -> bool:
     - Publish to 'task-updates'

Error handling:
- DaprUnavailable → log & raise
- Serialization error → log & skip
- Network error → retry with backoff
- Timeout → log warning

Logging:
- Info level: published events
- Error level: failures
- Include event_id for tracing

QUALITY REQUIREMENTS:
- All functions have type hints
- All functions have docstrings with examples
- All functions have error handling
- Add logging throughout
- Write unit tests for each module
- Test with real database locally

OUTPUT:
- 5 Python files: migrations, recurring, reminders, tags, search, publisher
- Each file: ready for production
- Include requirements.txt updates
- Include test files
```

## Success Criteria
✅ All 6 code files generated  
✅ Migrations tested on local Neon DB  
✅ Unit tests passing  
✅ Code reviewed for quality  
✅ Ready for KAFKA AGENT

---

# 🔄 Agent 3: KAFKA AGENT

## Purpose
Integrate Kafka into Chat API and create consumer services

## Input
- Chat API with features from FEATURES AGENT
- KAFKA_ARCHITECTURE.spec.md

## Output
```
chat-api/
├── kafka_producer.py (updated)
└── main.py (updated with publishing calls)

notification-service/
├── main.py
├── Dockerfile
└── requirements.txt

recurring-task-service/
├── main.py
├── Dockerfile
└── requirements.txt

k8s/kafka/
├── kafka-cluster.yaml
└── topics.yaml

k8s/dapr/
├── kafka-pubsub.yaml
├── statestore.yaml
└── kubernetes-secrets.yaml
```

## Agent Prompt

```markdown
You are the KAFKA AGENT. Your job is to integrate Kafka event streaming 
and create consumer services.

Task 1: UPDATE CHAT API WITH EVENT PUBLISHING
==============================================

Modify: chat-api/main.py

After task creation, add:
```python
from chat_api.kafka_producer import KafkaPublisher

publisher = KafkaPublisher(dapr_host=os.getenv('DAPR_HOST', 'http://localhost:3500'))

@app.post("/api/chat")
async def chat(message: str, user_id: str):
    # ... create task ...
    
    # Publish task-created event
    await publisher.publish_task_event(
        event_type="created",
        task_id=task.id,
        task_data=task.dict(),
        user_id=user_id
    )
    
    # If due date, publish reminder event
    if task.due_at:
        await publisher.publish_reminder(
            task_id=task.id,
            title=task.title,
            due_at=task.due_at,
            remind_at=calculate_remind_time(task.due_at),
            user_id=user_id,
            channels=["email", "push"]
        )
```

After task completion:
```python
@app.post("/api/tasks/{task_id}/complete")
async def complete_task(task_id: int, user_id: str):
    task = await db.tasks.update(task_id, {"status": "completed"})
    
    # Publish task-completed event
    await publisher.publish_task_event(
        event_type="completed",
        task_id=task_id,
        task_data=task.dict(),
        user_id=user_id
    )
    
    return {"status": "completed"}
```

Make sure:
- All task operations publish events
- Error handling for publishing failures
- Logging at key points
- Non-blocking publishing (async)

Task 2: CREATE NOTIFICATION SERVICE
====================================
Create: notification-service/main.py

```python
from fastapi import FastAPI, Request
import httpx
import json
from datetime import datetime
from sqlalchemy import create_engine
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

app = FastAPI()

@app.post("/dapr/subscribe")
async def subscribe():
    """Return Dapr pub/sub subscription"""
    return [{
        "pubsub": "kafka-pubsub",
        "topic": "reminders",
        "route": "/api/reminder"
    }]

@app.post("/api/reminder")
async def handle_reminder_event(request: Request):
    """Consume reminder events from Kafka"""
    event = await request.json()
    
    # Schedule notification via Dapr Jobs API
    async with httpx.AsyncClient() as client:
        await client.post(
            "http://localhost:3500/v1.0-alpha1/jobs/reminder-task-{event['task_id']}",
            json={
                "dueTime": event["remind_at"],
                "data": {
                    "task_id": event["task_id"],
                    "user_id": event["user_id"],
                    "title": event["title"]
                }
            }
        )
    
    return {"status": "scheduled"}

@app.post("/api/jobs/trigger")
async def handle_job_trigger(request: Request):
    """Called by Dapr when reminder is due"""
    job_data = await request.json()
    
    task_id = job_data["data"]["task_id"]
    user_id = job_data["data"]["user_id"]
    title = job_data["data"]["title"]
    
    # Send notification
    await send_email(user_id, title)
    
    return {"status": "SUCCESS"}

async def send_email(user_id: str, title: str):
    """Send email via SendGrid"""
    
    # Get user email from DB
    user = await db.users.get(user_id)
    
    msg = Mail(
        from_email="noreply@todoapp.com",
        to_emails=user.email,
        subject=f"Reminder: {title}",
        html_content=f"<p>Your task '{title}' is due now!</p>"
    )
    
    sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
    await sg.send(msg)
    
    # Save notification
    await db.notifications.create({
        "user_id": user_id,
        "type": "email",
        "message": f"Reminder for {title}",
        "sent_at": datetime.utcnow()
    })

@app.get("/health")
async def health():
    return {"status": "healthy"}
```

Task 3: CREATE RECURRING TASK SERVICE
======================================
Create: recurring-task-service/main.py

```python
from fastapi import FastAPI, Request
import httpx
from datetime import datetime
from dateutil.rrule import rrulestr

app = FastAPI()

@app.post("/dapr/subscribe")
async def subscribe():
    """Return Dapr pub/sub subscription"""
    return [{
        "pubsub": "kafka-pubsub",
        "topic": "task-events",
        "route": "/api/task-event"
    }]

@app.post("/api/task-event")
async def handle_task_event(request: Request):
    """Consume task events from Kafka"""
    event = await request.json()
    
    # Only process completed events for recurring tasks
    if event["event_type"] != "completed":
        return {"status": "ignored"}
    
    task = event["task_data"]
    if not task.get("is_recurring") and not task.get("parent_task_id"):
        return {"status": "ignored"}
    
    # Get parent task details
    parent_task = await db.tasks.get(task.get("parent_task_id") or task["id"])
    
    # Calculate next occurrence
    next_due = await calculate_next_occurrence(parent_task)
    
    if not next_due:
        return {"status": "no_more_occurrences"}
    
    # Create new task instance
    new_task = await db.tasks.create({
        "title": parent_task.title,
        "description": parent_task.description,
        "priority": parent_task.priority,
        "due_at": next_due,
        "parent_task_id": parent_task.id,
        "status": "pending",
        "user_id": event["user_id"]
    })
    
    # Record in recurrence_instances
    await db.recurrence_instances.create({
        "parent_task_id": parent_task.id,
        "instance_task_id": new_task.id,
        "created_at": datetime.utcnow()
    })
    
    # Publish new task created event
    async with httpx.AsyncClient() as client:
        await client.post(
            "http://localhost:3500/v1.0/publish/kafka-pubsub/task-events",
            json={
                "event_type": "created",
                "task_id": new_task.id,
                "task_data": new_task.dict(),
                "user_id": event["user_id"],
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        )
    
    return {"status": "created", "next_task_id": new_task.id}

async def calculate_next_occurrence(parent_task):
    """Calculate next occurrence date"""
    
    pattern = parent_task.recurrence_pattern
    config = parent_task.recurrence_config
    
    if pattern == "daily":
        return datetime.utcnow() + timedelta(days=1)
    elif pattern == "weekly":
        return datetime.utcnow() + timedelta(weeks=1)
    elif pattern == "monthly":
        return datetime.utcnow() + timedelta(days=30)
    
    return None

@app.get("/health")
async def health():
    return {"status": "healthy"}
```

Task 4: CREATE KAFKA CLUSTER MANIFEST
======================================
Create: k8s/kafka/kafka-cluster.yaml

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: taskflow-kafka
  namespace: kafka
spec:
  kafka:
    version: 3.6.0
    replicas: 1
    listeners:
      - name: plain
        port: 9092
        type: internal
        tls: false
    storage:
      type: ephemeral
    config:
      offsets.topic.replication.factor: 1
      transaction.state.log.replication.factor: 1
      transaction.state.log.min.isr: 1
      log.retention.hours: 168
      log.segment.bytes: 1073741824
      log.retention.check.interval.ms: 300000
      num.network.threads: 8
      num.io.threads: 8
      socket.send.buffer.bytes: 102400
      socket.receive.buffer.bytes: 102400
      socket.request.max.bytes: 104857600
  zookeeper:
    replicas: 1
    storage:
      type: ephemeral
  entityOperator:
    topicOperator: {}
    userOperator: {}
```

Task 5: CREATE KAFKA TOPICS MANIFEST
====================================
Create: k8s/kafka/topics.yaml

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-events
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000
    min.insync.replicas: 1
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: reminders
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 259200000
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-updates
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 86400000
```

Task 6: CREATE DAPR COMPONENTS
==============================
Create: k8s/dapr/kafka-pubsub.yaml

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: dapr-components
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "taskflow-kafka-kafka-brokers.kafka:9092"
    - name: consumerGroup
      value: "todo-service"
    - name: clientID
      value: "todo-service-client"
    - name: authType
      value: "none"
    - name: maxPollRecords
      value: "10"
```

Create: k8s/dapr/statestore.yaml

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: dapr-components
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: todo-secrets
        key: neon-url
```

REQUIREMENTS:
- Notification service uses SendGrid (pip install sendgrid)
- Recurring service uses dateutil (pip install python-dateutil)
- Both use httpx for Dapr calls (pip install httpx)
- Both connect to Neon DB (pip install sqlalchemy asyncpg)
- Both have Dockerfiles for containerization
- Both have health check endpoints
- Both handle errors gracefully
- Both have structured logging

OUTPUT:
- Updated Chat API with event publishing
- Notification Service (complete)
- Recurring Task Service (complete)
- Kafka cluster manifest
- Kafka topics manifest
- Dapr components (all 3)
- Dockerfiles for both services
- Requirements.txt for both services
```

## Success Criteria
✅ Chat API publishes events to Kafka  
✅ Consumers subscribed to topics  
✅ Events flowing end-to-end  
✅ Services processing events correctly  
✅ Ready for KUBE AGENT

---

# 🐳 Agent 4: KUBE AGENT

## Purpose
Deploy everything to Minikube with full validation

## Input
- All code from FEATURES AGENT and KAFKA AGENT
- MINIKUBE_DEPLOYMENT.spec.md

## Output
```
k8s/
├── deployments/
│   ├── chat-api.yaml
│   ├── notification-service.yaml
│   ├── recurring-task-service.yaml
│   └── ingress.yaml
├── dapr/
│   └── (components from KAFKA AGENT)
├── kafka/
│   └── (cluster & topics from KAFKA AGENT)
└── monitoring/
    ├── prometheus.yaml
    └── loki.yaml

scripts/
├── setup-minikube.sh
├── deploy-minikube.sh
└── test-minikube.sh
```

## Agent Prompt (2000+ chars - in Agent 5 file)

---

# ☁️ Agent 5: CLOUD AGENT

## Purpose
Deploy to OCI OKE with CI/CD pipeline

## Input
- Working Minikube deployment from KUBE AGENT
- OCI_DEPLOYMENT.spec.md

## Output
```
.github/workflows/
└── deploy-oci.yaml

k8s/oci/
├── namespace.yaml
├── registry-secret.yaml
├── monitoring/
│   ├── prometheus.yaml
│   └── loki.yaml
├── ingress/
│   ├── cert-issuer.yaml
│   └── ingress.yaml
└── deployments/
    └── (with OCI Registry image URLs)

scripts/
├── setup-oci.sh
├── deploy-oci.sh
└── monitor-oci.sh

docs/
├── OCI_SETUP.md
├── CI_CD_PIPELINE.md
└── MONITORING.md
```

## Agent Prompt

```markdown
You are the CLOUD AGENT. Deploy Phase V to production on OCI OKE.

... (detailed prompt in next file)
```

---

## 🎯 Master Orchestration Workflow

```bash
# STEP 1: SPEC AGENT (1 day)
claude --spec "Generate all Phase V specs..."
→ Output: 5 spec files in /specs/phase-v/

# STEP 2: FEATURES AGENT (4 days)
claude --features "Implement all features..."
→ Output: 6 code files in /chat-api/services/

# STEP 3: KAFKA AGENT (3 days)
claude --kafka "Integrate Kafka..."
→ Output: Services + manifests

# STEP 4: KUBE AGENT (3 days)
claude --kube "Deploy to Minikube..."
→ Output: K8s manifests + scripts

# STEP 5: CLOUD AGENT (3 days)
claude --cloud "Deploy to OCI..."
→ Output: CI/CD + monitoring

# STEP 6: TESTING & VALIDATION (2 days)
claude --testing "Run full test suite..."
→ Output: All tests passing ✅

TOTAL: ~14 days (2 weeks) PHASE V COMPLETE! 🚀
```

---

## 📊 Agent Execution Timeline

```
Week 1:
Mon: SPEC AGENT   ├─ Task 1 (Day 1)
Tue: FEATURES AGENT ├─ Tasks 1-2 (Days 1-2)
Wed: FEATURES AGENT ├─ Tasks 3-4 (Days 2-3)
Thu: FEATURES AGENT ├─ Tasks 5-6 (Days 3-4)
Fri: KAFKA AGENT   ├─ Tasks 1-2 (Days 1-2)

Week 2:
Mon: KAFKA AGENT    ├─ Tasks 3-6 (Days 2-3)
Tue: KUBE AGENT    ├─ Tasks 1-3 (Days 1-2)
Wed: KUBE AGENT    ├─ Tasks 4-6 (Days 2-3)
Thu: CLOUD AGENT   ├─ Tasks 1-3 (Days 1-2)
Fri: CLOUD AGENT   ├─ Tasks 4-6 (Days 2-3)

Week 3:
Mon: TESTING AGENT  ├─ Full validation
Tue: TESTING AGENT  ├─ Load testing
Wed: DOCUMENTATION ├─ README, runbooks
Thu: FINAL CHECK   ├─ Production ready
Fri: PHASE V DONE! ✅
```

---

## 🔗 Agent Communication

```
SPEC AGENT → Output specs
     ↓
FEATURES AGENT → Uses specs to implement
     ↓
KAFKA AGENT → Uses features + specs to integrate
     ↓
KUBE AGENT → Uses all outputs for K8s deployment
     ↓
CLOUD AGENT → Uses KUBE output for cloud deployment
     ↓
TESTING AGENT → Validates everything
     ↓
MASTER AGENT → Tracks progress, coordinates next steps
```

---

## ✅ Success Criteria

Each agent declares success when:

**SPEC AGENT:** ✅
- All 5 specs complete
- Cross-references validated
- Code examples tested

**FEATURES AGENT:** ✅
- All 6 code files generated
- Unit tests passing
- Code review approved

**KAFKA AGENT:** ✅
- Event publishing working
- Consumers processing events
- E2E tests passing

**KUBE AGENT:** ✅
- Minikube deployment complete
- All services healthy
- Local testing passing

**CLOUD AGENT:** ✅
- OCI deployment complete
- CI/CD working
- Production monitoring active

**TESTING AGENT:** ✅
- All tests passing
- Security audit passed
- Performance targets met

---

**Ready to unleash the agents? Pick your starting agent and go! 🚀**
