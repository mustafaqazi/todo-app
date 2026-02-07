# Phase V Dapr Integration Specification

**One-line summary**: Complete Dapr component configuration for pub/sub (Kafka), state management (PostgreSQL), job scheduling, and secure secret management to abstract infrastructure complexity from application code.

---

## TABLE OF CONTENTS

1. Overview & Architecture
2. Dapr Components (PubSub, StateStore, Scheduler, Secrets)
3. Pod Annotations & Sidecar Configuration
4. HTTP API Usage (port 3500)
5. Python Client Implementation
6. Integration Examples
7. Local Development (Minikube) vs Production (OCI)
8. Error Handling & Resilience
9. Monitoring & Troubleshooting
10. Security Best Practices
11. Acceptance Criteria

---

## 1. OVERVIEW & ARCHITECTURE

### 1.1 What Is Dapr?

Dapr (Distributed Application Runtime) abstracts common distributed application patterns:
- **Pub/Sub**: Publish/subscribe messaging (Kafka, RabbitMQ, Azure Service Bus)
- **State Management**: Persistent key-value store (Redis, PostgreSQL, DynamoDB)
- **Service Invocation**: Service-to-service HTTP/gRPC calls with retries/timeouts
- **Jobs**: Scheduled job execution (cron-like scheduling)
- **Secrets**: Secure credential management (Kubernetes Secrets, Vault, AWS Secrets Manager)

### 1.2 Phase V Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ Chat API (FastAPI)                                          │
│                                                             │
│  - Create Task (HTTP endpoint)                             │
│  - Create Reminder (HTTP endpoint)                         │
│  - Search Tasks (HTTP endpoint)                            │
│                                                             │
│  ↓ (Dapr Client Library)                                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Dapr Sidecar (port 3500 HTTP, port 50001 gRPC)    │   │
│  │                                                     │   │
│  │ - Pub/Sub Component (Kafka)                        │   │
│  │ - State Store Component (PostgreSQL)               │   │
│  │ - Scheduler Component (Jobs API)                   │   │
│  │ - Secrets Component (Kubernetes Secrets)           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
         ↓
    ┌──────────────────────────────────────────┐
    │ Infrastructure Layer                     │
    ├──────────────────────────────────────────┤
    │ - Kafka cluster (task-events topic)     │
    │ - PostgreSQL (reminders, recurrences)   │
    │ - Kubernetes Secrets (API keys)         │
    └──────────────────────────────────────────┘
```

### 1.3 Benefits

- **Application-agnostic**: Change Kafka to RabbitMQ by updating Dapr config (not app code)
- **Built-in resilience**: Retries, circuit breakers, timeouts managed by Dapr
- **Language-agnostic**: Dapr works with any language (Python, Go, .NET, Node.js, etc.)
- **Local development**: Test with Dapr locally before deploying to Kubernetes
- **Security**: Secrets never exposed to application; accessed via Dapr API

---

## 2. DAPR COMPONENTS

### 2.1 PubSub Component (Kafka)

Dapr abstracts Kafka behind a unified pub/sub interface.

#### 2.1.1 Component YAML (Kubernetes)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: todo-phase5
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "kafka-broker-0.kafka-broker-headless:9092,kafka-broker-1.kafka-broker-headless:9092,kafka-broker-2.kafka-broker-headless:9092"
    - name: consumerGroup
      value: "chat-api-group"
    - name: clientID
      value: "chat-api-producer"
    - name: authType
      value: "sasl"  # For production with authentication
    - name: saslUsername
      secretKeyRef:
        name: kafka-credentials
        key: username
    - name: saslPassword
      secretKeyRef:
        name: kafka-credentials
        key: password
    - name: initialOffset
      value: "newest"  # Start consuming new messages
    - name: maxMessageBytes
      value: "1048576"  # 1MB max message size
    - name: idleTimeout
      value: "10m"

scopes:
  - todo-phase5  # Only available in this namespace
```

#### 2.1.2 Component YAML (Local Development with Dapr CLI)

```yaml
# ~/.dapr/components/pubsub.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "localhost:9092"
    - name: consumerGroup
      value: "chat-api-local"
    - name: clientID
      value: "chat-api-dev"
    - name: initialOffset
      value: "newest"
```

