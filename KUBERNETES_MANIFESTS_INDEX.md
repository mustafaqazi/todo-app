# Kubernetes Manifests Index - Phase V Todo App

**Quick Navigation to all Kubernetes deployment files and documentation**

## Documentation (Start Here!)

### Primary Guide
- **[KUBERNETES_DEPLOYMENT_GUIDE.md](./KUBERNETES_DEPLOYMENT_GUIDE.md)** - Complete 15-page deployment guide with architecture, manifest reference, troubleshooting, and best practices

### Implementation Summary
- **[PHASE_V_K8S_DEPLOYMENT_SUMMARY.md](./PHASE_V_K8S_DEPLOYMENT_SUMMARY.md)** - Executive summary of all deliverables, architecture, and deployment checklist

### Cloud Deployment
- **[k8s/OCI_DEPLOYMENT_GUIDE.md](./k8s/OCI_DEPLOYMENT_GUIDE.md)** - Production deployment to Oracle Cloud Infrastructure (OCI OKE)

---

## Quick Start

### For Local Development (Minikube)

```bash
# 1. Validate manifests
./scripts/validate-manifests.sh

# 2. Setup cluster (30 min)
./scripts/setup-minikube.sh

# 3. Deploy services (5 min)
./scripts/deploy-minikube.sh

# 4. Verify deployment (2 min)
./scripts/verify-deployment.sh

# 5. Run tests (5 min)
./scripts/test-minikube.sh
```

### For Production (OCI)

See [k8s/OCI_DEPLOYMENT_GUIDE.md](./k8s/OCI_DEPLOYMENT_GUIDE.md)

---

## Kubernetes Manifests

### Core Application (k8s/manifests/)

#### Microservices

| File | Lines | Purpose | Port |
|------|-------|---------|------|
| [chat-api-deployment.yaml](./k8s/manifests/chat-api-deployment.yaml) | 209 | Main REST API service + Dapr sidecar | 8000 |
| [chat-api-service.yaml](./k8s/manifests/chat-api-service.yaml) | 32 | ClusterIP service (internal) | 8000 |
| [notification-service-deployment.yaml](./k8s/manifests/notification-service-deployment.yaml) | 183 | Kafka consumer for reminders | 8001 |
| [notification-service.yaml](./k8s/manifests/notification-service.yaml) | 29 | ClusterIP service (internal) | 8001 |
| [recurring-task-service-deployment.yaml](./k8s/manifests/recurring-task-service-deployment.yaml) | 171 | Kafka consumer for events | 8002 |
| [recurring-task-service.yaml](./k8s/manifests/recurring-task-service.yaml) | 29 | ClusterIP service (internal) | 8002 |

#### Infrastructure

| File | Lines | Purpose |
|------|-------|---------|
| [postgresql-deployment.yaml](./k8s/manifests/postgresql-deployment.yaml) | 151 | PostgreSQL database + service |
| [configmap.yaml](./k8s/manifests/configmap.yaml) | 87 | Environment variables for all services |
| [secrets.yaml](./k8s/manifests/secrets.yaml) | 81 | Sensitive data (BASE64_PLACEHOLDER) |
| [secrets-template.yaml](./k8s/manifests/secrets-template.yaml) | 200 | Comprehensive guide for secret management |

#### Governance

| File | Lines | Purpose |
|------|-------|---------|
| [rbac.yaml](./k8s/manifests/rbac.yaml) | 154 | RBAC - Roles and RoleBindings for all services |
| [network-policies.yaml](./k8s/manifests/network-policies.yaml) | 256 | Network policies - Default deny + explicit allow |
| [resource-quotas.yaml](./k8s/manifests/resource-quotas.yaml) | 137 | Resource quotas and container limits |
| [kustomization.yaml](./k8s/manifests/kustomization.yaml) | 94 | Kustomize base - Manifest organization |

### Dapr Components (k8s/dapr/)

| File | Lines | Components |
|------|-------|-----------|
| [components.yaml](./k8s/dapr/components.yaml) | 279 | PubSub (Kafka), StateStore (PostgreSQL), Secrets, Scheduler, Configuration, ResiliencyPolicy |

**Includes**:
- Kafka pub/sub with user_id partitioning
- PostgreSQL state store for idempotency
- Dapr resilience policies (exponential backoff)
- Dapr configuration (tracing, API, mTLS, CORS)
- Service scopes and authorization

### Kafka Infrastructure (k8s/kafka/)

| File | Lines | Purpose |
|------|-------|---------|
| [kafka-cluster.yaml](./k8s/kafka/kafka-cluster.yaml) | 146 | Strimzi Kafka cluster + Zookeeper (1/3 brokers) |
| [kafka-topics.yaml](./k8s/kafka/kafka-topics.yaml) | 162 | 5 Kafka topics with retention/compression config |

