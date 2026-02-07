# Phase V: Advanced Cloud Deployment - Complete Implementation Guide

## 📊 Phase V Overview

**Duration:** 4-6 weeks (depending on setup complexity)  
**Complexity:** Advanced  
**Key Deliverable:** Production-ready event-driven Todo Chatbot on Kubernetes

---

## 🎯 Part A: Advanced Features Implementation

### Features to Implement

#### 1. **Recurring Tasks**
```
Requirement:
- User can create task with recurrence pattern (daily, weekly, monthly)
- Auto-create next occurrence when task completed
- Configurable end date
- Manage/modify/delete future occurrences

Implementation Flow:
User creates recurring task → Event published to Kafka "task-events" 
→ Recurring Task Service consumes → Creates next occurrence on completion
```

**Database Schema Changes:**
```sql
-- Add to tasks table
ALTER TABLE tasks ADD COLUMN (
  recurrence_pattern VARCHAR(50),  -- 'daily', 'weekly', 'monthly', 'custom'
  recurrence_config JSONB,         -- {days: [1,3,5], end_date: null}
  parent_task_id INTEGER,          -- link to original recurring task
  is_recurring BOOLEAN
);

-- New table for recurrence history
CREATE TABLE recurrence_instances (
  id SERIAL PRIMARY KEY,
  parent_task_id INTEGER REFERENCES tasks(id),
  instance_task_id INTEGER REFERENCES tasks(id),
  created_at TIMESTAMP,
  completed_at TIMESTAMP
);
```

#### 2. **Due Dates & Reminders**
```
Requirement:
- Set due date/time for tasks
- Multiple reminder options: at due time, 1 day before, 1 hour before
- Notification delivery: Email, Push, In-app
- Timezone support

Implementation Flow:
User creates task with due date → Event published to "reminders" topic
→ Notification Service schedules via Dapr Jobs API
→ At scheduled time, Dapr triggers callback → sends notification
```

**Database Schema Changes:**
```sql
ALTER TABLE tasks ADD COLUMN (
  due_at TIMESTAMP WITH TIME ZONE,
  timezone VARCHAR(50),
  is_overdue BOOLEAN
);

CREATE TABLE reminders (
  id SERIAL PRIMARY KEY,
  task_id INTEGER REFERENCES tasks(id),
  remind_at TIMESTAMP WITH TIME ZONE,
  reminder_type VARCHAR(50),  -- 'at_due', '1_day_before', etc
  status VARCHAR(20),         -- 'scheduled', 'sent', 'failed'
  created_at TIMESTAMP
);

CREATE TABLE notifications (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255),
  task_id INTEGER,
  type VARCHAR(50),           -- 'email', 'push', 'in_app'
  message TEXT,
  sent_at TIMESTAMP,
  read_at TIMESTAMP
);
```

#### 3. **Priorities & Tags**
```sql
ALTER TABLE tasks ADD COLUMN (
  priority VARCHAR(20),       -- 'low', 'medium', 'high', 'urgent'
  priority_color VARCHAR(10)  -- UI color hint
);

CREATE TABLE tags (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255),
  name VARCHAR(100),
  color VARCHAR(10),
  created_at TIMESTAMP
);

CREATE TABLE task_tags (
  task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (task_id, tag_id)
);
```

#### 4. **Search, Filter, Sort**
```
Implementation in FastAPI:
- Full-text search on task title/description (using Postgres ILIKE or trigram)
- Filter by: priority, tags, status, due date range, created by
- Sort by: priority, due_date, created_at, updated_at
- Combine filters with AND/OR logic
```

---

## 🔄 Event-Driven Architecture with Kafka

### Kafka Topics & Events

#### Topic 1: `task-events`
**Producer:** Chat API (MCP Tools)  
**Consumers:** Recurring Task Service, Audit Service  
**Purpose:** All task CRUD operations

```json
{
  "event_type": "created|updated|completed|deleted",
  "task_id": 123,
  "task_data": {
    "id": 123,
    "title": "Buy groceries",
    "description": "Milk, bread, eggs",
    "due_at": "2025-02-10T18:00:00Z",
    "priority": "high",
    "recurrence_pattern": "weekly",
    "status": "pending",
    "created_at": "2025-02-03T10:00:00Z"
  },
  "user_id": "user_uuid_here",
  "timestamp": "2025-02-03T10:05:00Z"
}
```

#### Topic 2: `reminders`
**Producer:** Chat API (when due date set)  
**Consumer:** Notification Service  
**Purpose:** Trigger reminder processing