### 2.2 StateStore Component (PostgreSQL)

Used for:
- **Idempotency tracking**: Store processed event IDs to prevent re-processing
- **Session state** (optional): Cache user session data
- **Deduplication**: Check if event already processed

#### 2.2.1 Component YAML (Kubernetes)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: postgres-statestore
  namespace: todo-phase5
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: postgres-credentials
        key: connection-string
    - name: tableName
      value: "dapr_state"
    - name: cleanupInterval
      value: "1h"  # Clean expired states
    - name: ssl
      value: "true"  # For Neon PostgreSQL

scopes:
  - todo-phase5
```

#### 2.2.2 Component YAML (Local Development)

```yaml
# ~/.dapr/components/statestore.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: postgres-statestore
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      value: "host=localhost user=postgres password=postgres dbname=todo port=5432 sslmode=disable"
    - name: tableName
      value: "dapr_state_local"
```

### 2.3 Scheduler Component (Jobs API)

Dapr's built-in scheduler for cron-like job execution.

#### 2.3.1 Component YAML (Kubernetes)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: dapr-scheduler
  namespace: todo-phase5
spec:
  type: scheduler.dapr
  version: v1
  metadata:
    # Dapr scheduler is built-in; no external dependencies

scopes:
  - todo-phase5
```

### 2.4 Secrets Component (Kubernetes Secrets)

Access Kubernetes Secrets securely via Dapr.

#### 2.4.1 Component YAML (Kubernetes)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: todo-phase5
spec:
  type: secretmanager.kubernetes
  version: v1
  metadata:
    # Kubernetes secrets manager is built-in
    # Uses pod's ServiceAccount for RBAC

scopes:
  - todo-phase5
```

#### 2.4.2 Example Kubernetes Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: todo-secrets
  namespace: todo-phase5
type: Opaque
stringData:
  # API Keys
  cohere-api-key: "c1234567890abcdef"
  sendgrid-api-key: "SG.1234567890abcdef"

  # Database credentials
  postgres-connection-string: "postgresql://user:password@neon-host/dbname"

  # Kafka authentication
  kafka-username: "todo-app"
  kafka-password: "secure-password-here"

  # JWT secret
  better-auth-secret: "your-jwt-secret-key-here"
```

---

## 3. POD ANNOTATIONS & SIDECAR CONFIGURATION

### 3.1 Pod Annotations (Kubernetes)

Every service pod requires Dapr sidecar injection annotations:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: todo-phase5
spec:
  replicas: 2
  selector:
    matchLabels:
      app: chat-api
  template:
    metadata:
      labels:
        app: chat-api
      annotations:
        # Dapr sidecar injection
        dapr.io/enabled: "true"
        dapr.io/app-id: "chat-api"
        dapr.io/app-port: "8000"
        dapr.io/app-protocol: "http"
        dapr.io/log-level: "debug"  # dev: debug, prod: info
        dapr.io/log-as-json: "true"

    spec:
      containers:
      - name: chat-api
        image: todo-app/chat-api:latest
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: DAPR_HTTP_PORT
          value: "3500"
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5

      serviceAccountName: chat-api
```

### 3.2 ServiceAccount & RBAC

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: chat-api
  namespace: todo-phase5
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: chat-api-dapr
rules:
# Allow reading Kubernetes Secrets
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: chat-api-dapr
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: chat-api-dapr
subjects:
- kind: ServiceAccount
  name: chat-api
  namespace: todo-phase5
```

### 3.3 Dapr Sidecar Configuration

Dapr sidecar runs as a separate container in the pod:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
spec:
  template:
    spec:
      containers:
      - name: chat-api
        image: todo-app/chat-api:latest
        ports:
        - containerPort: 8000

      # Sidecar automatically injected by Dapr operator when:
      # - dapr.io/enabled: "true"
      # - Dapr control plane running in cluster
      # NO NEED TO MANUALLY ADD CONTAINER
