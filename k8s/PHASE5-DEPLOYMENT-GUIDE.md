# Phase 5 Kubernetes Deployment Guide

Complete guide for deploying the todo-app Phase 5 to Kubernetes with Dapr, Kafka, and PostgreSQL.

## Overview

Phase 5 deployment includes:
- **3 Microservices**: Chat API, Notification Service, Recurring Task Service
- **Message Queue**: Apache Kafka (via Strimzi)
- **Database**: PostgreSQL
- **Runtime**: Dapr (sidecar pattern for event-driven architecture)
- **Observability**: Prometheus metrics, structured logging

## Prerequisites

### Required Tools
- Kubernetes cluster (Minikube, EKS, GKE, AKS, etc.)
- `kubectl` (v1.24+)
- `docker` (for building images)

### Optional Tools
- `helm` (for Strimzi installation)
- `dapr` CLI (for local testing)
- `minikube` (if using Minikube)

### Cluster Requirements

#### For Minikube
```bash
minikube start --cpus=4 --memory=8192 --disk-size=40gb
```

#### For Production
- At least 2 nodes
- 2+ CPU per node, 4GB+ memory per node
- Storage provisioner (for PersistentVolumes)

## Prerequisites Installation

### 1. Ensure Minikube is Running

```bash
# Start Minikube with sufficient resources
minikube start --cpus=4 --memory=8192 --disk-size=40gb

# Verify
minikube status
kubectl cluster-info
```

### 2. Install Strimzi Kafka Operator

Kafka requires Strimzi operator to manage KafkaCluster CRDs.

```bash
# Add Strimzi Helm repository
helm repo add strimzi https://strimzi.io/charts
helm repo update

# Install Strimzi operator (creates kafka namespace)
helm install strimzi-operator strimzi/strimzi-kafka-operator \
  --namespace kafka \
  --create-namespace \
  --set watchAnyNamespace=true

# Verify installation
kubectl get deployment -n kafka
```

### 3. Install Dapr (if using cluster-mode)

Dapr is optional but recommended for service-to-service communication and pub/sub.

```bash
# Initialize Dapr in cluster
dapr init -k

# Verify Dapr installation
kubectl get namespaces | grep dapr
kubectl get deployment -n dapr-system
```

## Deployment Steps

### Step 1: Build Docker Images

Build images for all three services. Use Minikube's docker daemon to avoid image pull delays.

```bash
# Configure shell to use Minikube's docker daemon
eval $(minikube docker-env)

# Build images
docker build -f backend/Dockerfile -t todo-app-backend:latest .
docker build -f notification-service/Dockerfile -t todo-app-notification:latest .
docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-tasks:latest .

# Verify images
docker images | grep todo-app
```

### Step 2: Create Kubernetes Secrets

Secrets must be created BEFORE deploying manifests that reference them.

```bash
# Interactive mode (prompts for passwords)
./scripts/setup-secrets.sh --interactive

# OR from environment variables
export DATABASE_PASSWORD="your-secure-password"
export SENDGRID_API_KEY="your-sendgrid-key"
./scripts/setup-secrets.sh --from-env

# OR from .env file
./scripts/setup-secrets.sh --from-file .env
```

**Important**: The `DATABASE_PASSWORD` is used for:
- PostgreSQL `todo_user` account
- Dapr state store connections

### Step 3: Deploy Kubernetes Manifests

Deploy all resources using Kustomize. Manifests are organized in deployment order.

```bash
# Dry-run first to verify
./scripts/deploy.sh --dry-run

# Deploy to Minikube
./scripts/deploy.sh --minikube

# OR deploy to any cluster
./scripts/deploy.sh --watch
```

**Deployment order** (handled automatically by script):
1. Namespace and RBAC
2. Secrets
3. PostgreSQL StatefulSet
4. Kafka cluster
5. ConfigMaps
6. Chat API, Notification Service, Recurring Task Service Deployments
7. Dapr Components
8. Network Policies

### Step 4: Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n todo-app -o wide