```json
{
  "task_id": 123,
  "title": "Buy groceries",
  "due_at": "2025-02-10T18:00:00Z",
  "remind_at": "2025-02-10T17:00:00Z",
  "reminder_type": "1_hour_before",
  "user_id": "user_uuid_here",
  "notification_channels": ["email", "push"],
  "timestamp": "2025-02-03T10:00:00Z"
}
```

#### Topic 3: `task-updates`
**Producer:** Chat API  
**Consumer:** WebSocket Service  
**Purpose:** Real-time sync across clients

```json
{
  "event_type": "updated",
  "task_id": 123,
  "changes": {
    "status": "completed",
    "updated_at": "2025-02-03T10:30:00Z"
  },
  "user_id": "user_uuid_here",
  "timestamp": "2025-02-03T10:30:00Z"
}
```

#### Topic 4: `audit-log` (Optional)
**Producer:** Audit Service (consumes from task-events)  
**Consumer:** Audit Service  
**Purpose:** Complete activity history

```json
{
  "event_id": "uuid",
  "event_type": "task_created",
  "resource_type": "task",
  "resource_id": 123,
  "user_id": "user_uuid",
  "changes": {},
  "timestamp": "2025-02-03T10:00:00Z",
  "ip_address": "192.168.1.1"
}
```

### Service Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                     KUBERNETES CLUSTER                         │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │                   MICROSERVICES                          │ │
│  │                                                           │ │
│  │  ┌────────────────┐  ┌───────────────┐  ┌────────────┐  │ │
│  │  │  Chat API      │  │ Notification  │  │  Recurring │  │ │
│  │  │  (FastAPI+MCP) │  │  Service      │  │  Task      │  │ │
│  │  │  + Dapr        │  │  + Dapr       │  │  Service   │  │ │
│  │  │  Sidecar       │  │  Sidecar      │  │  + Dapr    │  │ │
│  │  └────────────────┘  └───────────────┘  └────────────┘  │ │
│  │         │                   │                 │           │ │
│  │         └───────────────────┼─────────────────┘           │ │
│  │                             │                             │ │
│  │  ┌─────────────────────────────────────────────────────┐ │ │
│  │  │            DAPR SIDECARS (Mesh)                     │ │ │
│  │  │  - Pub/Sub: Kafka abstraction                       │ │ │
│  │  │  - State: PostgreSQL (conversation state)           │ │ │
│  │  │  - Jobs API: Scheduled reminders                    │ │ │
│  │  │  - Secrets: API keys, DB credentials               │ │ │
│  │  │  - Service Invocation: Service-to-service calls     │ │ │
│  │  └─────────────────────────────────────────────────────┘ │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              INFRASTRUCTURE LAYER                       │ │
│  │                                                          │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │ │
│  │  │ Kafka Cluster│  │  Neon DB     │  │ WebSocket    │  │ │
│  │  │ (Strimzi)    │  │ (External)   │  │ Service      │  │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │ │
│  │                                                          │ │
│  │  ┌──────────────────────────────────────────────────┐  │ │
│  │  │ Prometheus + Loki (Monitoring & Logging)         │  │ │
│  │  └──────────────────────────────────────────────────┘  │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Part B: Local Deployment (Minikube)

### Prerequisites
```bash
# Install tools
- Docker Desktop (includes Kubernetes)
- Minikube (kubectl included)
- Dapr CLI
- Helm (for package management)
- Git

# Verify installations
minikube version
kubectl version --client
dapr --version
helm version
```

### Step 1: Start Minikube
```bash
# Start cluster with sufficient resources
minikube start --cpus=4 --memory=6144 --disk-size=20000mb

# Enable ingress addon (for external access)
minikube addons enable ingress

# Check status
minikube status
kubectl get nodes
```

### Step 2: Install & Configure Dapr
```bash
# Initialize Dapr on Kubernetes
dapr init -k --namespace dapr-system

# Verify Dapr installation
dapr status -k
kubectl get pods -n dapr-system

# Should show:
# dapr-operator
# dapr-sidecar-injector
# dapr-placement
```

### Step 3: Deploy Kafka (Strimzi Operator)
```bash
# Create kafka namespace
kubectl create namespace kafka

# Install Strimzi operator
kubectl apply -f https://github.com/strimzi/strimzi-kafka-operator/releases/download/0.37.0/strimzi-cluster-operator-0.37.0.yaml -n kafka

# Wait for operator ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=strimzi-cluster-operator -n kafka --timeout=300s

# Create Kafka cluster
kubectl apply -f - <<EOF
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
EOF

# Wait for Kafka cluster ready
kubectl wait --for=condition=Ready kafka/taskflow-kafka -n kafka --timeout=600s

# Create Kafka topics
kubectl apply -f - <<EOF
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
EOF

# Verify topics created
kubectl get kafkatopic -n kafka
```