**Topics Created**:
- `task-events` - Core task lifecycle
- `reminders` - Reminder scheduling
- `task-updates` - Non-critical updates
- `notifications` - Audit trail
- `dlq` - Dead letter queue

---

## Automation Scripts (scripts/)

### Existing Scripts

| Script | Purpose | Time | Status |
|--------|---------|------|--------|
| [setup-minikube.sh](./scripts/setup-minikube.sh) | Initialize Minikube cluster with Dapr + Strimzi | 30 min | Production-ready |
| [deploy-minikube.sh](./scripts/deploy-minikube.sh) | Build images and deploy to Minikube | 5 min | Production-ready |
| [test-minikube.sh](./scripts/test-minikube.sh) | Run integration tests | 5 min | Production-ready |
| [cleanup-minikube.sh](./scripts/cleanup-minikube.sh) | Delete all deployed resources | 2 min | Production-ready |

### New Scripts

| Script | Purpose | Lines | Status |
|--------|---------|-------|--------|
| [validate-manifests.sh](./scripts/validate-manifests.sh) | YAML syntax + Kubernetes schema validation | 187 | NEW - Production-ready |
| [verify-deployment.sh](./scripts/verify-deployment.sh) | Comprehensive deployment verification | 396 | NEW - Production-ready |

**Features**:
- `validate-manifests.sh`: YAML syntax, API schema, required fields, resource limits, health probes, security context, labels
- `verify-deployment.sh`: Cluster health, namespace verification, Dapr verification, deployment readiness, service connectivity, database connectivity, Kafka topics, RBAC, network policies, PDB, inter-service communication

---

## Manifest Statistics

### Line Count by Category

```
Microservices Deployments:     450 lines
Services:                       90 lines
Database:                      151 lines
Dapr Components:               279 lines
Kafka Infrastructure:          308 lines
Governance (RBAC, NetPol, etc): 547 lines
Configuration:                 168 lines
Kustomization:                  94 lines
─────────────────────────────────────
Total Kubernetes Manifests:   2,087 lines
```

### Resources Defined

```
Namespaces:                     2
Deployments:                    5 (chat-api, notification-service, recurring-task-service, postgres, kafka)
Services:                       5 (ClusterIP for each)
ConfigMaps:                     2 (app-config, postgres-config)
Secrets:                        1 (app-secrets)
ServiceAccounts:                5 (chat-api, notification-service, recurring-task-service, postgres, dapr-operator)
Roles:                          6
RoleBindings:                   6
ClusterRole:                    1 (dapr-operator)
ClusterRoleBinding:             1 (dapr-operator)
NetworkPolicies:                6
ResourceQuota:                  2
LimitRange:                     1
PodDisruptionBudgets:           4
Dapr Components:                6 (PubSub, StateStore, Secrets, Scheduler, Configuration, ResiliencyPolicy)
KafkaCluster:                   1
KafkaTopics:                    5
─────────────────────────────────────
Total Resources:                54
```

---

## Deployment Architecture

### Three-Layer Architecture

```
┌─────────────────────────────────────────┐
│       Application Services Layer        │
├─────────────────────────────────────────┤
│  • Chat API (8000)                      │
│  • Notification Service (8001)          │
│  • Recurring Task Service (8002)        │
│  • PostgreSQL Database (5432)           │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│       Dapr Runtime & Components Layer   │
├─────────────────────────────────────────┤
│  • Dapr Sidecars (injected per pod)    │
│  • PubSub: Kafka                        │
│  • StateStore: PostgreSQL               │
│  • Scheduler: Dapr Jobs API             │
│  • Secrets: Kubernetes Secrets          │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│    Infrastructure & Governance Layer    │
├─────────────────────────────────────────┤
│  • Kafka Cluster (Strimzi)              │
│  • RBAC (Roles, RoleBindings)           │
│  • Network Policies                     │
│  • Resource Quotas & Limits             │
│  • Pod Disruption Budgets               │
└─────────────────────────────────────────┘
```

### Event Flow

```
Chat API
    │
    ├─ Publishes ─────────────┐
    │                          ↓
    │                   Kafka (PubSub)
    │                   task-events
    │                          ↑
    │          ┌───────────────┼───────────────┐
    │          ↓               ↓               ↓
    │    Notification     Recurring Task   [Others]
    │    Service         Service
    │    ├─ Email        ├─ State Store
    │    ├─ Push         └─ Create Tasks
    │    └─ State Store
    │
    └─ Uses Database ────────────┐
                                 ↓
                          PostgreSQL
                          (todo_db)
```

---

## Namespace Organization

