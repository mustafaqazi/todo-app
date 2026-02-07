# Kubernetes Deployment Guide - Phase V

Complete guide for deploying the Phase V todo-app to Minikube and OCI Kubernetes Engine.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Manifest Structure](#manifest-structure)
3. [Quick Start (Minikube)](#quick-start-minikube)
4. [Production Deployment (OCI)](#production-deployment-oci)
5. [Manifest Reference](#manifest-reference)
6. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                     Kubernetes Cluster                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  todo-app Namespace                                      │   │
│  │                                                           │   │
│  │  ┌──────────────────┐  ┌──────────────────┐             │   │
│  │  │   Chat API       │  │  Notification    │             │   │
│  │  │ (Port 8000)      │  │  Service         │             │   │
│  │  │                  │  │  (Port 8001)     │             │   │
│  │  │ ┌──────────────┐ │  │ ┌──────────────┐ │             │   │
│  │  │ │ Application  │ │  │ │ Application  │ │             │   │
│  │  │ ├──────────────┤ │  │ ├──────────────┤ │             │   │
│  │  │ │ Dapr Sidecar │ │  │ │ Dapr Sidecar │ │             │   │
│  │  │ └──────────────┘ │  │ └──────────────┘ │             │   │
│  │  └──────────────────┘  └──────────────────┘             │   │
│  │                                                           │   │
│  │  ┌──────────────────┐  ┌──────────────────┐             │   │
│  │  │  Recurring Task  │  │   PostgreSQL     │             │   │
│  │  │  Service         │  │   Database       │             │   │
│  │  │  (Port 8002)     │  │   (Port 5432)    │             │   │
│  │  │                  │  │                  │             │   │
│  │  │ ┌──────────────┐ │  │ ┌──────────────┐ │             │   │
│  │  │ │ Application  │ │  │ │ PostgreSQL   │ │             │   │
│  │  │ ├──────────────┤ │  │ │ Container    │ │             │   │
│  │  │ │ Dapr Sidecar │ │  │ └──────────────┘ │             │   │
│  │  │ └──────────────┘ │  │                  │             │   │
│  │  └──────────────────┘  └──────────────────┘             │   │
│  │           │                    │                        │   │
│  │           └────────┬───────────┘                        │   │
│  │                    │                                    │   │
│  └────────────────────┼─────────────────────────────────────┘   │
│                       │                                          │
├───────────────────────┼──────────────────────────────────────────┤
│                       │                                          │
│  ┌────────────────────▼──────────────────────────────────────┐  │
│  │  Dapr Control Plane (dapr-system namespace)              │  │
│  │  - Sentry (mTLS)                                         │  │
│  │  - API Gateway                                           │  │
│  │  - Placement (service invocation)                        │  │
│  │  - Operator                                              │  │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  kafka Namespace                                          │  │
│  │                                                           │  │
│  │  ┌──────────────────────────────────────────────────┐   │  │
│  │  │  Kafka Cluster (Strimzi)                        │   │  │
│  │  │  - Kafka Brokers (1 for Minikube, 3+ for prod)  │   │  │
│  │  │  - Zookeeper (1 for Minikube, 3+ for prod)      │   │  │
│  │  │  - Topics: task-events, reminders, task-updates │   │  │
│  │  └──────────────────────────────────────────────────┘   │  │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Event Flow

```
Chat API
  │
  ├─ Publishes: task-events (create, update, complete)
  ├─ Publishes: reminders (reminder scheduled)
  └─ Consumes: state updates from Dapr

Notification Service
  │
  ├─ Subscribes: reminders topic
  └─ Sends: Email (SendGrid), Push notifications (Firebase)

Recurring Task Service
  │
  ├─ Subscribes: task-events topic
  └─ Creates: Next occurrences in database

Dapr Components
  │
  ├─ PubSub: Kafka (event streaming)
  ├─ StateStore: PostgreSQL (idempotency, state)
  └─ Scheduler: Reminder scheduling
```

---

## Manifest Structure

### Directory Layout

```
k8s/
├── manifests/                          # Core application manifests
│   ├── configmap.yaml                 # Application configuration
│   ├── secrets.yaml                   # Sensitive data (BASE64_PLACEHOLDER)
│   ├── secrets-template.yaml          # Template with instructions
│   │
│   ├── chat-api-deployment.yaml       # Chat API service + sidecar
│   ├── chat-api-service.yaml          # ClusterIP service
│   │
│   ├── notification-service-deployment.yaml
│   ├── notification-service.yaml
│   │
│   ├── recurring-task-service-deployment.yaml
│   ├── recurring-task-service.yaml
│   │
│   ├── postgresql-deployment.yaml     # PostgreSQL database
│   │
│   ├── rbac.yaml                      # Roles and RoleBindings
│   ├── network-policies.yaml          # Network segmentation
│   ├── resource-quotas.yaml           # CPU/memory quotas
│   │
│   └── kustomization.yaml             # Kustomize base
│
├── dapr/                              # Dapr components
│   └── components.yaml                # PubSub, StateStore, Scheduler
│
├── kafka/                             # Kafka infrastructure
│   ├── kafka-cluster.yaml             # Kafka broker + Zookeeper
│   └── kafka-topics.yaml              # Topic definitions
│
├── OCI_DEPLOYMENT_GUIDE.md            # OCI-specific instructions
└── [helm-charts/]                     # Optional Helm charts

scripts/
├── setup-minikube.sh                  # Initialize Minikube cluster
├── deploy-minikube.sh                 # Deploy to Minikube
├── test-minikube.sh                   # Run integration tests
├── cleanup-minikube.sh                # Cleanup resources
├── validate-manifests.sh              # Validate YAML syntax
└── verify-deployment.sh               # Verify running deployment
```

### File Purposes

| File | Purpose | Size | Replicas | Dependencies |
|------|---------|------|----------|--------------|
| configmap.yaml | Environment variables | 2KB | N/A | None |
| secrets.yaml | API keys, passwords | 2KB | N/A | None |
| chat-api-deployment.yaml | Main API service | 5KB | 2/Minikube, 3/Prod | configmap, secrets |
| notification-service-deployment.yaml | Kafka consumer for reminders | 4KB | 2/Minikube, 3/Prod | configmap, secrets, kafka |
| recurring-task-service-deployment.yaml | Kafka consumer for events | 3KB | 1/Minikube, 2/Prod | configmap, secrets, kafka |
| postgresql-deployment.yaml | Database | 4KB | 1 | app-secrets |
| dapr/components.yaml | Dapr configuration | 6KB | N/A | todo-app namespace |
| kafka/kafka-cluster.yaml | Kafka broker + ZK | 3KB | 1/Minikube, 3/Prod | kafka namespace |
| kafka/kafka-topics.yaml | Topic definitions | 3KB | N/A | kafka-cluster |
| rbac.yaml | Service account permissions | 3KB | N/A | todo-app namespace |
| network-policies.yaml | Network segmentation | 4KB | N/A | todo-app, kafka namespaces |
| resource-quotas.yaml | Resource limits | 3KB | N/A | todo-app namespace |

---

## Quick Start (Minikube)

### Prerequisites Check

```bash
# Verify all tools are installed
command -v minikube && echo "✓ Minikube installed" || echo "✗ Minikube not found"
command -v kubectl && echo "✓ kubectl installed" || echo "✗ kubectl not found"
command -v docker && echo "✓ Docker installed" || echo "✗ Docker not found"

# Verify system resources (minimum 4 CPU, 6GB RAM for Minikube)
minikube config view | grep cpus
minikube config view | grep memory
```

### Step 1: Validate Manifests

```bash
# Syntax and schema validation
./scripts/validate-manifests.sh

# Expected output: All manifests passed validation!
```

### Step 2: Initialize Minikube Cluster

```bash
# Start Minikube with Dapr and Strimzi
# This takes ~30 minutes
./scripts/setup-minikube.sh

# Verify cluster is ready
kubectl get nodes -o wide
kubectl get pods -n dapr-system
kubectl get pods -n kafka
```

### Step 3: Deploy Applications

```bash
# Build Docker images and deploy to Minikube
# This takes ~5 minutes
./scripts/deploy-minikube.sh

# Verify deployments
kubectl get deployments -n todo-app -o wide
kubectl get pods -n todo-app -o wide
```

### Step 4: Verify Deployment

```bash
# Run comprehensive verification
./scripts/verify-deployment.sh

# Expected: All verification checks passed!
```

### Step 5: Test the System

```bash
# Run integration tests
./scripts/test-minikube.sh

# Check API health
kubectl port-forward svc/chat-api 8000:8000 -n todo-app
curl http://localhost:8000/health
```

### Access Services

```bash
# Terminal 1: Port forward Chat API
kubectl port-forward svc/chat-api 8000:8000 -n todo-app

# Terminal 2: Port forward Notification Service
kubectl port-forward svc/notification-service 8001:8001 -n todo-app

# Terminal 3: Port forward Database
kubectl port-forward svc/postgres 5432:5432 -n todo-app

# Access APIs
curl http://localhost:8000/api/v1/health
curl http://localhost:8001/health
psql -h localhost -U todo_user -d todo_db
```

### View Logs

```bash
# Chat API logs
kubectl logs -f deployment/chat-api -n todo-app -c chat-api

# Dapr sidecar logs
kubectl logs -f deployment/chat-api -n todo-app -c daprd

# Notification service logs
kubectl logs -f deployment/notification-service -n todo-app -c notification-service

# Kafka logs
kubectl logs -f pod/kafka-0 -n kafka
```

### Cleanup

```bash
# Delete all resources but keep data
./scripts/cleanup-minikube.sh

# Stop Minikube cluster
minikube stop

# Delete Minikube cluster (irreversible)
minikube delete
```

---

## Production Deployment (OCI)

See [OCI_DEPLOYMENT_GUIDE.md](./k8s/OCI_DEPLOYMENT_GUIDE.md) for complete production instructions.

Quick summary:
1. Create OKE cluster with 3+ nodes
2. Configure managed PostgreSQL (Neon or OCI MySQL)
3. Modify manifests for production (replicas, storage classes, resource limits)
4. Build and push Docker images to OCI Container Registry
5. Deploy using kubectl with production-grade secrets management
6. Enable monitoring, autoscaling, and alerting

---

## Manifest Reference

### ConfigMap (configmap.yaml)

**Purpose**: Environment variables for all services

**Key Sections**:
- Database connection string
- Dapr host/port
- Kafka broker addresses and topics
- Feature flags (recurring tasks, reminders, tags, search)
- Logging configuration
- CORS allowed origins

**Mounted As**: Environment variables in all containers

**When to Update**:
- Changing database host/port
- Adding new feature flags
- Updating Kafka broker addresses

### Secrets (secrets.yaml)

**Purpose**: Store sensitive data (API keys, passwords)

**Required Secrets**:
- `JWT_SECRET`: Token signing (generate with `openssl rand -hex 32`)
- `DATABASE_PASSWORD`: PostgreSQL user password
- `SENDGRID_API_KEY`: Email API key
- `FIREBASE_SERVICE_ACCOUNT_JSON`: Push notifications
- `BETTER_AUTH_SECRET`: Session signing
- `COHERE_API_KEY`: AI features (optional)
- `SENTRY_DSN`: Error tracking (optional)

**⚠️ WARNING**: Never commit actual secret values!

**How to Create**:
```bash
# Method 1: Using kubectl (Minikube)
kubectl create secret generic app-secrets -n todo-app \
  --from-literal=JWT_SECRET="$(openssl rand -hex 32)" \
  --from-literal=DATABASE_PASSWORD="your-password"

# Method 2: From environment variables
kubectl create secret generic app-secrets -n todo-app \
  --from-literal=JWT_SECRET="$JWT_SECRET" \
  --from-literal=DATABASE_PASSWORD="$DB_PASSWORD"

# Method 3: External Secrets Operator (Production)
kubectl apply -f external-secret.yaml
```

### Chat API Deployment (chat-api-deployment.yaml)

**Purpose**: Main REST API service

**Features**:
- 2 replicas (Minikube), 3+ (production)
- Rolling update strategy (maxSurge=1, maxUnavailable=0)
- Dapr sidecar injection enabled
- Health checks (readiness + liveness probes)
- Security context (non-root user, no privilege escalation)
- Pod disruption budget (ensures 1 pod always available)
- Anti-affinity (spreads pods across nodes)

**Port**: 8000 (HTTP)

**Health Endpoint**: `/health`

**Service Account**: chat-api

**Dapr Configuration**:
- app-id: chat-api
- app-port: 8000
- Publishes: task-events, reminders topics
- Invokes: Notification service, Recurring task service

**Resource Limits** (per container):
- Requests: 250m CPU, 256Mi memory
- Limits: 500m CPU, 512Mi memory

### Notification Service Deployment (notification-service-deployment.yaml)

**Purpose**: Kafka consumer for reminder events

**Features**:
- 2 replicas (Minikube), 3+ (production)
- Subscribes to: reminders topic
- Sends: Email (SendGrid), Push (Firebase)
- Dapr state store for idempotency
- Init container: Waits for Kafka broker

**Port**: 8001 (HTTP)

**Health Endpoint**: `/health`

**Service Account**: notification-service

**Dapr Configuration**:
- app-id: notification-service
- app-port: 8001
- Subscribes: reminders (pub/sub)
- Uses: statestore (PostgreSQL)

### Recurring Task Service Deployment (recurring-task-service-deployment.yaml)

**Purpose**: Kafka consumer for task events

**Features**:
- 1 replica (Minikube), 2+ (production)
- Subscribes to: task-events topic
- Creates: Next recurring task instances
- Maintains: Idempotency via state store

**Port**: 8002 (HTTP)

**Health Endpoint**: `/health`

**Service Account**: recurring-task-service

**Dapr Configuration**:
- app-id: recurring-task-service
- app-port: 8002
- Subscribes: task-events (pub/sub)
- Uses: statestore (PostgreSQL)

### PostgreSQL Deployment (postgresql-deployment.yaml)

**Purpose**: Primary data store

**Features**:
- Single replica (StatefulSet alternative for production)
- Persistent volume (ephemeral for Minikube, PVC for production)
- Health checks (pg_isready)
- Backup-friendly configuration

**Port**: 5432 (PostgreSQL)

**Default Database**: todo_db

**Default User**: todo_user

**Password**: From `app-secrets.DATABASE_PASSWORD`

**Used By**:
- Chat API (schema, queries)
- Dapr state store (idempotency)
- Recurring Task Service (schema)

### RBAC (rbac.yaml)

**Purpose**: Minimal required permissions per service

**Roles**:
- `chat-api`: Read app-config, app-secrets
- `notification-service`: Read app-config, app-secrets
- `recurring-task-service`: Read app-config, app-secrets
- `postgres`: Read app-secrets
- `dapr-operator` (cluster-wide): Read Dapr components

**Principle**: Least privilege - each service gets only what it needs

### Network Policies (network-policies.yaml)

**Purpose**: Network segmentation and security

**Policies**:
1. Default deny all ingress (explicit allow only)
2. Allow: Chat API ← Notification Service
3. Allow: Chat API ← Recurring Task Service
4. Allow: Notification Service ← Dapr sidecars
5. Allow: Recurring Task Service ← Dapr sidecars
6. Allow: PostgreSQL ← App services + Dapr
7. Allow: Kafka ← todo-app namespace

**Effect**: Prevents lateral movement, contains breaches

### Resource Quotas (resource-quotas.yaml)

**Purpose**: Prevent resource exhaustion

**Quotas** (per namespace):
- Max 10 pods
- Max 4 CPU (total requests)
- Max 8GB memory (total requests)
- Max 8 CPU (total limits)
- Max 16GB memory (total limits)

**Limits** (per container):
- Min: 50m CPU, 64Mi memory
- Max: 1000m CPU, 2Gi memory
- Default: 500m CPU, 512Mi memory

**Benefits**: Fair resource allocation, prevents noisy neighbors, cost control

### Dapr Components (k8s/dapr/components.yaml)

**Pub/Sub Component** (Kafka):
- Brokers: kafka-bootstrap.kafka.svc.cluster.local:9092
- Consumer group: dapr-consumer-group
- Initial offset: newest
- Partition key: user_id (for ordering)

**State Store Component** (PostgreSQL):
- Connection string from secrets
- Table: dapr_state
- Metadata table: dapr_metadata
- Used for: Idempotency, state management

**Secrets Component**:
- Type: kubernetes secrets
- Scope: All services

**Scheduler Component** (optional):
- Poll interval: 1 minute
- Max active jobs: 100

### Kafka Cluster (k8s/kafka/kafka-cluster.yaml)

**Kafka Brokers**:
- Minikube: 1 replica (ephemeral storage)
- Production: 3+ replicas (persistent storage)
- Resources: 500m CPU, 1Gi memory (Minikube); scale up for production

**Zookeeper**:
- Minikube: 1 replica
- Production: 3 replicas

**Configuration**:
- Retention: 7 days, 1GB limit
- Compression: snappy
- Auto topic creation: enabled (development only)
- Network threads: 8
- IO threads: 8

### Kafka Topics (k8s/kafka/kafka-topics.yaml)

**Topics**:

| Name | Partitions | Retention | Consumers | Purpose |
|------|-----------|-----------|-----------|---------|
| task-events | 3 | 7 days | Recurring Task Service | Task lifecycle |
| reminders | 3 | 7 days | Notification Service | Reminder scheduling |
| task-updates | 3 | 7 days | - | Non-critical updates |
| notifications | 1 | 30 days | - | Audit trail |
| dlq | 1 | 30 days | - | Dead letter queue |

**Compression**: snappy (all topics)

---

## Troubleshooting

### Common Issues

#### 1. Pods stuck in Pending

```bash
# Describe pod to see events
kubectl describe pod <POD_NAME> -n todo-app

# Check for:
# - Insufficient resources (CPU/memory)
# - PVC not bound
# - Node selectors not matching
# - Taints/tolerations issues

# Solution:
minikube resource increase memory 8000  # Increase Minikube memory
```

#### 2. Pods crashing with ImagePullBackOff

```bash
# Check image exists in Minikube
minikube image ls | grep todo-app

# Rebuild and load image
docker build -t todo-app-backend:latest backend/
minikube image load todo-app-backend:latest

# Verify image pull policy
kubectl get deployment chat-api -n todo-app -o yaml | grep imagePullPolicy
```

#### 3. Database connection timeout

```bash
# Verify PostgreSQL is running
kubectl get pod -l app=postgres -n todo-app

# Check connectivity from app pod
kubectl exec -it <CHAT_API_POD> -n todo-app -c chat-api -- sh
nc -zv postgres.todo-app.svc.cluster.local 5432

# Check database logs
kubectl logs -f pod/postgres-0 -n todo-app  # or deployment/postgres

# Verify connection string in configmap
kubectl get configmap app-config -n todo-app -o yaml | grep DATABASE_URL
```

#### 4. Kafka topics not created

```bash
# Check Kafka broker status
kubectl get pods -n kafka -o wide

# Check Kafka operator logs
kubectl logs -f deployment/strimzi-cluster-operator -n kafka

# List topics manually
kubectl exec pod/kafka-0 -n kafka -- \
  /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list

# Create topic manually if needed
kubectl apply -f k8s/kafka/kafka-topics.yaml
```

#### 5. Dapr sidecar not injecting

```bash
# Check if pod has Dapr annotation
kubectl get pod <POD_NAME> -n todo-app -o yaml | grep -A5 "dapr.io"

# Verify dapr-injector is running
kubectl get pods -n dapr-system | grep injector

# Restart deployment to trigger re-injection
kubectl rollout restart deployment/chat-api -n todo-app
```

#### 6. High memory usage

```bash
# Check current memory usage
kubectl top pods -n todo-app

# Check memory limits
kubectl describe deployment chat-api -n todo-app | grep -A5 "Limits"

# Increase limit if needed
kubectl set resources deployment chat-api -n todo-app \
  --limits=memory=1Gi --requests=memory=512Mi
```

#### 7. Network policy blocking traffic

```bash
# Check network policies
kubectl get networkpolicy -n todo-app

# Test connectivity (from inside a pod)
kubectl exec -it <POD> -n todo-app -- sh
nc -zv notification-service.todo-app.svc.cluster.local 8001

# Debug network policy
kubectl get networkpolicy -n todo-app -o yaml
# Verify pod selectors and ports match deployment labels
```

#### 8. Service discovery not working

```bash
# Test DNS resolution from pod
kubectl exec -it <POD> -n todo-app -- nslookup chat-api.todo-app.svc.cluster.local

# Check service definition
kubectl get svc chat-api -n todo-app -o yaml

# Verify selector matches pod labels
kubectl get pods -n todo-app --show-labels
```

### Debugging Commands

```bash
# Get cluster status
kubectl cluster-info
kubectl get nodes -o wide

# View all resources
kubectl get all -n todo-app
kubectl get all -n kafka

# Pod debugging
kubectl describe pod <POD_NAME> -n todo-app  # Events, conditions
kubectl logs <POD_NAME> -n todo-app          # Container logs
kubectl logs <POD_NAME> -n todo-app -c daprd # Dapr sidecar logs
kubectl exec -it <POD_NAME> -n todo-app -- sh # Interactive shell

# Service debugging
kubectl get svc -n todo-app -o wide
kubectl get endpoints <SERVICE> -n todo-app

# Storage debugging
kubectl get pvc -n todo-app
kubectl get pv

# Dapr debugging
kubectl get components -n todo-app
kubectl get configurations -n todo-app

# Resource usage
kubectl top nodes
kubectl top pods -n todo-app

# Events
kubectl get events -n todo-app --sort-by='.lastTimestamp'

# Deployment history
kubectl rollout history deployment/chat-api -n todo-app
kubectl rollout status deployment/chat-api -n todo-app
```

---

## Best Practices

### Development
- Use Minikube for local testing
- Keep images small (use Alpine base)
- Use resource limits to catch issues early
- Enable network policies to catch connectivity issues

### Staging
- Use OKE test cluster
- Use persistent volumes for databases
- Enable monitoring and logging
- Test disaster recovery procedures

### Production
- Use managed databases (Neon PostgreSQL)
- Enable persistent volumes with backups
- Use private container registry
- Implement secret management (Vault/External Secrets)
- Enable monitoring, alerting, and logging
- Use pod disruption budgets
- Implement network policies
- Use ingress for API access
- Enable autoscaling (HPA + cluster autoscaling)

---

## References

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Dapr Documentation](https://docs.dapr.io/)
- [Strimzi Kafka Operator](https://strimzi.io/docs/)
- [Minikube Documentation](https://minikube.sigs.k8s.io/)
- [OCI Kubernetes Engine](https://docs.oracle.com/en-us/iaas/kubernetes/)

---

## Support

For issues or questions:
1. Check [Troubleshooting](#troubleshooting) section
2. Review logs using kubectl commands
3. Run validate-manifests.sh to check configuration
4. Run verify-deployment.sh to check running state
5. Check component health in Dapr dashboard (port 8080)

---

Generated: 2026-02-06
Version: 1.0.0 (Phase V)
Last Updated: Kubernetes 1.28+
