# Phase V: Week-by-Week Implementation Timeline

## 📅 Overview
- **Total Duration:** 5-6 weeks
- **Approach:** Agentic Dev Stack (No manual coding)
- **Tools:** Claude Code + spec-kit

---

## 🎯 Week 1: Foundation & Planning

### Week 1 Goals
- Create comprehensive specifications
- Setup local development environment
- Prepare infrastructure prerequisites

### Day 1: Spec Creation
**Deliverable:** `/specs/phase-v/` folder

```
/specs/phase-v/
├── 01-advanced-features.spec.md
├── 02-kafka-architecture.spec.md
├── 03-dapr-integration.spec.md
├── 04-minikube-deployment.spec.md
└── 05-oci-deployment.spec.md
```

**Tasks:**
- [ ] Write advanced features specification
  - Recurring tasks requirements
  - Due dates & reminders flow
  - Priority & tagging system
  - Search/filter/sort specs
  
**Spec Template for 01-advanced-features.spec.md:**
```markdown
# Advanced Features Specification

## Feature: Recurring Tasks
### Requirements
- User can create task with recurrence pattern
- Patterns: daily, weekly, monthly, custom
- Auto-create next occurrence on completion
- Timezone support
- Cancel individual occurrences

### Database Changes
- tasks table: recurrence_pattern, recurrence_config, is_recurring
- New table: recurrence_instances

### API Endpoints
- POST /api/tasks with recurrence_pattern
- PATCH /api/tasks/{id}/recurrence
- DELETE /api/tasks/{id}/occurrences/{occurrence_id}

### Event Schema
```json
{
  "event_type": "recurring_task_created",
  "task_id": 123,
  "recurrence_pattern": "weekly",
  "recurrence_config": {
    "days": [1, 3, 5],
    "end_date": "2025-12-31"
  }
}
```

### Acceptance Criteria
- [ ] Create weekly recurring task
- [ ] Complete task → auto-create next
- [ ] Modify future occurrences
- [ ] Cancel specific occurrence
- [ ] Verify timezone handling
```

**Day 2-3: Kafka & Event Schema Specifications**
- Kafka topics design
- Event schemas (JSON examples)
- Consumer-producer mapping
- Error handling strategy

**Day 4: Dapr Architecture Specification**
- Component definitions
- Configuration manifests
- Secret management
- Service invocation patterns

**Day 5: Deployment Specifications**
- Minikube setup guide
- OCI provisioning guide
- CI/CD pipeline spec
- Monitoring & logging spec

### Status Check
- [ ] All 5 spec files created
- [ ] Team review & approval
- [ ] Setup local Minikube cluster
- [ ] Test kubectl access

---

## 🏗️ Week 2: Advanced Features Implementation (Part A)

### Week 2 Goals
- Implement all advanced features
- Create database migrations
- Update Chat API with feature support

### Daily Tasks

#### Day 1: Database Schema & Migrations
**Spec:** `01-database-migrations.spec.md`
**Deliverable:** `migrations/` folder with SQL files

```bash
# Using Claude Code
Spec: "Create Neon DB migrations for:
- tasks table: add recurrence_pattern, recurrence_config, parent_task_id, is_recurring
- Add tasks.due_at, timezone
- Add tasks.priority, priority_color  
- Create tags table
- Create task_tags junction table
- Create reminders table
- Create notifications table
- Create recurrence_instances table"

Output: migration_20250203_001_recurring_tasks.sql
```

**Expected Output:**
```sql
-- migrations/20250203_001_recurring_tasks.sql
BEGIN;

-- Modify tasks table
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS (
  recurrence_pattern VARCHAR(50),
  recurrence_config JSONB,
  parent_task_id INTEGER,
  is_recurring BOOLEAN DEFAULT FALSE,
  due_at TIMESTAMP WITH TIME ZONE,
  timezone VARCHAR(50) DEFAULT 'UTC',
  priority VARCHAR(20) DEFAULT 'medium',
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

-- Create task_tags junction
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (task_id, tag_id)
);

-- Create reminders table
CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  remind_at TIMESTAMP WITH TIME ZONE NOT NULL,
  reminder_type VARCHAR(50),
  status VARCHAR(20) DEFAULT 'scheduled',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create notifications table
CREATE TABLE IF NOT EXISTS notifications (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) NOT NULL,
  task_id INTEGER,
  type VARCHAR(50),
  message TEXT,
  sent_at TIMESTAMP,
  read_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create recurrence_instances
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  parent_task_id INTEGER REFERENCES tasks(id),
  instance_task_id INTEGER REFERENCES tasks(id),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP
);

-- Create indices for performance
CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence ON tasks(parent_task_id, is_recurring);
CREATE INDEX IF NOT EXISTS idx_reminders_task ON reminders(task_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id);

COMMIT;
```