# Check services
kubectl get svc -n todo-app

# Check Kafka
kubectl get kafka -n kafka
kubectl get kafkatopic -n kafka

# Check Dapr components
kubectl get components -n todo-app
```

### Step 5: Access Chat API

**For Minikube**:
```bash
# Opens in browser
minikube service chat-api -n todo-app

# OR get the URL
minikube service chat-api -n todo-app --url
```

**For other clusters**:
```bash
# Get LoadBalancer IP
kubectl get svc chat-api -n todo-app

# Port-forward (if no LoadBalancer)
kubectl port-forward -n todo-app svc/chat-api 8000:80
```

## Manifest Files

### Core Infrastructure
- **00-namespace.yaml**: Namespaces, RBAC, Pod Security Policies, Network Policies
- **01-secrets.yaml**: Sensitive credentials (passwords, API keys)
- **02-postgresql.yaml**: PostgreSQL StatefulSet, PVC, initialization scripts

### Message Queue
- **03-kafka.yaml**: Kafka cluster, ZooKeeper, Kafka topics (via Strimzi)

### Configuration
- **04-configmap.yaml**: Non-sensitive environment variables

### Application Services
- **05-chat-api-deployment.yaml**: Chat API (FastAPI backend)
- **06-notification-service-deployment.yaml**: Notification Service (Dapr consumer)
- **07-recurring-task-service-deployment.yaml**: Recurring Task Service (Dapr consumer)

### Dapr & Security
- **08-dapr-components.yaml**: Dapr state store (PostgreSQL), pub/sub (Kafka), bindings
- **09-network-policy.yaml**: Zero-trust network policies

### Kustomization
- **kustomization.yaml**: Organize manifests, manage image versions, patch configurations

## Configuration

### Environment Variables (ConfigMap)

All non-sensitive configuration is in `04-configmap.yaml`:

```yaml
# Database
DB_HOST: "postgres"
DB_PORT: "5432"
DB_NAME: "todo_db"

# Kafka
KAFKA_BROKERS: "kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
KAFKA_TOPIC_TASK_EVENTS: "task-events"
KAFKA_TOPIC_REMINDERS: "reminders"
KAFKA_TOPIC_TASK_UPDATES: "task-updates"

# Dapr
DAPR_HOST: "localhost"
DAPR_PORT: "3500"
DAPR_STATE_STORE_NAME: "postgres-state-store"
DAPR_PUBSUB_NAME: "kafka-pubsub"
```

### Secrets (Kubernetes Secret)

Sensitive data is stored as Kubernetes Secret `app-secrets`:

```yaml
DATABASE_PASSWORD          # PostgreSQL password
DAPR_STATE_STORE_PASSWORD  # Dapr state store password
SENDGRID_API_KEY          # SendGrid email API key
FIREBASE_SERVICE_ACCOUNT  # Firebase push notifications
JWT_SECRET_KEY            # JWT signing key
COHERE_API_KEY            # Cohere AI API key
```

### Dapr Components

Dapr components connect services to external systems:

**State Store**: PostgreSQL
- Stores distributed state for all services
- Scope: `todo-app` namespace

**Pub/Sub**: Kafka
- Event streaming for task events, reminders, updates
- Topics: task-events, reminders, task-updates

**Binding**: SendGrid (optional)
- Used by Notification Service for email
- Requires `SENDGRID_API_KEY` secret

## Monitoring & Troubleshooting

### Check Pod Status

```bash
# All pods in todo-app namespace
kubectl get pods -n todo-app

# Specific pod details
kubectl describe pod chat-api-xxx -n todo-app

# Pod logs
kubectl logs -n todo-app -l app=chat-api
kubectl logs -n todo-app -l app=postgres
kubectl logs -n kafka -l app.kubernetes.io/name=kafka
```

### Test Chat API Health

```bash
# Minikube
minikube service chat-api -n todo-app
curl http://<minikube-ip>:30xxx/health