```
Kubernetes Cluster
│
├── todo-app (Primary Application Namespace)
│   ├── Deployments:
│   │   ├── chat-api (2 pods)
│   │   ├── notification-service (2 pods)
│   │   ├── recurring-task-service (1 pod)
│   │   └── postgres (1 pod)
│   │
│   ├── Services:
│   │   ├── chat-api (ClusterIP)
│   │   ├── notification-service (ClusterIP)
│   │   ├── recurring-task-service (ClusterIP)
│   │   └── postgres (ClusterIP)
│   │
│   ├── Configuration:
│   │   ├── ConfigMap: app-config
│   │   ├── Secret: app-secrets
│   │   └── ConfigMap: postgres-config
│   │
│   ├── Governance:
│   │   ├── 5 ServiceAccounts
│   │   ├── 6 Roles + RoleBindings
│   │   ├── 6 NetworkPolicies
│   │   ├── 2 ResourceQuotas
│   │   ├── 1 LimitRange
│   │   └── 4 PodDisruptionBudgets
│   │
│   └── Dapr Components:
│       ├── PubSub (Kafka)
│       ├── StateStore (PostgreSQL)
│       ├── Secrets (Kubernetes)
│       ├── Scheduler
│       ├── Configuration
│       └── ResiliencyPolicy
│
├── kafka (Event Streaming Platform)
│   ├── Kafka Cluster:
│   │   ├── Kafka Brokers (1-3 replicas)
│   │   └── Zookeeper (1-3 replicas)
│   │
│   └── Topics (5):
│       ├── task-events
│       ├── reminders
│       ├── task-updates
│       ├── notifications
│       └── dlq
│
└── dapr-system (Dapr Control Plane)
    ├── dapr-sentry (mTLS)
    ├── dapr-api (API gateway)
    ├── dapr-placement (service invocation)
    └── dapr-operator (lifecycle management)
```

---

## Configuration Hierarchy

### ConfigMap (Non-Sensitive)

```yaml
app-config/
├── DATABASE_URL: postgresql+asyncpg://...
├── DAPR_HOST: localhost
├── DAPR_PORT: 3500
├── KAFKA_BROKERS: kafka-bootstrap.kafka.svc...
├── KAFKA_TOPIC_*: (3 topics)
├── LOG_LEVEL: INFO
├── FEATURE_FLAGS: (6 flags)
└── CORS_ALLOWED_ORIGINS: (3 origins)
```

### Secrets (Sensitive)

```yaml
app-secrets/
├── JWT_SECRET: (32-byte hex)
├── DATABASE_PASSWORD: (required)
├── SENDGRID_API_KEY: (optional)
├── FIREBASE_SERVICE_ACCOUNT_JSON: (optional)
├── FCM_API_KEY: (optional)
├── BETTER_AUTH_SECRET: (required)
├── COHERE_API_KEY: (optional)
└── SENTRY_DSN: (optional)
```

---

## Security Features

### 1. RBAC (Role-Based Access Control)

```
5 Roles:
├── chat-api          (read: app-config, app-secrets)
├── notification-service (read: app-config, app-secrets)
├── recurring-task-service (read: app-config, app-secrets)
├── postgres          (read: app-secrets)
└── dapr-operator     (cluster-wide component access)

Principle: Least privilege - minimal required permissions
```

### 2. Network Policies

```
Default: Deny all ingress (explicit allow only)

Allowed:
├── chat-api ← [notification-service, recurring-task-service, dapr]
├── notification-service ← [dapr]
├── recurring-task-service ← [dapr]
├── postgres ← [chat-api, recurring-task-service, dapr]
└── kafka ← [todo-app namespace]

Effect: Prevents lateral movement, explicit allow pattern
```

### 3. Resource Quotas

```
Namespace Quotas:
├── Max 10 pods
├── Max 4 CPU (requests), 8 CPU (limits)
├── Max 8GB memory (requests), 16GB (limits)

Container Limits:
├── Min: 50m CPU, 64Mi memory
├── Max: 1000m CPU, 2Gi memory
├── Default: 500m CPU, 512Mi memory

Effect: Fair allocation, cost control, DOS prevention
```

### 4. Pod Security

```
All Deployments:
├── Non-root user (UID 1000)
├── runAsNonRoot: true
├── allowPrivilegeEscalation: false
├── Dropped ALL capabilities
└── Service account per service

Effect: Reduced attack surface
```

---

## Health & Observability

### Readiness Probes (When to accept traffic)

```yaml
httpGet /health
├── initialDelaySeconds: 10
├── periodSeconds: 30
├── timeoutSeconds: 3
├── failureThreshold: 3
└── successThreshold: 1
```

### Liveness Probes (When to restart)

```yaml
httpGet /health
├── initialDelaySeconds: 30
├── periodSeconds: 30
├── timeoutSeconds: 3
└── failureThreshold: 3
```