**Status Check:**
- [ ] Migrations created
- [ ] Test migrations on local Neon DB
- [ ] Verify schema changes

#### Day 2: Recurring Tasks Logic
**Spec:** `02-recurring-tasks-implementation.spec.md`
**Deliverable:** `chat-api/recurring_tasks.py`

```bash
# Claude Code Prompt
Spec: "Implement recurring task creation and completion handlers:
1. Create task with recurrence_pattern (daily/weekly/monthly)
2. On completion, auto-create next occurrence using dateutil.rrule
3. Handle timezone conversions
4. Implement rrule builder from pattern config
5. Publish task-created event to Kafka"
```

**Expected:** Service functions for recurring task logic

#### Day 3: Due Dates & Reminders
**Spec:** `03-reminders-implementation.spec.md`
**Deliverable:** `chat-api/reminders.py`

```bash
# Claude Code Prompt
Spec: "Implement reminder scheduling:
1. Parse due_at from task creation
2. Calculate reminder times (at due, 1h before, 1d before)
3. Call Dapr Jobs API to schedule callback
4. Publish reminder event to Kafka
5. Handle timezone conversions"
```

#### Day 4: Priority & Tags System
**Spec:** `04-tags-priority.spec.md`
**Deliverable:** `chat-api/tags_service.py`, `chat-api/priority_service.py`

```bash
# Claude Code Prompt
Spec: "Implement tags and priority system:
1. Create tag management (CRUD)
2. Add tags to tasks (many-to-many)
3. Add priority levels with colors
4. Implement priority sort
5. Add tag filtering"
```

#### Day 5: Search, Filter, Sort
**Spec:** `05-search-filter.spec.md`
**Deliverable:** `chat-api/search_service.py`

```bash
# Claude Code Prompt  
Spec: "Implement advanced search capabilities:
1. Full-text search on title/description (PostgreSQL ILIKE or trigram)
2. Filter by status, priority, tags, date range, created_by
3. Sort by priority, due_date, created_at, updated_at
4. Combine filters with AND/OR logic
5. Pagination support"
```

### Week 2 Status Check
- [ ] All database migrations applied
- [ ] Recurring task logic tested locally
- [ ] Reminder scheduling tested
- [ ] Search/filter/sort working
- [ ] All features have test cases

---

## 📨 Week 3: Kafka & Event Architecture (Part B Foundation)

### Week 3 Goals
- Integrate Kafka into Chat API
- Implement event publishing
- Create event schemas

### Daily Tasks

#### Day 1: Kafka Event Schemas & Topics
**Spec:** `06-kafka-schema.spec.md`
**Deliverable:** `kafka/topics.yaml`, `schemas/events/`

```bash
# Claude Code Prompt
Spec: "Define Kafka topics and event schemas:
1. task-events topic (3 partitions, 1 replica)
2. reminders topic (2 partitions)
3. task-updates topic (2 partitions)
4. Create JSON schema files for each event type
5. Document event examples"
```

#### Day 2: Integrate Kafka to Chat API
**Spec:** `07-kafka-integration.spec.md`
**Deliverable:** `chat-api/kafka_producer.py`

```bash
# Claude Code Prompt
Spec: "Integrate Kafka publishing to Chat API:
1. Import httpx for Dapr Pub/Sub API
2. After task creation → publish to task-events
3. After task completion → publish event
4. After due date set → publish to reminders
5. Error handling and retry logic"
```