### Step 4: Create Dapr Components
```bash
# Create dapr-components namespace
kubectl create namespace dapr-components

# Deploy Kafka PubSub component
kubectl apply -f - <<EOF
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
---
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
      value: "host=neon.postgres.database.azure.com user=neondb password=YOUR_PASSWORD dbname=todoapp sslmode=require"
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: dapr-components
spec:
  type: secretstores.kubernetes
  version: v1
EOF
```

### Step 5: Deploy Backend Services
```bash
# Create app namespace
kubectl create namespace todo-app

# Deploy Chat API Service
kubectl apply -f - <<EOF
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
        dapr.io/config: "dapr-config"
    spec:
      containers:
      - name: chat-api
        image: your-registry/chat-api:latest  # Your image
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
---
apiVersion: v1
kind: Service
metadata:
  name: chat-api
  namespace: todo-app
spec:
  selector:
    app: chat-api
  ports:
  - port: 8000
    targetPort: 8000
  type: LoadBalancer
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: dapr-config
  namespace: dapr-components
spec:
  type: configuration
  version: v1
  metadata: []
EOF

# Deploy Notification Service
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-service
  namespace: todo-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: notification-service
  template:
    metadata:
      labels:
        app: notification-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "notification-service"
        dapr.io/app-port: "8001"
    spec:
      containers:
      - name: notification-service
        image: your-registry/notification-service:latest
        ports:
        - containerPort: 8001
        env:
        - name: SENDGRID_API_KEY
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: sendgrid-key
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
---
apiVersion: v1
kind: Service
metadata:
  name: notification-service
  namespace: todo-app
spec:
  selector:
    app: notification-service
  ports:
  - port: 8001
    targetPort: 8001
EOF

# Deploy Recurring Task Service
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: recurring-task-service
  namespace: todo-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: recurring-task-service
  template:
    metadata:
      labels:
        app: recurring-task-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "recurring-task-service"
        dapr.io/app-port: "8002"
    spec:
      containers:
      - name: recurring-task-service
        image: your-registry/recurring-task-service:latest
        ports:
        - containerPort: 8002
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
EOF
```

### Step 6: Expose Services Locally
```bash
# Get service endpoints
minikube service -n todo-app chat-api --url
minikube service -n kafka taskflow-kafka-kafka-brokers --url

# For local testing
kubectl port-forward -n todo-app svc/chat-api 8000:8000 &
kubectl port-forward -n kafka svc/taskflow-kafka-kafka-brokers 9092:9092 &
```

### Step 7: Test Locally
```bash
# Test Chat API
curl http://localhost:8000/api/chat \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"message": "Create task: Buy milk", "user_id": "test_user"}'

# Test Kafka event publishing
# (See Python client examples below)
```

---

## ☁️ Part C: Cloud Deployment (Oracle OCI)

### Oracle Cloud Setup

#### Step 1: Create OCI Account
```
1. Go to https://www.oracle.com/cloud/free/
2. Sign up for Always Free account
   - 2 OCPU Ampere A1 Compute instances
   - 1 OCPU Ampere A1 Compute instance (Flexible shape)
   - Up to 4 OCPU and 24 GB RAM for OKE clusters
   - 20 GB Block Storage
3. Verify email & set up payment method (won't be charged)
```

#### Step 2: Create OKE Cluster
```bash
# Using OCI Console:
1. Navigate to Container Engine for Kubernetes (OKE)
2. Create Cluster
   - Name: todo-app-cluster
   - Kubernetes Version: Latest (v1.28+)
   - Virtual Cloud Network: Create new
   - Shape: Ampere A1 Compute
   - Number of nodes: 1
   - Node shape: Ampere A1 Compute (4 OCPU, 24 GB RAM - Always Free)

# Or via CLI:
oci ce cluster create \
  --name todo-app-cluster \
  --kubernetes-version "v1.28.0" \
  --vcn-id <VCN_OCID>

# Save kubeconfig
oci ce cluster create-kubeconfig \
  --cluster-id <CLUSTER_OCID> \
  --file $HOME/.kube/config

# Verify connection
kubectl cluster-info
kubectl get nodes
```

