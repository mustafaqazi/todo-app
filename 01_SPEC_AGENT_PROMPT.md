# 🎯 AGENT 1: SPEC AGENT
## Generate all Phase V specifications in 1 day

---

# COPY-PASTE PROMPT FOR CLAUDE CODE

```
You are the SPEC AGENT for Phase V Todo Chatbot. Your job is to create 
comprehensive specifications in parallel that will guide ALL implementation.

Project Context:
- Previous Phase (IV) complete
- Tech Stack: FastAPI, Neon PostgreSQL, Kafka, Dapr, Kubernetes
- Target: Production-ready event-driven system
- Timeline: 2 weeks for full Phase V

CRITICAL INSTRUCTIONS:
======================
1. Generate FIVE specification files simultaneously
2. Each spec MUST be complete, detailed, and ready for developers
3. Include examples, schemas, manifests, code snippets
4. Cross-reference between specs where relevant
5. Output ready for GitHub /specs/phase-v/ directory
6. Use clear markdown with code blocks

================================================================================
SPEC 1: ADVANCED_FEATURES.spec.md
================================================================================

Create a comprehensive specification for all Phase V advanced features.

INCLUDE:
---------

1. RECURRING TASKS
   - Database schema changes:
     * recurrence_pattern VARCHAR(50): 'daily', 'weekly', 'monthly', 'custom'
     * recurrence_config JSONB: {days: [1,3,5], end_date: '2025-12-31'}
     * parent_task_id INTEGER: reference to parent recurring task
     * is_recurring BOOLEAN: flag for recurring tasks
   - Support patterns:
     * daily: repeat every N days
     * weekly: repeat on specific days of week (Mon, Wed, Fri)
     * monthly: repeat on specific day of month
     * custom: use rrule string
   - API endpoints:
     * POST /api/tasks with recurrence_pattern
     * PATCH /api/tasks/{id}/recurrence to modify pattern
     * DELETE /api/tasks/{id}/occurrences/{date} to cancel specific occurrence
   - Behavior:
     * When task marked complete, auto-create next occurrence
     * Handle end_date - stop creating after this date
     * Allow modifying/deleting future occurrences
   - Kafka event schema:
     * Include complete JSON example
     * Fields: event_type, task_id, recurrence_pattern, recurrence_config, timestamp
   - Acceptance criteria:
     * Create weekly task (Mon, Wed, Fri)
     * Complete Tuesday → next Mon still created, Wed still created
     * Modify pattern → future occurrences respect new pattern
     * End date reached → no more occurrences created

2. DUE DATES & REMINDERS
   - Database additions:
     * due_at TIMESTAMP WITH TIME ZONE: when task is due
     * timezone VARCHAR(50): user's timezone (America/New_York, etc)
     * reminders table: id, task_id, remind_at, reminder_type, status
     * notifications table: id, user_id, task_id, type, message, sent_at, read_at
   - Reminder types:
     * at_due: send at exact due time
     * 1_hour_before: send 1 hour before due time
     * 1_day_before: send 1 day before due time
     * custom: configurable minutes before
   - Notification channels:
     * email: via SendGrid
     * push: via Firebase (optional)
     * in_app: saved to notifications table
   - Timezone handling:
     * Store user timezone
     * Convert due_at to user timezone for display
     * Calculate reminders in user timezone
   - Dapr Jobs API integration:
     * Schedule reminder at exact time (not polling)
     * Dapr calls /api/jobs/trigger when time reached
     * Service handles the callback
   - Kafka event schema:
     * Include JSON with task_id, due_at, remind_at, channels, user_id
   - Acceptance criteria:
     * Create task with due_at = tomorrow 3pm (Eastern time)
     * Schedule 1-hour-before reminder
     * At exact time, notification sent
     * Multiple reminders: 1d before, 1h before, at due - all sent correctly

3. PRIORITY & TAGS SYSTEM
   - Priority levels:
     * low: gray (#808080) - 1
     * medium: orange (#FFA500) - 2
     * high: red (#FF6B6B) - 3
     * urgent: dark red (#8B0000) - 4
   - Priority effects:
     * UI coloring
     * Default sort order (urgent first)
     * Filter by priority
   - Tags system:
     * tags table: id, user_id, name, color, created_at
     * task_tags junction: task_id, tag_id (many-to-many)
     * User can create/edit/delete tags
     * Auto-create tag if doesn't exist when adding to task
   - Operations:
     * Create tag: POST /api/tags {name, color}
     * Add tag to task: POST /api/tasks/{id}/tags {tag_id}
     * Add tags by name: POST /api/tasks/{id}/tags/by-name {tags: ['work', 'urgent']}
     * Remove tag: DELETE /api/tasks/{id}/tags/{tag_id}
     * Get all user tags: GET /api/tags
   - Acceptance criteria:
     * Create 'work' tag
     * Add to task
     * Filter tasks by tag
     * Multiple tags per task
     * Delete tag → removed from all tasks

4. SEARCH, FILTER, SORT
   - Full-text search:
     * Search in: title, description
     * Case-insensitive
     * Support wildcards: * (any) and ? (single char)
     * Return relevance score
   - Filters (combinable with AND):
     * status: pending, completed, archived
     * priority: low, medium, high, urgent (can select multiple)
     * tags: filter by tag names (can select multiple)
     * due_date_from / due_date_to: date range
     * created_by: user_id
   - Sort options:
     * priority: by priority_number (urgent first by default)
     * due_at: by due date (soonest first)
     * created_at: newest/oldest
     * updated_at: most recently changed
   - Pagination:
     * page: 1-based page number
     * page_size: items per page (default 20, max 100)
     * Response: {items: [...], total: int, page: int, pages: int}
   - API example:
     * GET /api/tasks/search?q=grocery&status=pending&priority=high,urgent&tags=shopping&sort=due_at&sort_order=asc&page=1&page_size=20
   - Performance:
     * Add indices on: title (ILIKE), tags, priority, due_at, status
     * Full-text search can use PostgreSQL trigram or ILIKE
     * Cache search results for 5 minutes
   - Acceptance criteria:
     * Search "buy" finds "buy milk" and "buying groceries"
     * Filter by multiple priorities works with AND
     * Sort by priority then due_at
     * Pagination correctly splits results

5. DATABASE SCHEMA MIGRATION

Complete SQL migration file:
- Include comments explaining each section
- Use IF NOT EXISTS for idempotency
- Add UNIQUE constraints where needed
- Add CHECK constraints for enums
- Add ON DELETE CASCADE for foreign keys
- Create indices for performance
- Example provided below:

```sql
-- migrations/20250203_001_recurring_tasks.sql
BEGIN;

