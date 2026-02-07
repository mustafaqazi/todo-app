# Phase 5 Quick Deployment Reference

## 60-Second Quick Start

```bash
# 1. Initialize Minikube (10-15 min, run once)
./scripts/setup-minikube.sh

# 2. Deploy services (3-5 min)
./scripts/deploy-minikube.sh

# 3. Verify deployment
kubectl get pods -n todo-app
kubectl get svc -n todo-app

# 4. Port forward to access API
kubectl port-forward -n todo-app svc/chat-api 8000:8000

# 5. Test the API
curl http://localhost:8000/health
curl http://localhost:8000/docs
```

## File Structure Overview

| File | Purpose | Generated |
|------|---------|-----------|
| **Dockerfiles** | Container images | T046 |
| `backend/Dockerfile` | Chat API image | ✓ |
| `notification-service/Dockerfile` | Notification service image | ✓ |
| `recurring-task-service/Dockerfile` | Recurring task service image | ✓ |
| **Kubernetes Manifests** | Pod/service definitions | T047 |
| `k8s/manifests/chat-api-deployment.yaml` | Chat API deployment + PDB | ✓ |
| `k8s/manifests/chat-api-service.yaml` | Chat API service | ✓ |
| `k8s/manifests/notification-service-deployment.yaml` | Notification service + PDB | ✓ |
| `k8s/manifests/notification-service.yaml` | Notification service | ✓ |
| `k8s/manifests/recurring-task-service-deployment.yaml` | Recurring task service + PDB | ✓ |
| `k8s/manifests/recurring-task-service.yaml` | Recurring task service | ✓ |
| `k8s/manifests/configmap.yaml` | Environment configuration | ✓ |
| `k8s/manifests/secrets.yaml` | Sensitive data (⚠️ update values) | ✓ |
| `k8s/manifests/kustomization.yaml` | Manifest organization | ✓ |
| **Kafka Setup** | Event streaming platform | T048 |
| `k8s/kafka/kafka-cluster.yaml` | Strimzi Kafka cluster | ✓ |
| `k8s/kafka/kafka-topics.yaml` | Kafka topics (5 topics) | ✓ |
| **Dapr Components** | Microservice building blocks | T049 |
| `k8s/dapr/components.yaml` | PubSub, State, Secrets, Scheduler | ✓ |
| **Automation Scripts** | Deployment automation | T050 |
| `scripts/setup-minikube.sh` | Initialize cluster (200 lines) | ✓ |
| `scripts/deploy-minikube.sh` | Deploy services (100 lines) | ✓ |
| `scripts/test-minikube.sh` | Run test suite (80 lines) | ✓ |
| `scripts/cleanup-minikube.sh` | Cleanup resources (50 lines) | ✓ |

## Common Commands

```bash
# Deployment
./scripts/setup-minikube.sh                    # Initialize cluster (first time)
./scripts/deploy-minikube.sh                   # Deploy services
./scripts/test-minikube.sh [--all|--unit|...] # Run tests
./scripts/cleanup-minikube.sh                  # Delete resources

# Check Status
kubectl get pods -n todo-app                   # List pods
kubectl get svc -n todo-app                    # List services
kubectl get deployments -n todo-app            # List deployments
kubectl describe pod -n todo-app <pod-name>    # Pod details

# View Logs
kubectl logs -n todo-app -l app=chat-api       # Chat API logs
kubectl logs -n todo-app <pod-name> -f         # Follow logs
kubectl logs -n todo-app <pod-name> -c daprd   # Dapr sidecar logs

# Port Forwarding
kubectl port-forward -n todo-app svc/chat-api 8000:8000
kubectl port-forward -n todo-app svc/notification-service 8001:8001
kubectl port-forward -n todo-app svc/recurring-task-service 8002:8002

# Resource Management
kubectl scale deployment chat-api -n todo-app --replicas=3
kubectl rollout restart deployment/chat-api -n todo-app
kubectl edit deployment chat-api -n todo-app

# Cleanup
kubectl delete namespace todo-app              # Delete app namespace
./scripts/cleanup-minikube.sh --full           # Delete everything
```