#### Step 3: Install Dapr on OCI
```bash
# Same as Minikube
dapr init -k --namespace dapr-system

# Verify
dapr status -k
```

#### Step 4: Deploy Kafka to OCI
```bash
# Option A: Self-Hosted Kafka (Strimzi on OCI)
# Same deployment as Minikube - just apply manifests to OCI cluster

# Option B: Use Redpanda Cloud (Recommended for managed service)
# Sign up at redpanda.com/cloud
# Create Serverless cluster (free tier)
# Get bootstrap server: xxx.prd.p8s.kafka.confluent.cloud:9092

# Update Dapr Kafka component for Redpanda
kubectl apply -f - <<EOF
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
      value: "your-cluster.prd.p8s.kafka.confluent.cloud:9092"
    - name: consumerGroup
      value: "todo-service"
    - name: clientID
      value: "todo-service-client"
    - name: authType
      value: "sasl"
    - name: saslUsername
      value: "YOUR_REDPANDA_USERNAME"
    - name: saslPassword
      valueFrom:
        secretKeyRef:
          name: redpanda-secrets
          key: password
EOF
```

#### Step 5: Configure External Services
```bash
# Create secrets for external services
kubectl create secret generic todo-secrets \
  --from-literal=neon-url="postgresql://..." \
  --from-literal=openai-key="sk-..." \
  --from-literal=sendgrid-key="SG..." \
  --from-literal=redpanda-password="..." \
  -n todo-app

# Verify
kubectl get secrets -n todo-app
```

#### Step 6: Deploy Applications to OCI
```bash
# Build and push images to OCI Registry
# First, authenticate to OCI Registry

# Build images
docker build -t chat-api:latest ./chat-api/
docker build -t notification-service:latest ./notification-service/
docker build -t recurring-task-service:latest ./recurring-task-service/

# Tag for OCI Registry
docker tag chat-api:latest <oci-registry>/todo-app/chat-api:latest
docker tag notification-service:latest <oci-registry>/todo-app/notification-service:latest
docker tag recurring-task-service:latest <oci-registry>/todo-app/recurring-task-service:latest

# Push to registry
docker push <oci-registry>/todo-app/chat-api:latest
docker push <oci-registry>/todo-app/notification-service:latest
docker push <oci-registry>/todo-app/recurring-task-service:latest

# Deploy applications (same manifests as local, just update image URLs)
kubectl apply -f deployments/chat-api.yaml
kubectl apply -f deployments/notification-service.yaml
kubectl apply -f deployments/recurring-task-service.yaml
```

#### Step 7: Setup Load Balancer & Ingress
```bash
# Create Ingress for external access
kubectl apply -f - <<EOF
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
    - todoapi.yourdomain.com
    secretName: todo-tls
  rules:
  - host: todoapi.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: chat-api
            port:
              number: 8000
EOF

# Get Load Balancer IP
kubectl get svc -n todo-app
```

#### Step 8: Setup CI/CD with GitHub Actions
```yaml
# .github/workflows/deploy-oci.yaml
name: Deploy to OCI

on:
  push:
    branches: [main]

env:
  OCI_REGISTRY: ${{ secrets.OCI_REGISTRY }}
  OKE_CLUSTER: todo-app-cluster
  OKE_REGION: us-phoenix-1

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    # Build images
    - name: Build Docker images
      run: |
        docker build -t chat-api:${{ github.sha }} ./chat-api/
        docker build -t notification-service:${{ github.sha }} ./notification-service/
        docker build -t recurring-task-service:${{ github.sha }} ./recurring-task-service/
    
    # Push to OCI Registry
    - name: Push images to OCI Registry
      run: |
        echo "${{ secrets.OCI_AUTH_TOKEN }}" | docker login -u ${{ secrets.OCI_USERNAME }} --password-stdin ${{ env.OCI_REGISTRY }}
        docker tag chat-api:${{ github.sha }} ${{ env.OCI_REGISTRY }}/todo-app/chat-api:latest
        docker tag chat-api:${{ github.sha }} ${{ env.OCI_REGISTRY }}/todo-app/chat-api:${{ github.sha }}
        docker push ${{ env.OCI_REGISTRY }}/todo-app/chat-api:latest
        docker push ${{ env.OCI_REGISTRY }}/todo-app/chat-api:${{ github.sha }}
        # ... repeat for other services
    
    # Deploy to OKE
    - name: Deploy to OKE
      run: |
        mkdir -p $HOME/.kube
        echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > $HOME/.kube/config
        
        # Update image references in manifests
        sed -i 's|IMAGE_TAG|${{ github.sha }}|g' k8s/deployments/*.yaml
        
        # Apply manifests
        kubectl apply -f k8s/deployments/
        kubectl rollout status deployment/chat-api -n todo-app
```