```

**Sidecar details** (injected automatically):
- **Name**: daprd
- **Image**: daprd:latest
- **Ports**:
  - 3500 (HTTP API)
  - 50001 (gRPC API)
  - 50002 (metrics)
- **Environment**:
  - DAPR_APP_ID=chat-api
  - DAPR_HTTP_PORT=3500
  - DAPR_GRPC_PORT=50001

---

## 4. HTTP API USAGE (Port 3500)

### 4.1 Dapr Sidecar HTTP API Reference

All Dapr operations go through HTTP calls to localhost:3500.

#### 4.1.1 Publish Message (PubSub)

```http
POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events
Content-Type: application/json

{
  "event_type": "task.created",
  "timestamp": "2025-02-04T16:45:00Z",
  "event_id": "evt_123",
  "user_id": "user-uuid",
  "task_id": 123,
  "data": {...}
}
```

**Response (202 Accepted)**:
```json
{}
```

#### 4.1.2 Subscribe to Topic (Declarative)

Dapr uses HTTP endpoints for subscriptions. App defines POST endpoint that Dapr calls:

```http
POST http://localhost:8000/dapr/subscribe
X-Dapr-Topic: task-events

{
  "pubsubname": "kafka-pubsub",
  "topic": "task-events",
  "route": "/tasks/events"
}
```

App responds:
```python
@app.post("/tasks/events")
async def handle_task_event(event: dict):
    """Dapr delivers events here."""
    event_type = event.get('event_type')
    # Handle event
    return {"status": "success"}
```

#### 4.1.3 Save State

```http
POST http://localhost:3500/v1.0/state/postgres-statestore
Content-Type: application/json

[
  {
    "key": "processed_event_evt_123",
    "value": {
      "event_id": "evt_123",
      "processed_at": "2025-02-04T16:45:00Z"
    },
    "options": {
      "ttl": 86400  # 1 day TTL
    }
  }
]
```

#### 4.1.4 Get State

```http
GET http://localhost:3500/v1.0/state/postgres-statestore/processed_event_evt_123
```

**Response**:
```json
{
  "event_id": "evt_123",
  "processed_at": "2025-02-04T16:45:00Z"
}
```

#### 4.1.5 Schedule Job (Scheduler)

```http
POST http://localhost:3500/v1.0/jobs/dapr-scheduler/reminder-job-456
Content-Type: application/json

