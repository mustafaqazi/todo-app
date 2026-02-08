# Phase 5 Kubernetes Deployment - Quick Start Guide

Get your todo-app Phase 5 running on Kubernetes in 5 minutes (or 30 with detailed setup).

## TL;DR - Super Quick (5 min)

Assuming you already have Minikube, kubectl, Helm, and Docker installed:

```bash
# 1. Start Minikube
minikube start --cpus=4 --memory=8192 --disk-size=40gb

# 2. Install Strimzi (for Kafka)
helm repo add strimzi https://strimzi.io/charts && \
helm install strimzi-operator strimzi/strimzi-kafka-operator -n kafka --create-namespace

# 3. Install Dapr (optional but recommended)
dapr init -k

# 4. Build Docker images
eval $(minikube docker-env)
docker build -f backend/Dockerfile -t todo-app-backend:latest .
docker build -f notification-service/Dockerfile -t todo-app-notification:latest .
docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-tasks:latest .

# 5. Deploy!
./scripts/setup-secrets.sh --interactive
./scripts/deploy.sh --minikube --watch

# 6. Access Chat API
minikube service chat-api -n todo-app
```

**Total Time**: ~5-10 minutes (after prerequisites)

---

## Full Setup (30 min)

### Step 1: Install Prerequisites (10 min)

**macOS**:
```bash
# Install Homebrew packages
brew install kubectl minikube helm docker

# Install Dapr CLI
curl -fsSL https://raw.githubusercontent.com/dapr/cli/master/install/install.sh | /bin/bash
```

**Windows**:
```powershell
# Using Chocolatey
choco install kubectl minikube helm docker-desktop dapr-cli

# Or download manually from official sites
```

**Linux**:
```bash
# Follow official installation guides:
# - kubectl: https://kubernetes.io/docs/tasks/tools/
# - Minikube: https://minikube.sigs.k8s.io/
# - Helm: https://helm.sh/docs/intro/install/
# - Docker: https://docs.docker.com/engine/install/
# - Dapr CLI: https://docs.dapr.io/getting-started/install-dapr-cli/
```

### Step 2: Start Minikube (2 min)

```bash
# Start with sufficient resources
minikube start --cpus=4 --memory=8192 --disk-size=40gb

# Verify
minikube status
```

### Step 3: Install Operators (5 min)

```bash
# Strimzi Kafka Operator (required for Kafka)
helm repo add strimzi https://strimzi.io/charts
helm repo update
helm install strimzi-operator strimzi/strimzi-kafka-operator \
  -n kafka --create-namespace --set watchAnyNamespace=true

# Dapr (optional but recommended)
dapr init -k

# Verify
kubectl get namespaces | grep -E "dapr|kafka"
kubectl get deployment -n kafka | grep strimzi
```

### Step 4: Build Docker Images (5 min)

```bash
# Use Minikube's Docker daemon
eval $(minikube docker-env)

# Build all images
docker build -f backend/Dockerfile -t todo-app-backend:latest .
docker build -f notification-service/Dockerfile -t todo-app-notification:latest .
docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-tasks:latest .

# Verify
docker images | grep todo-app
```

### Step 5: Create Secrets (2 min)

```bash
# Interactive mode (prompts for passwords)
./scripts/setup-secrets.sh --interactive

# Or from .env file
# cp .env.example .env && ./scripts/setup-secrets.sh --from-file .env

# Verify
kubectl get secret app-secrets -n todo-app
```

### Step 6: Deploy Manifests (5 min)

```bash
# Dry-run first
./scripts/deploy.sh --dry-run

# Deploy!
./scripts/deploy.sh --minikube --watch

# Expected output:
# - Namespaces created
# - PostgreSQL ready
# - Kafka cluster starting
# - Services deploying
# - All pods becoming ready
```

### Step 7: Verify Deployment (1 min)

```bash
# Check pods
kubectl get pods -n todo-app
# Expected: chat-api-xxx (2), notification-service-xxx (2), recurring-task-service-xxx (2)

# Check services
kubectl get svc -n todo-app
# Expected: chat-api (LoadBalancer), postgres (ClusterIP)

# Check Kafka
kubectl get kafka -n kafka
# Expected: kafka (Ready)

# Check Dapr components
kubectl get components -n todo-app
# Expected: postgres-state-store, kafka-pubsub, etc.
```

### Step 8: Access Chat API (1 min)

```bash
# Open in browser
minikube service chat-api -n todo-app

# OR get the URL
minikube service chat-api -n todo-app --url

# Test health endpoint
curl http://localhost:8000/health
# Expected: {"status": "healthy"}
```