# Port-forward
kubectl port-forward -n todo-app svc/chat-api 8000:80
curl http://localhost:8000/health
```

### Check Kafka Topics

```bash
# List topics
kubectl exec -n kafka kafka-0 -- kafka-topics.sh --list --bootstrap-server localhost:9092

# Describe topic
kubectl exec -n kafka kafka-0 -- kafka-topics.sh --describe --topic task-events --bootstrap-server localhost:9092
```

### Check PostgreSQL

```bash
# Connect to PostgreSQL pod
kubectl exec -it postgres-0 -n todo-app -- psql -U todo_user -d todo_db

# List tables
\dt

# Exit
\q
```

### View Dapr Component Status

```bash
# List components
kubectl get components -n todo-app

# Describe component
kubectl describe component postgres-state-store -n todo-app
```

### Common Issues

#### Issue: Pods not starting ("Pending" state)
```bash
# Check resource availability
kubectl describe node

# Check events
kubectl get events -n todo-app --sort-by='.lastTimestamp'
```

#### Issue: "ImagePullBackOff"
```bash
# For Minikube, ensure images are built in Minikube's docker
eval $(minikube docker-env)
docker build -f backend/Dockerfile -t todo-app-backend:latest .
```

#### Issue: Dapr sidecar not injected
```bash
# Verify Dapr is installed
kubectl get namespaces | grep dapr

# Check Dapr sidecar injector webhook
kubectl get mutatingwebhookconfigurations | grep dapr
```

#### Issue: Kafka topics not created
```bash
# Verify Strimzi operator is running
kubectl get deployment -n kafka

# Check Kafka cluster status
kubectl describe kafka kafka -n kafka

# Check KafkaTopic status
kubectl describe kafkatopic task-events -n kafka
```

## Cleanup

### Remove All Resources

```bash
# Interactive teardown (with confirmation)
./scripts/teardown.sh

# Force teardown without confirmation
./scripts/teardown.sh --force

# Keep data (for later recovery)
./scripts/teardown.sh --keep-data
```

### Manual Cleanup

```bash
# Delete namespaces (cascades to all resources)
kubectl delete namespace todo-app kafka

# Delete Helm releases (if using Helm)
helm uninstall strimzi-operator -n kafka
dapr uninstall -k  # Dapr
```

## Production Considerations

### High Availability

**Current Configuration** (suitable for development/testing):
- Chat API: 2 replicas (rolling updates)
- Notification Service: 2 replicas
- Recurring Task Service: 2 replicas
- PostgreSQL: 1 replica (single node)
- Kafka: 1 broker + 1 ZooKeeper

**For Production**:
- Chat API: 3+ replicas with HPA
- Services: 3+ replicas with HPA
- PostgreSQL: Use managed database (RDS, Cloud SQL, etc.)
- Kafka: 3+ brokers, persistent storage, TLS, SASL auth

### Security

- Enable TLS/mTLS for all communication
- Use SASL authentication for Kafka
- Implement network policies (already included)
- Use Kubernetes secrets for sensitive data
- Enable pod security standards
- Implement RBAC (already included)

### Observability

```bash
# Install Prometheus (optional)
helm install prometheus prometheus-community/kube-prometheus-stack

# Access metrics
kubectl port-forward -n default svc/prometheus-kube-prometheus-prometheus 9090:9090
```

### Backup & Recovery

```bash
# Backup PostgreSQL data
kubectl exec postgres-0 -n todo-app -- pg_dump -U todo_user todo_db > backup.sql

# Restore from backup
kubectl exec -i postgres-0 -n todo-app -- psql -U todo_user todo_db < backup.sql
```

## Additional Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Dapr Documentation](https://docs.dapr.io/)
- [Strimzi Kafka Documentation](https://strimzi.io/docs/)
- [kubectl Cheat Sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/)

## Support

For issues or questions:
1. Check logs: `kubectl logs -n todo-app <pod-name>`
2. Describe resources: `kubectl describe pod <pod-name> -n todo-app`
3. Check events: `kubectl get events -n todo-app --sort-by='.lastTimestamp'`
4. Review manifests in `k8s/manifests/`