#### Step 9: Configure Monitoring & Logging
```bash
# Install Prometheus & Loki (optional but recommended)
kubectl apply -f - <<EOF
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
---
# Prometheus deployment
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
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
      volumes:
      - name: config
        configMap:
          name: prometheus-config
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
    scrape_configs:
    - job_name: 'dapr'
      static_configs:
      - targets: ['localhost:8888']
EOF
```

---

## 💻 Implementation Tasks (Agentic Dev Stack)

### Phase V Task Breakdown

**Total Tasks: 45**

#### Part A: Advanced Features (12 tasks)

| # | Task | Complexity | Est. Hours | Status |
|---|------|-----------|-----------|--------|
| 1 | Create recurring task database schema | Medium | 2 | ⬜ |
| 2 | Implement recurring task creation logic | High | 4 | ⬜ |
| 3 | Implement recurring task completion handler | High | 3 | ⬜ |
| 4 | Add due date & timezone support | Medium | 2 | ⬜ |
| 5 | Implement reminder scheduling (Dapr Jobs API) | High | 4 | ⬜ |
| 6 | Add priority & tagging system | Medium | 3 | ⬜ |
| 7 | Implement full-text search | Medium | 3 | ⬜ |
| 8 | Implement advanced filtering | Medium | 3 | ⬜ |
| 9 | Implement sorting logic | Low | 2 | ⬜ |
| 10 | Create Kafka event schemas | Low | 1 | ⬜ |
| 11 | Implement event publishing in Chat API | Medium | 3 | ⬜ |
| 12 | Update ChatKit UI for new features | High | 5 | ⬜ |

#### Part B: Local Deployment (8 tasks)

| # | Task | Complexity | Est. Hours | Status |
|---|------|-----------|-----------|--------|
| 13 | Setup Minikube cluster | Low | 1 | ⬜ |
| 14 | Install & configure Dapr | Medium | 2 | ⬜ |
| 15 | Deploy Kafka with Strimzi | Medium | 3 | ⬜ |
| 16 | Create Dapr components | Medium | 2 | ⬜ |
| 17 | Deploy Chat API to Minikube | Medium | 2 | ⬜ |
| 18 | Deploy Notification Service | Medium | 2 | ⬜ |
| 19 | Deploy Recurring Task Service | Medium | 2 | ⬜ |
| 20 | Local testing & debugging | Medium | 3 | ⬜ |

#### Part C: Cloud Deployment (15 tasks)

| # | Task | Complexity | Est. Hours | Status |
|---|------|-----------|-----------|--------|
| 21 | Create OCI Always Free account | Low | 0.5 | ⬜ |
| 22 | Create OKE cluster on OCI | Medium | 2 | ⬜ |
| 23 | Install Dapr on OCI | Low | 1 | ⬜ |
| 24 | Setup Redpanda Cloud (or Strimzi) | Medium | 2 | ⬜ |
| 25 | Configure external Neon DB access | Medium | 1.5 | ⬜ |
| 26 | Setup OCI Container Registry | Low | 1 | ⬜ |
| 27 | Build & push Docker images | Low | 1 | ⬜ |
| 28 | Deploy Chat API to OCI | Medium | 2 | ⬜ |
| 29 | Deploy Notification Service to OCI | Medium | 2 | ⬜ |
| 30 | Deploy Recurring Task Service to OCI | Medium | 2 | ⬜ |
| 31 | Setup Load Balancer & Ingress | Medium | 2 | ⬜ |
| 32 | Configure TLS/SSL certificates | Low | 1 | ⬜ |
| 33 | Setup GitHub Actions CI/CD | High | 4 | ⬜ |
| 34 | Deploy monitoring (Prometheus) | Medium | 3 | ⬜ |
| 35 | Deploy logging (Loki) | Medium | 3 | ⬜ |

#### Integration & Testing (10 tasks)