## Service Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  Kubernetes Cluster (Minikube)               │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         todo-app Namespace (Phase 5)                 │  │
│  │                                                       │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │ Chat API Pod (2 replicas)                       │ │  │
│  │  ├─ FastAPI Container (port 8000)                  │ │  │
│  │  │  - Recurring tasks API                          │ │  │
│  │  │  - Reminders API                                │ │  │
│  │  │  - Tags API                                     │ │  │
│  │  │  - Search API                                   │ │  │
│  │  │  - Kafka publisher (events)                     │ │  │
│  │  └─ Dapr Sidecar (port 3500)                       │ │  │
│  │     - PubSub to Kafka                              │ │  │
│  │     - State store (PostgreSQL)                     │ │  │
│  │  └─ Service: chat-api (ClusterIP:8000)             │ │  │
│  │                                                     │ │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │ Notification Service Pod (2 replicas)          │ │  │
│  │  ├─ FastAPI Container (port 8001)                  │ │  │
│  │  │  - Dapr subscription endpoint                   │ │  │
│  │  │  - SendGrid email integration                   │ │  │
│  │  │  - Firebase push notifications                  │ │  │
│  │  │  - Idempotency tracking                         │ │  │
│  │  └─ Dapr Sidecar (port 3500)                       │ │  │
│  │     - Kafka reminder events consumer               │ │  │
│  │     - State store for deduplication                │ │  │
│  │  └─ Service: notification-service (ClusterIP:8001)│ │  │
│  │                                                     │ │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │ Recurring Task Service Pod (1 replica)         │ │  │
│  │  ├─ FastAPI Container (port 8002)                  │ │  │
│  │  │  - Dapr subscription endpoint                   │ │  │
│  │  │  - Task completion event handler                │ │  │
│  │  │  - Next occurrence generation                   │ │  │
│  │  │  - Idempotency tracking                         │ │  │
│  │  └─ Dapr Sidecar (port 3500)                       │ │  │
│  │     - Kafka task-events consumer                   │ │  │
│  │     - State store for deduplication                │ │  │
│  │  └─ Service: recurring-task-service (ClusterIP:8002)│ │ │
│  │                                                     │ │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │ ConfigMap & Secrets                             │ │  │
│  │  ├─ app-config: Environment variables              │ │  │
│  │  ├─ DATABASE_URL, KAFKA_BROKERS, etc.              │ │  │
│  │  └─ app-secrets: Sensitive data (⚠️ update)        │ │  │
│  │     └─ JWT_SECRET, API keys, etc.                  │ │  │
│  └─────────────────────────────────────────────────────┘ │  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              kafka Namespace                          │  │
│  │                                                       │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │ Kafka Pod (1 broker, 3 Zookeeper)              │ │  │
│  │  ├─ Strimzi Kafka Cluster                          │ │  │
│  │  ├─ 5 Topics:                                      │ │  │
│  │  │  - task-events (3 partitions)                   │ │  │
│  │  │  - reminders (3 partitions)                     │ │  │
│  │  │  - task-updates (3 partitions)                  │ │  │
│  │  │  - notifications (1 partition)                  │ │  │
│  │  │  - dlq (dead letter queue)                      │ │  │
│  │  └─ Service: kafka-bootstrap (ClusterIP:9092)      │ │  │
│  └─────────────────────────────────────────────────────┘ │  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           dapr-system Namespace                       │  │
│  │                                                       │  │
│  │  ├─ Dapr Operator                                    │  │
│  │  ├─ Dapr Sidecar Injector                            │  │
│  │  ├─ Dapr Placement Service                           │  │
│  │  └─ Dapr Dashboard                                   │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘

Event Flow:
  1. Chat API publishes task.created to Kafka (via Dapr)
  2. Notification Service subscribes to reminders topic
  3. Recurring Task Service subscribes to task-events topic
  4. On task completion: Recurring Task Service generates next occurrence
  5. All services share state via PostgreSQL state store