**Expected Output:**
```python
# chat-api/kafka_producer.py
import httpx
from datetime import datetime

DAPR_HOST = "http://localhost:3500"
DAPR_PUBSUB = "kafka-pubsub"

async def publish_task_event(event_type: str, task_id: int, task_data: dict, user_id: str):
    """Publish task event to Kafka via Dapr"""
    
    event = {
        "event_type": event_type,
        "task_id": task_id,
        "task_data": task_data,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{DAPR_HOST}/v1.0/publish/{DAPR_PUBSUB}/task-events",
            json=event
        )
    
    return response.status_code == 200

async def publish_reminder_event(task_id: int, task_data: dict, remind_at: str, user_id: str):
    """Publish reminder event"""
    
    event = {
        "task_id": task_id,
        "title": task_data["title"],
        "due_at": task_data["due_at"],
        "remind_at": remind_at,
        "user_id": user_id,
        "notification_channels": ["email", "push"],
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{DAPR_HOST}/v1.0/publish/{DAPR_PUBSUB}/reminders",
            json=event
        )
    
    return response.status_code == 200
```

#### Day 3: Update Chat API MCP Tools
**Spec:** `08-chat-api-mcp-updates.spec.md`
**Deliverable:** Chat API with updated MCP tools

```bash
# Claude Code Prompt
Spec: "Update Chat API to support new features:
1. Parse due_at from messages
2. Parse priority from messages
3. Parse tags from messages
4. Parse recurrence_pattern
5. Call Kafka producer after creation
6. Handle all feature combinations"
```

#### Day 4: Create Consumer Templates
**Spec:** `09-kafka-consumers.spec.md`
**Deliverable:** `notification-service/`, `recurring-task-service/` templates

```bash
# Claude Code Prompt
Spec: "Create Kafka consumer base classes:
1. Notification Service: Subscribe to 'reminders'
2. Recurring Task Service: Subscribe to 'task-events'
3. Dapr pub/sub subscription decorators
4. Base consumer class with error handling"
```

#### Day 5: Testing & Integration
**Status Check:**
- [ ] Kafka topics created
- [ ] Chat API publishes events
- [ ] Events appear in Kafka topics
- [ ] Consumers can read events
- [ ] Error handling works

---

## 🐳 Week 4: Local Deployment - Minikube (Part B)

### Week 4 Goals
- Deploy full stack to Minikube
- Verify Dapr integration
- Test event flow end-to-end

### Daily Tasks

#### Day 1: Minikube Setup & Dapr Installation
**Spec:** `10-minikube-setup.spec.md`

```bash
# Claude Code Prompt
Spec: "Create Minikube setup automation:
1. Script to start Minikube cluster (4 CPUs, 6GB RAM)
2. Install Dapr
3. Enable ingress addon
4. Verify all components running
5. Setup kubeconfig"

Deliverable: `scripts/minikube-setup.sh`
```

**Expected Script Output:**
```bash
#!/bin/bash
set -e

echo "Starting Minikube..."
minikube start --cpus=4 --memory=6144 --disk-size=20000mb

echo "Enabling ingress..."
minikube addons enable ingress

echo "Installing Dapr..."
dapr init -k --namespace dapr-system

echo "Waiting for Dapr..."
kubectl wait --for=condition=ready pod -l app.kubernetes.io/part-of=dapr -n dapr-system --timeout=300s

echo "Verifying Dapr status..."
dapr status -k

echo "✅ Minikube setup complete!"
```

#### Day 2: Kafka & Strimzi Deployment
**Spec:** `11-strimzi-kafka.spec.md`

```bash
# Claude Code Prompt
Spec: "Create Kafka deployment manifests for Strimzi:
1. Install Strimzi operator on kafka namespace
2. Create Kafka cluster manifest
3. Create KafkaTopic manifests (task-events, reminders, task-updates)
4. Verify topics created"

Deliverable: `k8s/kafka/` manifests
```

#### Day 3: Dapr Components Configuration
**Spec:** `12-dapr-components.spec.md`

```bash
# Claude Code Prompt
Spec: "Create Dapr component manifests:
1. kafka-pubsub component
2. statestore (PostgreSQL state)
3. kubernetes-secrets component
4. Apply to dapr-components namespace"

Deliverable: `k8s/dapr/` manifests
```

#### Day 4: Deploy Chat API Service
**Spec:** `13-chat-api-deployment.spec.md`