| # | Task | Complexity | Est. Hours | Status |
|---|------|-----------|-----------|--------|
| 36 | Test Kafka event flow end-to-end | High | 4 | ⬜ |
| 37 | Test recurring task creation & completion | High | 3 | ⬜ |
| 38 | Test reminder scheduling & notification | High | 3 | ⬜ |
| 39 | Load test Minikube deployment | Medium | 2 | ⬜ |
| 40 | Load test OCI deployment | Medium | 2 | ⬜ |
| 41 | Integration test all services | High | 4 | ⬜ |
| 42 | Test failover & recovery scenarios | Medium | 3 | ⬜ |
| 43 | Security audit (secrets, RBAC, network policies) | High | 4 | ⬜ |
| 44 | Documentation & deployment guides | Medium | 4 | ⬜ |
| 45 | Final production readiness check | Medium | 3 | ⬜ |

---

## 📚 Code Implementation Examples

### Example 1: Chat API with Kafka Publishing

```python
# chat-api/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx
import json
from datetime import datetime
from typing import Optional

app = FastAPI()

# Dapr Pub/Sub endpoint
DAPR_HOST = "http://localhost:3500"
DAPR_PUBSUB = "kafka-pubsub"

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    due_at: Optional[str] = None
    priority: str = "medium"
    recurrence_pattern: Optional[str] = None
    tags: list[str] = []

@app.post("/api/chat")
async def chat(message: str, user_id: str):
    """Handle chat commands and publish events"""
    
    # Parse message and create task
    task = await create_task_from_message(message, user_id)
    
    # Publish task-created event to Kafka
    event = {
        "event_type": "created",
        "task_id": task["id"],
        "task_data": task,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{DAPR_HOST}/v1.0/publish/{DAPR_PUBSUB}/task-events",
            json=event
        )
    
    # If task has due date, publish reminder event
    if task.get("due_at"):
        reminder_event = {
            "task_id": task["id"],
            "title": task["title"],
            "due_at": task["due_at"],
            "remind_at": calculate_remind_time(task["due_at"]),
            "reminder_type": "1_hour_before",
            "user_id": user_id,
            "notification_channels": ["email", "push"],
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{DAPR_HOST}/v1.0/publish/{DAPR_PUBSUB}/reminders",
                json=reminder_event
            )
    
    return {"status": "success", "task": task}

@app.post("/api/tasks/{task_id}/complete")
async def complete_task(task_id: int, user_id: str):
    """Complete task and trigger recurring task creation if applicable"""
    
    # Mark task as completed
    task = await db.tasks.update(task_id, {"status": "completed"})
    
    # Publish task-completed event
    event = {
        "event_type": "completed",
        "task_id": task_id,
        "task_data": task,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{DAPR_HOST}/v1.0/publish/{DAPR_PUBSUB}/task-events",
            json=event
        )
    
    return {"status": "completed"}

async def create_task_from_message(message: str, user_id: str):
    """Parse message and create task (using Claude or regex)"""
    # Implementation: parse message, extract task details
    return {
        "id": 1,
        "title": "Buy milk",
        "description": None,
        "due_at": None,
        "priority": "medium",
        "recurrence_pattern": None,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat()
    }

def calculate_remind_time(due_at: str) -> str:
    """Calculate reminder time (1 hour before due time)"""
    from datetime import timedelta
    due_datetime = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
    remind_datetime = due_datetime - timedelta(hours=1)
    return remind_datetime.isoformat()
```

### Example 2: Notification Service (Consumer)

```python
# notification-service/main.py
from fastapi import FastAPI
import httpx
import json
from datetime import datetime

app = FastAPI()

# Database connection
from sqlalchemy import create_engine

@app.post("/api/jobs/trigger")
async def handle_job_trigger(request):
    """Called by Dapr Jobs API when reminder is due"""
    job_data = await request.json()
    
    task_id = job_data["data"]["task_id"]
    user_id = job_data["data"]["user_id"]
    
    # Get task details
    task = await db.tasks.get(task_id)
    
    # Send notification
    await send_notification(
        user_id=user_id,
        subject=f"Reminder: {task['title']}",
        message=f"Your task '{task['title']}' is due now!",
        channels=["email"]
    )
    
    return {"status": "SUCCESS"}

@app.post("/dapr/subscribe")
async def subscribe():
    """Return subscription metadata"""
    return [{
        "pubsub": "kafka-pubsub",
        "topic": "reminders",
        "route": "/api/reminder"
    }]

@app.post("/api/reminder")
async def handle_reminder_event(request):
    """Consume reminder events from Kafka"""
    event = await request.json()
    
    # Schedule job using Dapr Jobs API
    async with httpx.AsyncClient() as client:
        await client.post(
            f"http://localhost:3500/v1.0-alpha1/jobs/reminder-task-{event['task_id']}",
            json={
                "dueTime": event["remind_at"],
                "data": {
                    "task_id": event["task_id"],
                    "user_id": event["user_id"],
                    "type": "reminder"
                }
            }
        )
    
    return {"status": "scheduled"}

async def send_notification(user_id: str, subject: str, message: str, channels: list):
    """Send notifications via multiple channels"""
    
    # Get user preferences
    user = await db.users.get(user_id)
    
    # Send email
    if "email" in channels:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail
        
        msg = Mail(
            from_email="noreply@todoapp.com",
            to_emails=user["email"],
            subject=subject,
            html_content=message
        )
        
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        await sg.send(msg)
    
    # Send push notification
    if "push" in channels:
        # Implementation: send via Firebase Cloud Messaging
        pass
    
    # Save in-app notification
    await db.notifications.create({
        "user_id": user_id,
        "type": "in_app",
        "subject": subject,
        "message": message,
        "created_at": datetime.utcnow()
    })
```