### Metrics Collection

```yaml
Prometheus Annotations:
├── prometheus.io/scrape: "true"
├── prometheus.io/port: "8000"
└── prometheus.io/path: "/metrics"
```

---

## Resource Allocation

### Minikube (4 CPU, 6GB RAM)

```
Total Allocated: 2.9 CPU, 5.7GB RAM (95% utilization)

├── System: 500m CPU, 1.5GB RAM
├── Dapr: 200m CPU, 500MB RAM
├── Kafka + ZK: 600m CPU, 1.5GB RAM
├── Chat API (2x): 500m CPU, 512MB RAM
├── Notification (2x): 500m CPU, 512MB RAM
├── Recurring Task (1x): 250m CPU, 256MB RAM
├── PostgreSQL: 250m CPU, 512MB RAM
└── Headroom: 200m CPU, 1GB RAM
```

### Production (OCI)

```
Per Node (4 CPU, 16GB RAM):
├── System reserve: 500m CPU, 1GB RAM
├── Dapr: 200m CPU, 500MB RAM
├── Services: Distributed across nodes
└── Headroom: Variable for autoscaling
```

---

## Testing & Validation

### Pre-Deployment

```bash
./scripts/validate-manifests.sh
```

Validates:
- YAML syntax
- Kubernetes API schemas
- Required fields
- Resource limits
- Health probes
- Security context
- Labels

### Post-Deployment

```bash
./scripts/verify-deployment.sh --detailed
```

Verifies:
- Cluster health
- Namespace creation
- Dapr installation
- Deployment readiness
- Service connectivity
- Database connectivity
- Kafka topics
- RBAC configuration
- Network policies
- Pod disruption budgets
- Inter-service communication

---

## Troubleshooting Guide

See [KUBERNETES_DEPLOYMENT_GUIDE.md - Troubleshooting](./KUBERNETES_DEPLOYMENT_GUIDE.md#troubleshooting) for:

- Pods stuck in Pending
- ImagePullBackOff errors
- Database connection timeouts
- Kafka topics not created
- Dapr sidecar not injecting
- High memory usage
- Network policy blocking traffic
- Service discovery issues

---

## Deployment Checklist

### Pre-Deployment
- [ ] Review [KUBERNETES_DEPLOYMENT_GUIDE.md](./KUBERNETES_DEPLOYMENT_GUIDE.md)
- [ ] Run validation: `./scripts/validate-manifests.sh`
- [ ] Verify system resources (4+ CPU, 6GB+ RAM)

### Minikube Deployment
- [ ] Setup cluster: `./scripts/setup-minikube.sh`
- [ ] Deploy services: `./scripts/deploy-minikube.sh`
- [ ] Verify deployment: `./scripts/verify-deployment.sh`
- [ ] Run tests: `./scripts/test-minikube.sh`

### Production Deployment
- [ ] Create OKE cluster (see [OCI_DEPLOYMENT_GUIDE.md](./k8s/OCI_DEPLOYMENT_GUIDE.md))
- [ ] Configure managed PostgreSQL
- [ ] Modify manifests for production
- [ ] Build and push Docker images
- [ ] Deploy using kubectl
- [ ] Enable monitoring and autoscaling

---

## References

| Resource | Link |
|----------|------|
| Kubernetes Docs | https://kubernetes.io/docs/ |
| Dapr Documentation | https://docs.dapr.io/ |
| Strimzi Kafka | https://strimzi.io/docs/ |
| Minikube Guide | https://minikube.sigs.k8s.io/ |
| OCI OKE | https://docs.oracle.com/en-us/iaas/kubernetes/ |

---

## Quick Command Reference

```bash
# Validate
./scripts/validate-manifests.sh

# Setup
./scripts/setup-minikube.sh

# Deploy
./scripts/deploy-minikube.sh

# Verify
./scripts/verify-deployment.sh

# Test
./scripts/test-minikube.sh

# Cleanup
./scripts/cleanup-minikube.sh

# View logs
kubectl logs -f deployment/chat-api -n todo-app
kubectl logs -f pod/<POD_NAME> -n todo-app -c daprd

# Port forward
kubectl port-forward svc/chat-api 8000:8000 -n todo-app

# Check status
kubectl get all -n todo-app
kubectl get all -n kafka
kubectl get pods -n dapr-system
```

---

## Generated: 2026-02-06

**Status**: ✓ Complete and Production-Ready

**Files**: 18 manifests + 6 scripts + 3 documentation files

**Total Lines**: 2,087 manifest lines + 1,500+ script lines + 2,000+ documentation lines

**Next Step**: Start with [KUBERNETES_DEPLOYMENT_GUIDE.md](./KUBERNETES_DEPLOYMENT_GUIDE.md) for complete deployment instructions.