```bash
# Claude Code Prompt
Spec: "Create Chat API Kubernetes deployment:
1. Dockerfile for Chat API
2. Deployment manifest with Dapr annotations
3. Service manifest (LoadBalancer)
4. Environment variables
5. Build and push image"

Deliverable: `k8s/deployments/chat-api.yaml`
```

#### Day 5: Deploy Consumer Services
**Spec:** `14-consumer-services-deployment.spec.md`

```bash
# Claude Code Prompt
Spec: "Deploy notification and recurring task services:
1. Dockerfiles for both services
2. Deployment manifests
3. Service manifests
4. Build and push images
5. Verify all services running"

Deliverable: `k8s/deployments/notification-service.yaml`, `recurring-task-service.yaml`
```

### Week 4 Testing
- [ ] Minikube cluster running
- [ ] All pods healthy
- [ ] Kafka topics accessible
- [ ] Chat API accessible via port-forward
- [ ] Create task via API
- [ ] Verify event in Kafka topics
- [ ] Consumer services processing events

---

## ☁️ Week 5: Cloud Deployment - OCI (Part C)

### Week 5 Goals
- Setup OCI infrastructure
- Deploy to OKE cluster
- Configure CI/CD pipeline

### Daily Tasks

#### Day 1: OCI Account & OKE Cluster
**Spec:** `15-oci-infrastructure.spec.md`

```bash
# Claude Code Prompt
Spec: "Setup OCI infrastructure:
1. Create OCI Always Free account
2. Create OKE cluster (4 OCPU, 24GB RAM)
3. Configure kubeconfig
4. Install Dapr on OCI
5. Verify cluster access"

Deliverable: Kubernetes cluster on OCI ready
```

#### Day 2: Kafka on OCI (Redpanda Cloud)
**Spec:** `16-redpanda-setup.spec.md`

```bash
# Claude Code Prompt
Spec: "Setup Redpanda Cloud:
1. Create Redpanda Cloud account
2. Create Serverless cluster
3. Create topics
4. Get bootstrap server & credentials
5. Update Dapr component for Redpanda"

Deliverable: Redpanda cluster with topics
```

#### Day 3: OCI Container Registry & Image Push
**Spec:** `17-oci-registry.spec.md`

```bash
# Claude Code Prompt
Spec: "Setup OCI Container Registry:
1. Create registry in OCI
2. Authenticate Docker to registry
3. Build all service images
4. Push to OCI registry
5. Verify images accessible"

Deliverable: 3 images in OCI registry
```

#### Day 4: Deploy to OKE
**Spec:** `18-oke-deployment.spec.md`

```bash
# Claude Code Prompt
Spec: "Deploy services to OKE cluster:
1. Create namespaces (todo-app, dapr-system)
2. Deploy Chat API
3. Deploy Notification Service
4. Deploy Recurring Task Service
5. Verify all services running on OCI"

Deliverable: All services running on OKE
```

#### Day 5: Setup Ingress & DNS
**Spec:** `19-ingress-dns.spec.md`

```bash
# Claude Code Prompt
Spec: "Configure external access:
1. Install cert-manager
2. Create ClusterIssuer for Let's Encrypt
3. Create Ingress with TLS
4. Point custom domain (optional)
5. Test HTTPS access"

Deliverable: Application accessible via HTTPS
```

### Week 5 Status Check
- [ ] OCI cluster ready
- [ ] Redpanda cluster ready
- [ ] All images in registry
- [ ] Services deployed to OKE
- [ ] Ingress configured
- [ ] TLS certificates working
- [ ] Application accessible

---

## 🔄 Week 6: CI/CD, Monitoring & Testing

### Week 6 Goals
- Setup automated deployments
- Configure monitoring & logging
- Comprehensive testing
- Final production validation

### Daily Tasks

#### Day 1: GitHub Actions CI/CD
**Spec:** `20-github-actions.spec.md`

```bash
# Claude Code Prompt
Spec: "Create GitHub Actions workflow:
1. Build images on git push to main
2. Run tests
3. Push to OCI registry
4. Deploy to OKE cluster
5. Notify on success/failure"

Deliverable: `.github/workflows/deploy-oci.yaml`
```