```

## Deployment Configuration

### Resources Allocation

| Component | CPU Request | CPU Limit | Memory Request | Memory Limit |
|-----------|------------|-----------|----------------|--------------|
| Chat API | 250m | 500m | 256Mi | 512Mi |
| Notification Service | 250m | 500m | 256Mi | 512Mi |
| Recurring Task Service | 250m | 500m | 256Mi | 512Mi |
| **Total per service** | **250m** | **500m** | **256Mi** | **512Mi** |

### Health Checks

All services have:
- **Readiness Probe**: HTTP GET `/health` (10s delay, 30s period)
- **Liveness Probe**: HTTP GET `/health` (30s delay, 30s period)

### Dapr Configuration

All services configured with:
- **App ID**: Service name (chat-api, notification-service, recurring-task-service)
- **App Port**: Service port (8000, 8001, 8002)
- **Sidecar Injection**: Enabled for todo-app namespace

### Event Topics

| Topic | Partitions | Consumers | Retention | Replication |
|-------|-----------|-----------|-----------|-------------|
| task-events | 3 | Recurring Task Service | 7 days | 1 |
| reminders | 3 | Notification Service | 7 days | 1 |
| task-updates | 3 | (dashboard/analytics) | 7 days | 1 |
| notifications | 1 | (audit trail) | 30 days | 1 |
| dlq | 1 | (dead letter queue) | 30 days | 1 |

## Troubleshooting Quick Reference

| Issue | Command | Solution |
|-------|---------|----------|
| Pod stuck in Pending | `kubectl describe pod <pod>` | Check node resources: `kubectl top nodes` |
| ImagePullBackOff | `kubectl logs <pod>` | Load image: `minikube image load <image>` |
| CrashLoopBackOff | `kubectl logs <pod> --previous` | Check logs for startup errors |
| Dapr sidecar missing | `kubectl get pod <pod> -o yaml` | Restart: `kubectl rollout restart deployment/<dep>` |
| Kafka not ready | `kubectl get kafka -n kafka` | Check Zookeeper: `kubectl logs -n kafka zookeeper-0` |
| Services not communicating | `kubectl exec <pod> -- nc -zv service:port` | Check DNS, network policies |
| Port forward fails | `lsof -i :8000` | Kill conflicting process: `kill -9 <pid>` |

## Performance Targets

| Metric | Target | Check |
|--------|--------|-------|
| API Response Time (p95) | < 200ms | `curl -w "@curl-format.txt"` |
| Task Creation Latency | < 500ms | Integration tests |
| Kafka Event Latency | < 1s | E2E tests |
| Memory per Pod | < 512Mi | `kubectl top pods` |
| CPU per Pod | < 500m | `kubectl top pods` |
| Uptime | 99.9% | Chaos tests |
| Search Latency | < 200ms | Load tests |

## Next Steps

1. **Start deployment**:
   ```bash
   ./scripts/setup-minikube.sh
   ./scripts/deploy-minikube.sh
   ```

2. **Verify services**:
   ```bash
   kubectl get pods -n todo-app
   kubectl port-forward -n todo-app svc/chat-api 8000:8000
   curl http://localhost:8000/health
   ```

3. **Run tests**:
   ```bash
   ./scripts/test-minikube.sh --all
   ```

4. **Monitor**:
   ```bash
   kubectl logs -n todo-app -l app=chat-api -f
   kubectl top pods -n todo-app
   ```

5. **Cleanup when done**:
   ```bash
   ./scripts/cleanup-minikube.sh
   ```

## Files Generated (T046-T054)

**Dockerfiles (T046)**:
- ✓ backend/Dockerfile
- ✓ notification-service/Dockerfile
- ✓ recurring-task-service/Dockerfile

**Kubernetes Manifests (T047)**:
- ✓ k8s/manifests/chat-api-deployment.yaml
- ✓ k8s/manifests/chat-api-service.yaml
- ✓ k8s/manifests/notification-service-deployment.yaml
- ✓ k8s/manifests/notification-service.yaml
- ✓ k8s/manifests/recurring-task-service-deployment.yaml
- ✓ k8s/manifests/recurring-task-service.yaml
- ✓ k8s/manifests/configmap.yaml
- ✓ k8s/manifests/secrets.yaml
- ✓ k8s/manifests/kustomization.yaml

**Kafka Setup (T048)**:
- ✓ k8s/kafka/kafka-cluster.yaml
- ✓ k8s/kafka/kafka-topics.yaml

**Dapr Components (T049)**:
- ✓ k8s/dapr/components.yaml

**Automation Scripts (T050)**:
- ✓ scripts/setup-minikube.sh
- ✓ scripts/deploy-minikube.sh
- ✓ scripts/test-minikube.sh
- ✓ scripts/cleanup-minikube.sh

**Documentation**:
- ✓ DEPLOYMENT_GUIDE.md (comprehensive)
- ✓ QUICK_DEPLOYMENT.md (this file)

---

**Phase 5 Kubernetes Deployment Complete**
**All T046-T054 deliverables generated and ready for immediate use**