-- Modify tasks table to add new columns
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS (
  recurrence_pattern VARCHAR(50),
  recurrence_config JSONB,
  parent_task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  is_recurring BOOLEAN DEFAULT FALSE,
  due_at TIMESTAMP WITH TIME ZONE,
  timezone VARCHAR(50) DEFAULT 'UTC',
  priority VARCHAR(20) DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
  priority_color VARCHAR(10)
);

-- Create tags table
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) NOT NULL,
  name VARCHAR(100) NOT NULL,
  color VARCHAR(10),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name)
);

-- Create task_tags junction table
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (task_id, tag_id)
);

-- Create reminders table
CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE NOT NULL,
  remind_at TIMESTAMP WITH TIME ZONE NOT NULL,
  reminder_type VARCHAR(50) CHECK(reminder_type IN ('at_due', '1_hour_before', '1_day_before', 'custom')),
  status VARCHAR(20) DEFAULT 'scheduled' CHECK(status IN ('scheduled', 'sent', 'failed')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create notifications table
CREATE TABLE IF NOT EXISTS notifications (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) NOT NULL,
  task_id INTEGER,
  type VARCHAR(50) CHECK(type IN ('email', 'push', 'in_app')),
  message TEXT,
  sent_at TIMESTAMP,
  read_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create recurrence_instances table
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  parent_task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE NOT NULL,
  instance_task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP
);