#### Day 2: Monitoring with Prometheus
**Spec:** `21-prometheus-monitoring.spec.md`

```bash
# Claude Code Prompt
Spec: "Deploy Prometheus monitoring:
1. Install Prometheus on K8s
2. Configure scrape targets (Dapr, services)
3. Create dashboards
4. Setup alerts
5. Verify metrics collection"

Deliverable: Prometheus monitoring running
```

#### Day 3: Logging with Loki
**Spec:** `22-loki-logging.spec.md`

```bash
# Claude Code Prompt
Spec: "Deploy Loki for log aggregation:
1. Install Loki on K8s
2. Configure log collection
3. Setup Grafana dashboard
4. Verify log shipping
5. Test log queries"

Deliverable: Centralized logging operational
```

#### Day 4: Comprehensive Testing
**Spec:** `23-testing-strategy.spec.md`

**Test Cases:**
```
Unit Tests:
- Recurring task calculation
- Reminder time calculation
- Tag filtering logic
- Search functionality

Integration Tests:
- Task creation → Kafka event published
- Event consumed → Reminder scheduled
- Task completion → Next occurrence created
- WebSocket real-time updates

Load Tests:
- 100 concurrent users
- 1000 tasks per minute
- Kafka throughput
```

#### Day 5: Production Readiness Check
**Spec:** `24-production-checklist.spec.md`

**Checklist:**
- [ ] All features implemented & tested
- [ ] No critical bugs
- [ ] Security audit passed
- [ ] Load tests passed
- [ ] Monitoring operational
- [ ] Backups configured
- [ ] Disaster recovery plan
- [ ] Documentation complete
- [ ] Team trained
- [ ] Go-live approval

### Week 6 Deliverables
- [ ] CI/CD pipeline automated
- [ ] Monitoring dashboards active
- [ ] Logging centralized
- [ ] All tests passing
- [ ] Production ready

---

## 📊 Phase V Completion Criteria

### Must-Have Features ✅
- [x] Recurring tasks working
- [x] Due dates & reminders working
- [x] Priorities & tags implemented
- [x] Advanced search/filter/sort working
- [x] Kafka event streaming operational
- [x] Dapr integration complete
- [x] Minikube deployment successful
- [x] OCI OKE deployment successful
- [x] CI/CD automated
- [x] Monitoring & logging operational

### Performance Targets
- Response time: <200ms for API calls
- Kafka lag: <1 second
- Uptime: 99.9%
- Error rate: <0.1%

### Security Requirements
- All secrets in Kubernetes secrets, not code
- Network policies enforced
- RBAC configured
- TLS for all external communication
- Regular security audits

---

## 🎓 Implementation Notes

### Using Claude Code
Each task should follow this pattern:

```
1. Create/update spec file
2. Run Claude Code with spec as input
3. Review generated code
4. Test locally
5. Push to git
6. Move to next task
```

### Git Workflow
```bash
# For each day/task
git checkout -b feature/phase-v-day-1-specs
# Make changes
git add .
git commit -m "Phase V: Day 1 - Create comprehensive specs"
git push origin feature/phase-v-day-1-specs
# Create PR, review, merge
```

### Testing Approach
```bash
# Unit tests (local)
pytest tests/unit/

# Integration tests (against services)
pytest tests/integration/ -v

# Load tests (before production)
locust -f tests/load/locustfile.py
```

---

## 🚨 Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Kafka setup complexity | Use Redpanda Cloud for simpler managed service |
| Minikube resource issues | Allocate 6GB RAM, use lightweight images |
| OCI quota limits | Monitor usage, use always-free resources only |
| CI/CD failures | Test pipeline in staging first |
| Monitoring overhead | Use sampling, aggregate metrics |

---

## 📝 Documentation Deliverables

By end of Phase V:
- [x] Architecture diagram (detailed)
- [x] API documentation (OpenAPI)
- [x] Kafka topic schema documentation
- [x] Deployment guide (Minikube & OCI)
- [x] Troubleshooting guide
- [x] Operations runbook
- [x] Development setup guide
- [x] Contributing guidelines

---

**Good luck! 🚀 Aapka Phase V successful hoga!**