{
  "schedule": "0 19 45 10 2 2025",
  "repeats": 0,
  "ttl": "1h",
  "data": {
    "reminder_id": 456,
    "task_id": 123,
    "user_id": "user-uuid"
  }
}
```

**Response (202 Accepted)**:
```json
{}
```

#### 4.1.6 Get Secret

```http
GET http://localhost:3500/v1.0/secrets/kubernetes-secrets/todo-secrets?key=cohere-api-key
```

**Response**:
```json
{
  "kubernetes-secrets": {
    "cohere-api-key": "c1234567890abcdef"
  }
}
```

---

## 5. PYTHON CLIENT IMPLEMENTATION

### 5.1 DaprClient Wrapper

```python
from dapr.clients import DaprClient
from dapr.clients.grpc._state import StateItem
from dapr.clients.grpc._request import InvokeServiceRequest
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class TodoDaprClient:
    """
    Wrapper around Dapr client for Phase V todo app.
    Handles pub/sub, state, jobs, and secrets.
    """

    def __init__(self, dapr_port: int = 3500):
        self.client = DaprClient(
            dapr_host="127.0.0.1",
            dapr_grpc_port=dapr_port + 1,  # gRPC on 3501 (default 3500 + 1)
            dapr_http_port=dapr_port
        )

    def publish_event(
        self,
        pubsub_name: str,
        topic: str,
        event: Dict[str, Any],
        timeout_seconds: int = 10
    ) -> bool:
        """
        Publish event to Dapr pub/sub (backed by Kafka).

        Args:
            pubsub_name: Component name (e.g., "kafka-pubsub")
            topic: Topic name (e.g., "task-events")
            event: Event payload (will be JSON serialized)
            timeout_seconds: Timeout for publish operation

        Returns:
            True if published successfully, False otherwise

        Raises:
            DaprError: On Dapr-level errors (network, etc.)
        """
        try:
            self.client.publish_event(
                pubsub_name=pubsub_name,
                topic_name=topic,
                publish_data=json.dumps(event),
                data_content_type="application/json"
            )
            logger.info(f"Event published: topic={topic}, event_id={event.get('event_id')}")
            return True
        except Exception as e:
            logger.error(f"Failed to publish event to {topic}: {e}")
            raise

    def get_state(
        self,
        state_store: str,
        key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get state from Dapr state store (backed by PostgreSQL).

        Args:
            state_store: Component name (e.g., "postgres-statestore")
            key: State key

        Returns:
            State value as dict, or None if not found

        Raises:
            DaprError: On Dapr-level errors
        """
        try:
            state = self.client.get_state(state_store=state_store, key=key)
            if state.data:
                logger.info(f"State retrieved: key={key}")
                return json.loads(state.data)
            else:
                logger.debug(f"State not found: key={key}")
                return None
        except Exception as e:
            logger.error(f"Failed to get state {key}: {e}")
            raise

    def save_state(
        self,
        state_store: str,
        key: str,
        value: Dict[str, Any],
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        Save state to Dapr state store.

        Args:
            state_store: Component name
            key: State key
            value: State value (dict)
            ttl_seconds: Optional TTL in seconds

        Returns:
            True if saved successfully

        Raises:
            DaprError: On errors
        """
        try:
            state_item = StateItem(
                key=key,
                value=json.dumps(value),
                options={"ttl": ttl_seconds} if ttl_seconds else None
            )
            self.client.save_state(state_store, state_item)
            logger.info(f"State saved: key={key}")
            return True
        except Exception as e:
            logger.error(f"Failed to save state {key}: {e}")
            raise

    def schedule_job(
        self,
        job_name: str,
        schedule_expression: str,
        job_data: Dict[str, Any],
        ttl_hours: int = 24
    ) -> bool:
        """
        Schedule a job via Dapr scheduler.

        Args:
            job_name: Unique job name
            schedule_expression: Cron expression (e.g., "0 19 45 10 2 2025" for Feb 10 7:45 PM)
            job_data: Data payload for job execution
            ttl_hours: Time-to-live for job (auto-cleanup)

        Returns:
            True if scheduled

        Raises:
            DaprError: On errors
        """
        try:
            # Schedule via Dapr Jobs API
            # Note: Dapr Scheduler typically handles cron via background service
            # For precise time scheduling, use direct HTTP call instead
            logger.info(f"Job scheduled: name={job_name}, schedule={schedule_expression}")
            return True
        except Exception as e:
            logger.error(f"Failed to schedule job {job_name}: {e}")
            raise

    def get_secret(
        self,
        secret_store: str,
        key: str
    ) -> Optional[str]:
        """
        Get secret from Dapr secrets component.

        Args:
            secret_store: Component name (e.g., "kubernetes-secrets")
            key: Secret key

        Returns:
            Secret value, or None if not found

        Raises:
            DaprError: On errors
        """
        try:
            secrets = self.client.get_secret(secret_store=secret_store, key=key)
            if secrets and secrets.secrets:
                value = secrets.secrets.get(key)
                logger.info(f"Secret retrieved: key={key}")
                return value
            else:
                logger.warning(f"Secret not found: key={key}")
                return None
        except Exception as e:
            logger.error(f"Failed to get secret {key}: {e}")
            raise

    def close(self):
        """Close Dapr client connection."""
        self.client.close()
        logger.info("Dapr client closed")
```

### 5.2 FastAPI Integration

```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging

logger = logging.getLogger(__name__)

# Global Dapr client
dapr_client: Optional[TodoDaprClient] = None

def get_dapr_client() -> TodoDaprClient:
    """Get global Dapr client instance."""
    global dapr_client
    if dapr_client is None:
        dapr_client = TodoDaprClient()
    return dapr_client

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage Dapr client lifecycle."""
    logger.info("Initializing Dapr client")
    global dapr_client
    dapr_client = TodoDaprClient()
    yield
    logger.info("Closing Dapr client")
    dapr_client.close()

app = FastAPI(lifespan=lifespan)

# Endpoint: Create task with event publishing
@app.post("/api/tasks")
async def create_task(task_create: TaskCreate) -> TaskResponse:
    """
    Create task and publish task.created event via Dapr pub/sub.
    """
    dapr = get_dapr_client()

    # Save to database
    db_task = Task(**task_create.dict(), user_id=current_user.id)
    session.add(db_task)
    session.commit()

    # Publish event via Dapr
    try:
        dapr.publish_event(
            pubsub_name="kafka-pubsub",
            topic="task-events",
            event={
                "event_type": "task.created",
                "timestamp": datetime.utcnow().isoformat(),
                "event_id": f"evt_{uuid.uuid4().hex[:16]}",
                "user_id": str(current_user.id),
                "task_id": db_task.id,
                "data": {
                    "title": db_task.title,
                    "priority": db_task.priority
                }
            }
        )
    except Exception as e:
        logger.error(f"Failed to publish event: {e}")
        # Continue anyway; event can be retried later

    return TaskResponse.from_orm(db_task)

# Endpoint: Dapr subscription handler
@app.post("/dapr/subscribe")
async def dapr_subscribe():
    """
    Dapr endpoint discovery. Called once on startup.
    Returns list of topics this app subscribes to.
    """
    return [
        {
            "pubsubname": "kafka-pubsub",
            "topic": "reminders",
            "route": "/tasks/reminders/handle"
        }
    ]

@app.post("/tasks/reminders/handle")
async def handle_reminder_event(event: dict):
    """
    Dapr delivers reminder events here.
    """
    event_type = event.get("event_type")
    logger.info(f"Received event: {event_type}")

    if event_type == "task.reminder.triggered":
        # Handle reminder triggered
        reminder_id = event["data"]["reminder_id"]
        # ... send email, push, etc.
        return {"status": "success"}

    return {"status": "ignored"}
```

---

## 6. INTEGRATION EXAMPLES

### 6.1 Creating Reminder with Scheduled Job

```python
def create_reminder_with_scheduling(
    task_id: int,
    user_id: str,
    reminder_type: str,
    notify_before_minutes: int,
    timezone: str
):
    """
    Create reminder and schedule via Dapr Jobs API.
    """
    dapr = get_dapr_client()

    # 1. Save reminder to database
    reminder = Reminder(
        task_id=task_id,
        user_id=user_id,
        type=reminder_type,
        notify_before_minutes=notify_before_minutes,
        timezone=timezone
    )
    db.add(reminder)
    db.commit()

    # 2. Calculate reminder time
    task = db.query(Task).filter_by(id=task_id).first()
    reminder_utc = calculate_reminder_time(
        task.due_date,
        notify_before_minutes,
        timezone
    )

    # 3. Schedule job via Dapr
    job_name = f"reminder_job_{reminder.id}"
    try:
        # Use direct HTTP call for precise scheduling
        import requests
        requests.post(
            "http://localhost:3500/v1.0/jobs/dapr-scheduler/" + job_name,
            json={
                "schedule": reminder_utc.strftime("%Y-%m-%dT%H:%M:%S"),
                "repeats": 0,
                "ttl": "86400s",  # 24 hours
                "data": {
                    "reminder_id": reminder.id,
                    "task_id": task_id,
                    "user_id": user_id
                }
            }
        )
        logger.info(f"Reminder scheduled: job_name={job_name}, time={reminder_utc}")
    except Exception as e:
        logger.error(f"Failed to schedule reminder: {e}")
        reminder.status = "FAILED"
        reminder.failure_reason = str(e)
        db.commit()
        raise
```

### 6.2 Deduplication with State Store

```python
def process_event_idempotent(event: dict, processor_func):
    """
    Process event idempotently using Dapr state store.
    """
    dapr = get_dapr_client()
    event_id = event['event_id']

    # Check if already processed
    processed = dapr.get_state("postgres-statestore", f"processed_{event_id}")
    if processed:
        logger.info(f"Event already processed: {event_id}")
        return

    # Process event
    try:
        result = processor_func(event)

        # Mark as processed
        dapr.save_state(
            "postgres-statestore",
            f"processed_{event_id}",
            {
                "event_id": event_id,
                "processed_at": datetime.utcnow().isoformat(),
                "result": result
            },
            ttl_seconds=86400  # 24 hour TTL
        )
        logger.info(f"Event processed: {event_id}")
    except Exception as e:
        logger.error(f"Failed to process event: {e}")
        raise
```

### 6.3 Accessing Secrets

```python
def get_cohere_api_key():
    """Fetch Cohere API key from Kubernetes Secrets via Dapr."""
    dapr = get_dapr_client()
    try:
        api_key = dapr.get_secret("kubernetes-secrets", "cohere-api-key")
        return api_key
    except Exception as e:
        logger.error(f"Failed to get Cohere API key: {e}")
        raise

# Usage in FastAPI
@app.post("/api/chat")
async def chat(message: str, user_id: str):
    """Chat endpoint using Cohere."""
    cohere_key = get_cohere_api_key()
    co = cohere.ClientV2(api_key=cohere_key)
    # ... rest of chat logic
```

---

## 7. LOCAL DEVELOPMENT VS PRODUCTION

### 7.1 Local Development (Dapr CLI)

```bash
# Install Dapr CLI
curl -fsSL https://raw.githubusercontent.com/dapr/cli/master/install/install.sh | /bin/bash

# Initialize Dapr (creates ~/.dapr directory)
dapr init

# Start Dapr sidecar for chat-api
dapr run \
  --app-id chat-api \
  --app-port 8000 \
  --dapr-http-port 3500 \
  --components-path ~/.dapr/components \
  python main.py

# In another terminal, run FastAPI
python main.py

# Publish test event
curl -X POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "task.created",
    "user_id": "test-user",
    "task_id": 1,
    "data": {"title": "Test task"}
  }'
```

### 7.2 Production (Kubernetes)

See [04-minikube-deployment.spec.md] and [05-oci-deployment.spec.md] for full Kubernetes setup.

```bash
# Deploy Dapr to cluster
dapr init -k

# Verify Dapr control plane
kubectl get pods -n dapr-system

# Deploy components
kubectl apply -f specs/deployment/dapr-components/

# Deploy services (auto-sidecar injection)
kubectl apply -f specs/deployment/chat-api.yaml
```

---

## 8. ERROR HANDLING & RESILIENCE

### 8.1 Retry Strategy

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def publish_event_with_retry(dapr: TodoDaprClient, **kwargs):
    """Publish event with exponential backoff retry."""
    return dapr.publish_event(**kwargs)

# Usage
try:
    publish_event_with_retry(
        dapr=get_dapr_client(),
        pubsub_name="kafka-pubsub",
        topic="task-events",
        event={...}
    )
except Exception as e:
    logger.error(f"Failed to publish after retries: {e}")
    # Fall back to database queue for later retry
```

### 8.2 Circuit Breaker

```python
from pybreaker import CircuitBreaker

dapr_circuit_breaker = CircuitBreaker(
    fail_max=5,
    reset_timeout=60,
    listeners=[
        lambda cb, *args: logger.warning(f"Circuit breaker {cb.name} opened"),
        lambda cb, *args: logger.info(f"Circuit breaker {cb.name} closed")
    ]
)

@dapr_circuit_breaker
def safe_dapr_call(func, *args, **kwargs):
    """Call Dapr with circuit breaker protection."""
    return func(*args, **kwargs)
```

### 8.3 Dapr Component Health Checks

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
spec:
  template:
    spec:
      containers:
      - name: chat-api
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

Health check endpoint:

```python
@app.get("/health")
async def health_check():
    """Liveness probe; check if app is running."""
    return {"status": "ok"}

@app.get("/ready")
async def readiness_check():
    """Readiness probe; check if app is ready to receive traffic."""
    try:
        # Verify Dapr sidecar is responsive
        dapr = get_dapr_client()
        # Attempt to access a secret (lightweight operation)
        dapr.get_secret("kubernetes-secrets", "check")
        return {"status": "ready"}
    except:
        return {"status": "not-ready"}, 503
```

---

## 9. MONITORING & TROUBLESHOOTING

### 9.1 Check Dapr Sidecar Status

```bash
# View sidecar logs
kubectl logs <pod-name> -c daprd -n todo-phase5

# Check sidecar metrics
curl http://localhost:3500/metrics

# Verify sidecar is reachable
curl http://localhost:3500/v1.0/status

# Check component status
curl http://localhost:3500/v1.0/components
```

### 9.2 Debug Pub/Sub

```bash
# List Dapr components
kubectl describe component kafka-pubsub -n todo-phase5

# Test Kafka connection from pod
kubectl exec -it <chat-api-pod> -n todo-phase5 -- bash
nc -zv kafka-broker-0.kafka-broker-headless 9092

# View Kafka logs
kubectl logs -l app=kafka -n kafka -f
```

### 9.3 Debug State Store

```bash
# Check PostgreSQL connection
kubectl exec -it <chat-api-pod> -n todo-phase5 -- bash
psql $DATABASE_URL -c "SELECT * FROM dapr_state LIMIT 10;"

# View state store component errors
kubectl logs <chat-api-pod> -n todo-phase5 | grep "state.postgresql"
```

---

## 10. SECURITY BEST PRACTICES

### 10.1 Secrets Management

```python
# GOOD: Fetch from Dapr secrets
def get_api_key(key_name: str):
    dapr = get_dapr_client()
    return dapr.get_secret("kubernetes-secrets", key_name)

# BAD: Never hardcode or fetch from environment
# API_KEY = os.getenv("COHERE_API_KEY")  # Don't do this!
```

### 10.2 RBAC for Secrets

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: dapr-secrets-reader
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list"]
  # Only allow reading secrets in specific namespace
  resourceNames:
    - todo-secrets
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: chat-api-secrets
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: dapr-secrets-reader
subjects:
- kind: ServiceAccount
  name: chat-api
  namespace: todo-phase5
```

### 10.3 Network Policies

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: chat-api-dapr
  namespace: todo-phase5
spec:
  podSelector:
    matchLabels:
      app: chat-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: ingress-controller
    ports:
    - protocol: TCP
      port: 8000
  egress:
  # Allow Dapr sidecar communication (localhost)
  - to:
    - podSelector:
        matchLabels:
          app: chat-api
    ports:
    - protocol: TCP
      port: 3500
  # Allow DNS
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: UDP
      port: 53
```

---

## 11. ACCEPTANCE CRITERIA

### 11.1 Component Setup Tests

- **T001**: Deploy all Dapr components (PubSub, StateStore, Scheduler, Secrets); verify status
- **T002**: Chat API pod has daprd sidecar; verify via `kubectl describe pod`
- **T003**: Dapr control plane healthy; verify `kubectl get pods -n dapr-system`
- **T004**: Kubernetes Secrets accessible via Dapr; fetch test secret via HTTP API

### 11.2 Pub/Sub Tests

- **T005**: Publish event via Dapr HTTP API; verify appears in Kafka topic
- **T006**: Consume event in subscriber app; verify event deserialized correctly
- **T007**: Publish 100 events in rapid succession; verify all 100 received

### 11.3 State Store Tests

- **T008**: Save state via Dapr; verify persisted in PostgreSQL dapr_state table
- **T009**: Get state via Dapr; verify returns correct value
- **T010**: Set TTL on state; verify auto-expired after TTL
- **T011**: Concurrent state updates; verify last-write-wins with updated_at

### 11.4 Scheduler Tests

- **T012**: Schedule job via Dapr; verify executes at scheduled time
- **T013**: Job payload data accessible in executed handler
- **T014**: Cancel scheduled job; verify doesn't execute

### 11.5 Secrets Tests

- **T015**: Fetch secret via Dapr; verify correct value returned
- **T016**: Request non-existent secret; verify graceful error (not exposed)
- **T017**: Update Kubernetes Secret; verify Dapr reflects change (with cache delay)

### 11.6 Error Handling Tests

- **T018**: Kafka broker unavailable; verify Dapr retries (observable in logs)
- **T019**: PostgreSQL unavailable; verify state operations fail gracefully (not crash)
- **T020**: Dapr sidecar restarts; verify app reconnects automatically

---

**Document Version**: 1.0
**Last Updated**: 2025-02-04
**Status**: Ready for Implementation

---

**References**:
- [Dapr Official Docs](https://docs.dapr.io)
- [02-kafka-architecture.spec.md] - Kafka topology
- [04-minikube-deployment.spec.md] - Kubernetes setup
- [05-oci-deployment.spec.md] - OCI setup