### Example 3: Recurring Task Service (Consumer)

```python
# recurring-task-service/main.py
from fastapi import FastAPI
import httpx
from datetime import datetime, timedelta
from dateutil.rrule import rrulestr

app = FastAPI()

@app.post("/dapr/subscribe")
async def subscribe():
    """Return subscription metadata"""
    return [{
        "pubsub": "kafka-pubsub",
        "topic": "task-events",
        "route": "/api/task-event"
    }]

@app.post("/api/task-event")
async def handle_task_event(request):
    """Consume task events and create recurring occurrences"""
    event = await request.json()
    
    event_type = event["event_type"]
    task_id = event["task_id"]
    task_data = event["task_data"]
    user_id = event["user_id"]
    
    # Only process completed events for recurring tasks
    if event_type != "completed" or not task_data.get("recurrence_pattern"):
        return {"status": "ignored"}
    
    # Get parent recurring task
    parent_task = await db.tasks.get(task_id)
    if not parent_task.get("is_recurring"):
        return {"status": "ignored"}
    
    # Calculate next occurrence
    recurrence_config = parent_task.get("recurrence_config", {})
    rrule = build_rrule(
        parent_task["recurrence_pattern"],
        recurrence_config,
        parent_task["created_at"]
    )
    
    # Get next occurrence date
    completed_at = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
    next_occurrence = rrule.after(completed_at)
    
    if not next_occurrence or (
        recurrence_config.get("end_date") and 
        next_occurrence > datetime.fromisoformat(recurrence_config["end_date"])
    ):
        return {"status": "no_more_occurrences"}
    
    # Create new task instance
    new_task = {
        "title": parent_task["title"],
        "description": parent_task["description"],
        "priority": parent_task["priority"],
        "due_at": next_occurrence.isoformat(),
        "parent_task_id": task_id,
        "is_recurring": False,  # Individual occurrences are not recurring
        "status": "pending",
        "created_at": datetime.utcnow(),
        "user_id": user_id
    }
    
    created_task = await db.tasks.create(new_task)
    
    # Record in recurrence_instances
    await db.recurrence_instances.create({
        "parent_task_id": task_id,
        "instance_task_id": created_task["id"],
        "created_at": datetime.utcnow()
    })
    
    # Publish new task created event
    async with httpx.AsyncClient() as client:
        await client.post(
            "http://localhost:3500/v1.0/publish/kafka-pubsub/task-events",
            json={
                "event_type": "created",
                "task_id": created_task["id"],
                "task_data": created_task,
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        )
    
    return {"status": "created", "next_task_id": created_task["id"]}

def build_rrule(pattern: str, config: dict, start_date: str):
    """Build rrule from recurrence pattern"""
    from dateutil.rrule import DAILY, WEEKLY, MONTHLY
    
    freq_map = {
        "daily": DAILY,
        "weekly": WEEKLY,
        "monthly": MONTHLY
    }
    
    freq = freq_map.get(pattern, DAILY)
    start = datetime.fromisoformat(start_date)
    
    kwargs = {
        "freq": freq,
        "dtstart": start
    }
    
    if pattern == "weekly" and "days" in config:
        # days: [0=Monday, 1=Tuesday, ...]
        from dateutil.rrule import MO, TU, WE, TH, FR, SA, SU
        weekdays = [MO, TU, WE, TH, FR, SA, SU]
        kwargs["byweekday"] = [weekdays[d] for d in config["days"]]
    
    if "end_date" in config:
        kwargs["until"] = datetime.fromisoformat(config["end_date"])
    
    return rrulestr(f"FREQ={freq};{str(kwargs)}", dtstart=start)
```