---

## What's Running?

### Services

| Service | Port | Type | Purpose |
|---------|------|------|---------|
| Chat API | 8000 | FastAPI | Core todo app backend |
| Notification Service | 8001 | Consumer | Sends notifications |
| Recurring Task Service | 8002 | Consumer | Generates recurrence |
| PostgreSQL | 5432 | Database | Stores all data |
| Kafka | 9092 | Message Queue | Event streaming |

### Key Endpoints

```bash
# Chat API health
curl http://localhost:8000/health

# Chat API docs
curl http://localhost:8000/docs

# Check PostgreSQL
kubectl exec -it postgres-0 -n todo-app -- psql -U todo_user -d todo_db

# Check Kafka topics
kubectl exec -n kafka kafka-0 -- kafka-topics.sh --list --bootstrap-server localhost:9092

# Check Dapr components
kubectl get components -n todo-app
```

---

## Common Commands

### Monitor Deployment

```bash
# Watch pods in real-time
watch kubectl get pods -n todo-app

# Stream logs from Chat API
kubectl logs -n todo-app -l app=chat-api -f

# View all events
kubectl get events -n todo-app --sort-by='.lastTimestamp'

# Get pod details
kubectl describe pod chat-api-xxx -n todo-app

# Resource usage
kubectl top nodes
kubectl top pods -n todo-app
```

### Troubleshooting

```bash
# Pod not starting?
kubectl describe pod <pod-name> -n todo-app

# Check logs for errors
kubectl logs <pod-name> -n todo-app --tail=100

# Check initialization logs
kubectl logs <pod-name> -n todo-app -c wait-for-postgres

# Check readiness
kubectl get pod <pod-name> -n todo-app -o jsonpath='{.status.conditions}'
```

### Database Access

```bash
# Connect to PostgreSQL
kubectl exec -it postgres-0 -n todo-app -- \
  psql -U todo_user -d todo_db

# List tables
\dt

# Quit
\q

# Or run SQL directly
kubectl exec postgres-0 -n todo-app -- \
  psql -U todo_user -d todo_db -c "SELECT * FROM users;"
```

### Kafka Operations

```bash
# List topics
kubectl exec -n kafka kafka-0 -- \
  kafka-topics.sh --list --bootstrap-server localhost:9092

# Describe topic
kubectl exec -n kafka kafka-0 -- \
  kafka-topics.sh --describe --topic task-events --bootstrap-server localhost:9092

# Consume messages
kubectl exec -n kafka kafka-0 -- \
  kafka-console-consumer.sh --topic task-events \
  --bootstrap-server localhost:9092 \
  --from-beginning \
  --max-messages=10
```

### Port Forwarding

```bash
# Forward Chat API
kubectl port-forward -n todo-app svc/chat-api 8000:80

# Forward PostgreSQL
kubectl port-forward -n todo-app svc/postgres 5432:5432

# Forward Kafka
kubectl port-forward -n kafka svc/kafka-kafka-bootstrap 9092:9092
```

---

## Cleanup

### Remove Everything

```bash
# Interactive teardown (safe, prompts for confirmation)
./scripts/teardown.sh

# Force teardown (no confirmation)
./scripts/teardown.sh --force

# Keep data for later recovery
./scripts/teardown.sh --keep-data

# Manual cleanup
kubectl delete namespace todo-app kafka
```

---

## Deployment Architecture

```
                    ┌─────────────────────────────────┐
                    │      Kubernetes Cluster         │
                    │    (Minikube 4CPU, 8GB RAM)     │
                    └────────────────┬────────────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        │                            │                            │
    ┌───▼────────┐         ┌─────────▼──────────┐       ┌────────▼─────┐
    │ PostgreSQL │         │  Kafka Cluster     │       │ Todo Services│
    │ (50GB PVC) │         │  (Strimzi)         │       │   (Dapr)     │
    │ Namespace: │         │  Namespace: kafka  │       │ Namespace:   │
    │  todo-app  │         │                    │       │  todo-app    │
    └────────────┘         │  3 Topics:         │       └──────┬──────┘
                           │  ├─ task-events    │              │
                           │  ├─ reminders      │              │
                           │  └─ task-updates   │       ┌──────┴──────────────┐
                           │                    │       │                     │
                           └────────────────────┘   ┌───▼──────┐     ┌──────▼────┐
                                                    │ Chat API │     │ Services  │
                                                    │ (Port    │     │ (Dapr     │
                                                    │  8000)   │     │  Consumers)
                                                    │          │     │           │
                                                    │ 2x Pods  │     │ 2x each   │
                                                    │ (HPA)    │     │ (HPA)     │
                                                    └──────────┘     └───────────┘

Events Flow:
Chat API → Kafka Topics → Services (via Dapr pub/sub) → PostgreSQL
```