-- Create indices for performance
CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence ON tasks(parent_task_id, is_recurring);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
CREATE INDEX IF NOT EXISTS idx_reminders_task_status ON reminders(task_id, status);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_tags_user ON tags(user_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_parent ON recurrence_instances(parent_task_id);

COMMIT;
```

================================================================================
SPEC 2: KAFKA_ARCHITECTURE.spec.md
================================================================================

Create comprehensive Kafka architecture specification.

INCLUDE:

1. KAFKA TOPICS DESIGN
   - Topic: task-events
     * Partitions: 3 (for parallelism)
     * Replicas: 1 (Minikube), 3 (Production)
     * Retention: 7 days (604,800,000 ms)
     * Producers: Chat API (MCP tools)
     * Consumers: Recurring Task Service, Audit Service
     * Purpose: All task CRUD operations
     * Partition key: task_id (all events for same task go to same partition)
   
   - Topic: reminders
     * Partitions: 2
     * Replicas: 1 (Minikube), 3 (Production)
     * Retention: 3 days
     * Producers: Chat API (when due_at set)
     * Consumers: Notification Service
     * Purpose: Reminder scheduling
     * Partition key: user_id (user reminders together)
   
   - Topic: task-updates
     * Partitions: 2
     * Replicas: 1
     * Retention: 1 day (real-time only)
     * Producers: Chat API
     * Consumers: WebSocket Service (real-time sync)
     * Purpose: Notify all clients of changes
     * Partition key: user_id

2. EVENT SCHEMAS (JSON)

TaskEvent:
```json
{
  "event_id": "uuid-here",
  "event_type": "created|updated|completed|deleted",
  "task_id": 123,
  "task_data": {
    "id": 123,
    "title": "Buy groceries",
    "description": "Milk, bread, eggs",
    "status": "pending",
    "priority": "high",
    "due_at": "2025-02-10T18:00:00Z",
    "timezone": "America/New_York",
    "recurrence_pattern": "weekly",
    "recurrence_config": {
      "days": [0, 2, 4],
      "end_date": "2025-12-31"
    },
    "is_recurring": true,
    "parent_task_id": null,
    "created_at": "2025-02-03T10:00:00Z",
    "updated_at": "2025-02-03T10:00:00Z",
    "tags": ["shopping", "important"]
  },
  "changes": {
    "status": {"old": "pending", "new": "completed"},
    "updated_at": "2025-02-03T10:30:00Z"
  },
  "user_id": "user-uuid-here",
  "timestamp": "2025-02-03T10:30:00Z"
}
```

ReminderEvent:
```json
{
  "event_id": "uuid-here",
  "task_id": 123,
  "title": "Buy groceries",
  "due_at": "2025-02-10T18:00:00Z",
  "remind_at": "2025-02-10T17:00:00Z",
  "reminder_type": "1_hour_before",
  "user_id": "user-uuid-here",
  "user_timezone": "America/New_York",
  "notification_channels": ["email", "push", "in_app"],
  "timestamp": "2025-02-03T10:00:00Z"
}
```

TaskUpdateEvent (for WebSocket):
```json
{
  "event_id": "uuid-here",
  "event_type": "updated",
  "task_id": 123,
  "changes": {
    "status": "completed",
    "updated_at": "2025-02-03T10:30:00Z"
  },
  "user_id": "user-uuid-here",
  "timestamp": "2025-02-03T10:30:00Z"
}
```

3. PRODUCER-CONSUMER MAPPING

Chat API (Producer):
- Publishes task-events on: create, update, complete, delete
- Publishes reminders on: set due_at
- Publishes task-updates on: any change
- Publishes recurring_task_spawned on: auto-create next

Recurring Task Service (Consumer):
- Subscribes to task-events
- Filters: event_type = "completed" and task.is_recurring = true
- Action: Calculate next occurrence, create new task instance
- Publishes back to task-events (new task created)

Notification Service (Consumer):
- Subscribes to reminders topic
- Action: Schedule notification via Dapr Jobs API
- Publishes to in-app notifications

Audit Service (Consumer):
- Subscribes to task-events
- Action: Log all events to audit_log table
- Used for compliance, tracking, debugging

4. ERROR HANDLING STRATEGY

Dead Letter Queue (DLQ):
- Kafka topic: task-events-dlq
- When consumer fails 3 times
- Operator reviews and reprocesses
- Example: Task event fails to create new recurring instance

Retry Logic:
- Consumer fails → log error → retry with exponential backoff
- Retry 1: 1 second
- Retry 2: 2 seconds
- Retry 3: 4 seconds
- On 4th failure → send to DLQ

Monitoring:
- Track consumer lag per topic
- Alert if lag > 1 minute
- Track DLQ messages
- Alert if DLQ messages arrive

================================================================================
SPEC 3: DAPR_INTEGRATION.spec.md
================================================================================

Create Dapr integration specification.

INCLUDE:

1. DAPR COMPONENTS NEEDED

kafka-pubsub Component:
- Type: pubsub.kafka
- Purpose: Abstract Kafka behind HTTP API
- Services use: POST /v1.0/publish/{pubsub}/{topic}
- Services use: Subscribe via HTTP endpoint
- Config:
  * brokers: taskflow-kafka-kafka-brokers.kafka:9092
  * consumerGroup: todo-service
  * authType: none (local), sasl (cloud)

statestore Component:
- Type: state.postgresql
- Purpose: Store conversation state (optional optimization)
- Services use: POST /v1.0/state/{storename}
- Config:
  * connectionString: Neon DB connection
  * tableName: dapr_state

kubernetes-secrets Component:
- Type: secretstores.kubernetes
- Purpose: Retrieve secrets from K8s
- Services use: GET /v1.0/secrets/{store}/{key}
- Config: None needed, uses K8s default

2. SERVICE-TO-SERVICE COMMUNICATION

Example: Chat API → Notification Service

Direct call via Dapr Service Invocation:
```
POST http://localhost:3500/v1.0/invoke/{app-id}/method/{method-name}
```

Example:
```
POST http://localhost:3500/v1.0/invoke/notification-service/method/api/send
Body: {
  "user_id": "...",
  "message": "Task due soon"
}
```

Benefits:
- Automatic service discovery
- Built-in retries
- mTLS encryption
- Circuit breaker pattern

3. DAPR COMPONENT YAML EXAMPLES

For kubernetes-secrets:
```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: dapr-components
spec:
  type: secretstores.kubernetes
  version: v1
```

Usage in pod:
```python
async with httpx.AsyncClient() as client:
    response = await client.get(
        "http://localhost:3500/v1.0/secrets/kubernetes-secrets/openai-api-key"
    )
    api_key = response.json()["openai-api-key"]
```

4. POD ANNOTATIONS FOR DAPR

Every pod needs:
```yaml
metadata:
  annotations:
    dapr.io/enabled: "true"
    dapr.io/app-id: "chat-api"
    dapr.io/app-port: "8000"
```

Dapr sidecar auto-injected on these annotations.

================================================================================
SPEC 4: MINIKUBE_DEPLOYMENT.spec.md
================================================================================

Create Minikube deployment specification.

INCLUDE:

1. PREREQUISITES CHECK

Commands to verify:
```bash
minikube version       # Should be 1.30+
docker --version       # Should be 20.10+
kubectl version        # Should be 1.25+
dapr --version         # Should be 1.10+
helm version           # Should be 3.10+
```

2. MINIKUBE CLUSTER SETUP

Start cluster:
```bash
minikube start \\
  --cpus=4 \\
  --memory=6144 \\
  --disk-size=20000mb \\
  --driver=docker
```

Enable add-ons:
```bash
minikube addons enable ingress
minikube addons enable ingress-dns
minikube addons enable metrics-server
```

3. DAPR INSTALLATION

Initialize:
```bash
dapr init -k --namespace dapr-system
```

Verify:
```bash
dapr status -k
kubectl get pods -n dapr-system
```

4. KAFKA DEPLOYMENT (STRIMZI)

Install operator:
```bash
kubectl create namespace kafka
kubectl apply -f https://github.com/strimzi/strimzi-kafka-operator/releases/download/0.37.0/strimzi-cluster-operator-0.37.0.yaml -n kafka
```

Deploy cluster and topics (see KAFKA_ARCHITECTURE spec for manifests)

5. APPLICATION DEPLOYMENT

Create todo-app namespace:
```bash
kubectl create namespace todo-app
```

Deploy Chat API:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: todo-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: chat-api
  template:
    metadata:
      labels:
        app: chat-api
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "chat-api"
        dapr.io/app-port: "8000"
    spec:
      containers:
      - name: chat-api
        image: chat-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: openai-key
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 1000m
            memory: 1Gi
```

6. VERIFICATION STEPS

```bash
# Check all pods running
kubectl get pods -n todo-app
kubectl get pods -n kafka
kubectl get pods -n dapr-system

# Check services
kubectl get svc -n todo-app

# Access Chat API
kubectl port-forward -n todo-app svc/chat-api 8000:8000 &
curl http://localhost:8000/health
```

================================================================================
SPEC 5: OCI_DEPLOYMENT.spec.md
================================================================================

Create OCI cloud deployment specification.

INCLUDE:

1. OCI ACCOUNT & FREE TIER

Sign up: https://www.oracle.com/cloud/free/

Always Free tier includes:
- 2 OCPU Ampere A1 Compute instances
- Up to 4 OCPU and 24 GB RAM for OKE
- 20 GB Block Storage
- 10 GB Database storage
- No credit card charges after trial

2. OKE CLUSTER CREATION

Via OCI Console:
- Service: Container Engine for Kubernetes (OKE)
- Create Cluster
- Name: todo-app-cluster
- Kubernetes Version: Latest (1.28+)
- Virtual Cloud Network: Create new VCN
- Node Pool: 1 node
- Node Shape: Ampere A1 Compute (4 OCPU, 24 GB RAM - Always Free)

Via CLI:
```bash
oci ce cluster create \\
  --name todo-app-cluster \\
  --kubernetes-version v1.28.0 \\
  --vcn-id <VCN_OCID>

oci ce cluster create-kubeconfig \\
  --cluster-id <CLUSTER_OCID> \\
  --file $HOME/.kube/config

kubectl cluster-info
```

3. DAPR & KAFKA SETUP

Same as Minikube:
- Install Dapr on OKE
- Deploy Kafka (Strimzi) OR use Redpanda Cloud

Redpanda Cloud recommended:
- Sign up: redpanda.com/cloud
- Create Serverless cluster (free tier)
- Copy bootstrap server and credentials
- Update Dapr component

4. IMAGE REGISTRY

Create OCI Container Registry:
- Registry name: todo-app
- Region: Phoenix (us-phoenix-1)

Push images:
```bash
docker build -t chat-api:latest ./chat-api
docker tag chat-api:latest <oci-registry>/todo-app/chat-api:latest
docker push <oci-registry>/todo-app/chat-api:latest
```

5. INGRESS & TLS

Install cert-manager:
```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

Create ClusterIssuer:
```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: your-email@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
```

Create Ingress:
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: todo-ingress
  namespace: todo-app
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
  - hosts:
    - todoapi.example.com
    secretName: todo-tls
  rules:
  - host: todoapi.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: chat-api
            port:
              number: 8000
```

6. CI/CD PIPELINE

GitHub Actions workflow:
```yaml
name: Deploy to OCI

on:
  push:
    branches: [main]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker images
      run: |
        docker build -t chat-api:${{ github.sha }} ./chat-api/
        docker build -t notification-service:${{ github.sha }} ./notification-service/
        docker build -t recurring-task-service:${{ github.sha }} ./recurring-task-service/
    
    - name: Push to OCI Registry
      run: |
        echo "${{ secrets.OCI_AUTH_TOKEN }}" | docker login -u ${{ secrets.OCI_USERNAME }} --password-stdin ${{ secrets.OCI_REGISTRY }}
        docker tag chat-api:${{ github.sha }} ${{ secrets.OCI_REGISTRY }}/todo-app/chat-api:latest
        docker push ${{ secrets.OCI_REGISTRY }}/todo-app/chat-api:latest
        # ... repeat for other services
    
    - name: Deploy to OKE
      run: |
        mkdir -p $HOME/.kube
        echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > $HOME/.kube/config
        kubectl apply -f k8s/oci/
        kubectl rollout status deployment/chat-api -n todo-app
```

7. MONITORING & LOGGING

Deploy Prometheus:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus
  namespace: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: prometheus
  template:
    metadata:
      labels:
        app: prometheus
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus:latest
        ports:
        - containerPort: 9090
```

Deploy Loki (similar pattern)

Query dashboards in Grafana:
- Dapr metrics
- Kafka lag
- Request latency
- Error rates

================================================================================

OUTPUT FORMAT:
===============

Create 5 separate markdown files:

/specs/phase-v/
├── 01-advanced-features.spec.md          (3000+ words)
├── 02-kafka-architecture.spec.md         (2000+ words)
├── 03-dapr-integration.spec.md           (1500+ words)
├── 04-minikube-deployment.spec.md        (2000+ words)
└── 05-oci-deployment.spec.md             (2500+ words)

Each file:
- Clear markdown formatting with ## and ### headers
- Complete code examples ready to copy-paste
- Database schema with SQL
- YAML manifests
- JSON examples
- Acceptance criteria for testing
- Cross-references to other specs where relevant

These specs will be the SOURCE OF TRUTH for all implementation.
```

---

## ✅ SPEC AGENT Success Criteria

After running the above prompt:

- ✅ 5 comprehensive spec files created
- ✅ All code examples testable
- ✅ All manifests valid YAML
- ✅ Cross-references working
- ✅ Ready for FEATURES AGENT

---

## 🚀 Next Steps

1. Copy entire prompt above
2. Paste into Claude Code
3. Run and review specs
4. Commit to GitHub: `/specs/phase-v/`
5. Proceed to FEATURES AGENT prompt