---

## 🔐 Security Considerations

### 1. Network Security
```yaml
# Network policies to restrict traffic
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: todo-app-netpol
  namespace: todo-app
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
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: notification-service
  - to:
    - podSelector:
        matchLabels:
          app: recurring-task-service
```

### 2. RBAC (Role-Based Access Control)
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: chat-api-role
  namespace: todo-app
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "watch", "list"]
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: chat-api-rolebinding
  namespace: todo-app
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: chat-api-role
subjects:
- kind: ServiceAccount
  name: chat-api
  namespace: todo-app
```

### 3. Secrets Management
```bash
# Never store secrets in code or config files

# Create secrets
kubectl create secret generic todo-secrets \
  --from-literal=neon-url="postgresql://..." \
  --from-literal=openai-key="sk-..." \
  --from-literal=sendgrid-key="SG..." \
  -n todo-app

# Reference in pod
env:
- name: OPENAI_API_KEY
  valueFrom:
    secretKeyRef:
      name: todo-secrets
      key: openai-key
```

### 4. TLS/SSL
```bash
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Create ClusterIssuer for Let's Encrypt
kubectl apply -f - <<EOF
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
EOF
```

---

## 📊 Monitoring & Observability

### Prometheus Metrics
```python
# Expose Dapr metrics
# Dapr automatically exposes metrics at :8888/metrics

# Custom metrics example
from prometheus_client import Counter, Histogram
import time

task_created = Counter(
    'tasks_created_total',
    'Total tasks created',
    ['user_id']
)

task_processing_time = Histogram(
    'task_processing_seconds',
    'Time spent processing tasks'
)

@app.post("/api/chat")
async def chat(message: str, user_id: str):
    start = time.time()
    # ... process task
    task_created.labels(user_id=user_id).inc()
    task_processing_time.observe(time.time() - start)
```

### Logging with Structured Format
```python
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        return json.dumps(log_obj)

logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)

logger.info("Task created", extra={
    "task_id": 123,
    "user_id": "user_123",
    "event_type": "task_created"
})
```

---

## 📋 Pre-Deployment Checklist

- [ ] All advanced features implemented (recurring tasks, due dates, reminders, priorities, tags, search)
- [ ] Kafka topics created and tested
- [ ] Dapr components configured correctly
- [ ] All services containerized with Dockerfiles
- [ ] Database migrations created and tested
- [ ] Environment variables & secrets configured
- [ ] Network policies configured
- [ ] RBAC roles and bindings created
- [ ] Monitoring (Prometheus) deployed
- [ ] Logging (Loki/ELK) deployed
- [ ] CI/CD pipeline tested
- [ ] Load testing completed (minimum 1000 concurrent users)
- [ ] Security audit completed
- [ ] Documentation complete
- [ ] Deployment guides written
- [ ] Rollback procedures documented

---

## 📚 Resources & Links

**Tools & Services:**
- Minikube: https://minikube.sigs.k8s.io
- Dapr: https://dapr.io
- Strimzi: https://strimzi.io
- Redpanda: https://redpanda.com
- OCI Free Tier: https://www.oracle.com/cloud/free/
- Neon DB: https://neon.tech
- SendGrid: https://sendgrid.com

**Documentation:**
- Kubernetes: https://kubernetes.io/docs
- Dapr Pub/Sub: https://docs.dapr.io/developing-applications/building-blocks/pubsub/pubsub-overview/
- Dapr Jobs API: https://docs.dapr.io/developing-applications/building-blocks/jobs/jobs-overview/
- FastAPI: https://fastapi.tiangolo.com
- Strimzi Kafka on Kubernetes: https://strimzi.io/docs/operators/latest/

---

## ✅ Success Criteria

Phase V is complete when:

1. ✅ All 12 advanced features implemented and tested
2. ✅ Application running on Minikube with all services
3. ✅ Application deployed to OCI OKE cluster
4. ✅ CI/CD pipeline automatically deploys on git push
5. ✅ Kafka event streaming working end-to-end
6. ✅ All services communicating via Dapr
7. ✅ Monitoring & logging operational
8. ✅ No critical security vulnerabilities
9. ✅ Load test passing (1000+ concurrent users)
10. ✅ 99% uptime maintained during 1-week production test

---

**Next Steps:**
1. Start with Part A (Advanced Features) in parallel with setup
2. Use Claude Code for implementation
3. Test locally before cloud deployment
4. Document lessons learned
5. Plan Phase VI if needed (additional features, optimizations)

Good luck! 🚀