---

## File Structure

```
todo-app-Phase5/
├── k8s/
│   └── manifests/
│       ├── 00-namespace.yaml              # Namespace, RBAC, Network Policies
│       ├── 01-secrets.yaml               # Secret template
│       ├── 02-postgresql.yaml            # Database
│       ├── 03-kafka.yaml                 # Kafka cluster
│       ├── 04-configmap.yaml             # Configuration
│       ├── 05-chat-api-deployment.yaml   # Chat API
│       ├── 06-notification-service-deployment.yaml
│       ├── 07-recurring-task-service-deployment.yaml
│       ├── 08-dapr-components.yaml       # Dapr components
│       ├── 09-network-policy.yaml        # Network policies
│       ├── kustomization.yaml            # Manifest organization
│       └── PHASE5-DEPLOYMENT-GUIDE.md    # Detailed guide
├── scripts/
│   ├── deploy.sh                         # Main deployment script
│   ├── teardown.sh                       # Cleanup script
│   └── setup-secrets.sh                  # Secret management
├── backend/
│   ├── Dockerfile                        # FastAPI image
│   └── ...
├── notification-service/
│   ├── Dockerfile                        # Notification service image
│   └── ...
├── recurring-task-service/
│   ├── Dockerfile                        # Recurring task service image
│   └── ...
└── docs/
    ├── PHASE5-KUBERNETES-DEPLOYMENT.md   # Architecture overview
    ├── PHASE5-DEPLOYMENT-FILES.md        # File manifest
    └── QUICKSTART-PHASE5.md              # This file!
```

---

## Troubleshooting Quick Reference

| Issue | Check | Fix |
|-------|-------|-----|
| Pods not starting | `kubectl describe pod` | Check resource limits, node capacity |
| ImagePullBackOff | Docker images in Minikube | `eval $(minikube docker-env) && docker build ...` |
| CrashLoopBackOff | Pod logs | `kubectl logs <pod> -n todo-app` |
| PostgreSQL not ready | `kubectl logs postgres-0` | Check storage, permissions |
| Kafka not ready | Strimzi operator logs | Install Strimzi operator |
| Services can't connect | Network policies | Check NetworkPolicy resources |
| Dapr sidecar not injected | Dapr installation | `dapr init -k` |
| LoadBalancer pending | Minikube | Use `minikube service` instead |

---

## Performance Tips

### For Development
```bash
# Use --no-wait to skip readiness checks
./scripts/deploy.sh --minikube --no-wait

# Scale down for faster iteration
kubectl scale deployment chat-api --replicas=1 -n todo-app
```

### For Monitoring
```bash
# Watch pods in real-time
watch kubectl get pods -n todo-app

# Stream logs from all Chat API pods
kubectl logs -n todo-app -l app=chat-api -f
```

### For Debugging
```bash
# Get detailed pod info
kubectl describe pod <pod-name> -n todo-app

# Check all events
kubectl get events -n todo-app --sort-by='.lastTimestamp' | tail -20

# Get resource usage
kubectl top pods -n todo-app
```

---

## Next Steps

1. **Explore Manifests**: Read comments in `k8s/manifests/` for details
2. **Check Logs**: `kubectl logs -n todo-app -l app=chat-api -f`
3. **Test API**: `curl http://localhost:8000/health`
4. **Monitor Pods**: `watch kubectl get pods -n todo-app`
5. **Read Detailed Guide**: `k8s/PHASE5-DEPLOYMENT-GUIDE.md`

---

## Support

**Issues?**
1. Check pod logs: `kubectl logs -n todo-app <pod>`
2. Check events: `kubectl get events -n todo-app`
3. Review deployment guide: `k8s/PHASE5-DEPLOYMENT-GUIDE.md`
4. Check manifest comments for detailed explanations

**Documentation**:
- Quick Start (this file)
- Detailed Guide: `k8s/PHASE5-DEPLOYMENT-GUIDE.md`
- Architecture Overview: `PHASE5-KUBERNETES-DEPLOYMENT.md`
- File Manifest: `PHASE5-DELIVERY-FILES.md`

---

**Ready? Run: `./scripts/deploy.sh --minikube --watch`**

Phase 5 Kubernetes Deployment - Production-ready manifests and automation.
