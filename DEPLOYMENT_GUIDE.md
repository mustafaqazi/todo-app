# Phase 5: Kubernetes Deployment Guide

## Overview

This guide provides instructions for deploying the Phase 5 Todo App with advanced features (recurring tasks, reminders, priority, tags, and search) to Minikube locally.

The deployment includes:
- **Chat API**: FastAPI backend with Phase 5 features
- **Notification Service**: Dapr consumer for email and push notifications
- **Recurring Task Service**: Dapr consumer for managing recurring task instances
- **Kafka**: Event streaming via Strimzi operator
- **Dapr**: Service-to-service communication and state management
- **PostgreSQL**: Database (optional, for local development)

## Prerequisites

### Software Requirements

- **Minikube**: v1.30+
- **kubectl**: v1.27+
- **Docker**: v20.10+
- **Dapr CLI**: v1.12+
- **Python**: 3.11+
- **Git**: For cloning the repository

### System Requirements

- **CPU**: 4 cores minimum (Minikube uses 4 CPUs)
- **RAM**: 6 GB minimum (Minikube uses 6 GB)
- **Disk**: 50 GB free space

### Installation Commands

```bash
# macOS (using Homebrew)
brew install minikube kubectl docker dapr

# Ubuntu/Debian
sudo apt-get install -y minikube kubectl docker.io
curl -s https://raw.githubusercontent.com/dapr/cli/master/install/install.sh | bash

# Windows (using Chocolatey)
choco install minikube kubernetes-cli docker dapr
```

## Directory Structure

```
todo-app-Phase5/
├── backend/
│   ├── Dockerfile              # Chat API (T046)
│   ├── main.py
│   ├── requirements.txt
│   └── ...
├── notification-service/
│   ├── Dockerfile              # Notification Service (T046)
│   ├── requirements.txt
│   └── main.py
├── recurring-task-service/
│   ├── Dockerfile              # Recurring Task Service (T046)
│   ├── requirements.txt
│   └── main.py
├── k8s/
│   ├── manifests/              # Kubernetes manifests (T047)
│   │   ├── chat-api-deployment.yaml
│   │   ├── chat-api-service.yaml
│   │   ├── notification-service-deployment.yaml
│   │   ├── notification-service.yaml
│   │   ├── recurring-task-service-deployment.yaml
│   │   ├── recurring-task-service.yaml
│   │   ├── configmap.yaml
│   │   ├── secrets.yaml
│   │   └── kustomization.yaml
│   ├── kafka/                  # Kafka setup (T048)
│   │   ├── kafka-cluster.yaml
│   │   └── kafka-topics.yaml
│   └── dapr/                   # Dapr components (T049)
│       └── components.yaml
├── scripts/
│   ├── setup-minikube.sh       # Initialize Minikube (T050)
│   ├── deploy-minikube.sh      # Deploy services (T050)
│   ├── test-minikube.sh        # Run tests (T050)
│   └── cleanup-minikube.sh     # Clean up (T050)
└── tests/
    ├── unit/
    ├── integration/
    └── e2e/
```

## Quick Start (5 minutes)

### 1. Clone and Navigate

```bash
cd todo-app-Phase5
```

### 2. Initialize Minikube

```bash
./scripts/setup-minikube.sh
```

This script will:
- Start Minikube cluster (4 CPUs, 6 GB RAM)
- Enable Kubernetes addons (ingress, dashboard, metrics-server)
- Install Dapr runtime
- Install Strimzi Kafka operator
- Create Kafka cluster and topics
- Create application namespace and service accounts
- Deploy ConfigMaps and Secrets

**Time**: ~10-15 minutes

### 3. Build and Deploy Services

```bash
./scripts/deploy-minikube.sh
```

This script will:
- Build Docker images for all three services
- Load images into Minikube
- Deploy ConfigMaps and Secrets
- Deploy Chat API (2 replicas)
- Deploy Notification Service (2 replicas)
- Deploy Recurring Task Service (1 replica)
- Verify all deployments are ready

**Time**: ~3-5 minutes

### 4. Verify Deployment

```bash
# Check pod status
kubectl get pods -n todo-app

# Check services
kubectl get svc -n todo-app

# Check Dapr sidecars
kubectl get pods -n todo-app -o jsonpath='{.items[*].metadata.name}' | \
  xargs -I {} kubectl logs {} -n todo-app -c daprd --tail=5
```

### 5. Run Tests

```bash
./scripts/test-minikube.sh --all
```

Or run specific test suites:
```bash
./scripts/test-minikube.sh --unit
./scripts/test-minikube.sh --integration
./scripts/test-minikube.sh --e2e
./scripts/test-minikube.sh --load
```

**Time**: ~15-30 minutes

### 6. Cleanup

```bash
# Delete resources, keep Minikube running
./scripts/cleanup-minikube.sh

# Delete everything including Minikube
./scripts/cleanup-minikube.sh --full
```

## Detailed Deployment Steps

### Step 1: Prerequisites Verification

Before running scripts, verify all prerequisites are installed:

```bash
# Verify Minikube
minikube version

# Verify kubectl
kubectl version --client

# Verify Docker
docker version

# Verify Dapr CLI
dapr --version
```

### Step 2: Environment Configuration

Configure environment variables (optional, defaults provided):

```bash
# Set Minikube profile name
export MINIKUBE_PROFILE="minikube"

# Set resource allocation
export MINIKUBE_MEMORY="6144"  # MB
export MINIKUBE_CPUS="4"

# Set Kubernetes version
export KUBECONFIG=$(minikube -p $MINIKUBE_PROFILE config view --format='{{.Clusters[0].Cluster.server}}')
```

### Step 3: Secret Configuration

**IMPORTANT**: The deployment scripts use placeholder values for secrets. Before production use, update them:

```bash
# 1. Edit k8s/manifests/secrets.yaml
# 2. Replace all BASE64_PLACEHOLDER_* values with actual base64-encoded secrets

# To encode a secret:
echo -n "your-secret-value" | base64

# Then update the manifest:
kubectl patch secret app-secrets -n todo-app --type merge \
  -p '{"data":{"JWT_SECRET":"'$(echo -n 'your-jwt-secret' | base64)'"}}'
```

### Step 4: Database Configuration

PostgreSQL is optional for local development. To enable it:

1. Create `k8s/manifests/postgres-deployment.yaml`:
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: postgres
     namespace: todo-app
   spec:
     replicas: 1
     selector:
       matchLabels:
         app: postgres
     template:
       metadata:
         labels:
           app: postgres
       spec:
         containers:
         - name: postgres
           image: postgres:15-alpine
           env:
           - name: POSTGRES_USER
             value: "todo_user"
           - name: POSTGRES_PASSWORD
             valueFrom:
               secretKeyRef:
                 name: app-secrets
                 key: DATABASE_PASSWORD
           - name: POSTGRES_DB
             value: "todo_db"
           ports:
           - containerPort: 5432
           volumeMounts:
           - name: storage
             mountPath: /var/lib/postgresql/data
         volumes:
         - name: storage
           emptyDir: {}
   ```

2. Deploy:
   ```bash
   kubectl apply -f k8s/manifests/postgres-deployment.yaml
   ```

### Step 5: Container Image Management

#### Option A: Build and Load into Minikube (Recommended for Development)

```bash
# Build images
docker build -f backend/Dockerfile -t todo-app-backend:latest .
docker build -f notification-service/Dockerfile -t todo-app-notification-service:latest .
docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-task-service:latest .

# Load into Minikube
minikube image load todo-app-backend:latest -p minikube
minikube image load todo-app-notification-service:latest -p minikube
minikube image load todo-app-recurring-task-service:latest -p minikube
```

#### Option B: Push to Registry (For Production)

```bash
# Tag images with registry
docker tag todo-app-backend:latest myregistry.azurecr.io/todo-app-backend:1.0.0
docker tag todo-app-notification-service:latest myregistry.azurecr.io/todo-app-notification-service:1.0.0
docker tag todo-app-recurring-task-service:latest myregistry.azurecr.io/todo-app-recurring-task-service:1.0.0

# Push to registry
docker push myregistry.azurecr.io/todo-app-backend:1.0.0
docker push myregistry.azurecr.io/todo-app-notification-service:1.0.0
docker push myregistry.azurecr.io/todo-app-recurring-task-service:1.0.0

# Update image references in manifests
kubectl set image deployment/chat-api chat-api=myregistry.azurecr.io/todo-app-backend:1.0.0 -n todo-app
```

## Accessing Services

### Port Forwarding

```bash
# Chat API
kubectl port-forward -n todo-app svc/chat-api 8000:8000

# Notification Service
kubectl port-forward -n todo-app svc/notification-service 8001:8001

# Recurring Task Service
kubectl port-forward -n todo-app svc/recurring-task-service 8002:8002

# Access in browser/curl:
curl http://localhost:8000/health
curl http://localhost:8000/docs  # Swagger UI
```

### Service DNS (In-cluster)

Services are accessible via DNS within the cluster:
```bash
# From inside a pod
curl http://chat-api.todo-app.svc.cluster.local:8000
curl http://notification-service.todo-app.svc.cluster.local:8001
curl http://recurring-task-service.todo-app.svc.cluster.local:8002
```

### Kubernetes Dashboard

```bash
minikube dashboard -p minikube
```

Opens browser to Kubernetes dashboard showing all resources.

## Monitoring and Troubleshooting

### View Logs

```bash
# View logs for a specific pod
kubectl logs -n todo-app <pod-name>

# View logs for all pods with label app=chat-api
kubectl logs -n todo-app -l app=chat-api

# Follow logs in real-time
kubectl logs -n todo-app <pod-name> -f

# View Dapr sidecar logs
kubectl logs -n todo-app <pod-name> -c daprd
```

### Check Pod Status

```bash
# List all pods
kubectl get pods -n todo-app

# Describe pod (shows events, conditions, etc.)
kubectl describe pod -n todo-app <pod-name>

# Check pod resource usage
kubectl top pods -n todo-app

# Watch pod status in real-time
kubectl get pods -n todo-app -w
```

### Common Issues

#### Pods stuck in Pending state

```bash
# Check cluster resources
kubectl top nodes
kubectl describe nodes

# Check for node pressures
kubectl get nodes -o custom-columns=NAME:.metadata.name,CPU%:.status.allocatable.cpu,MEM%:.status.allocatable.memory
```

#### ImagePullBackOff errors

```bash
# Verify images are loaded in Minikube
minikube image ls -p minikube | grep todo-app

# Load image if missing
minikube image load todo-app-backend:latest -p minikube
```

#### CrashLoopBackOff

```bash
# Check pod logs
kubectl logs -n todo-app <pod-name> --previous

# Describe pod for termination reason
kubectl describe pod -n todo-app <pod-name>

# Check resource limits
kubectl get pod -n todo-app <pod-name> -o yaml | grep -A 10 "resources:"
```

#### Dapr sidecar not injected

```bash
# Verify Dapr injection is enabled
kubectl get namespace todo-app -o yaml | grep dapr

# Check Dapr operator status
kubectl get pods -n dapr-system

# Manually trigger re-deployment
kubectl rollout restart deployment/chat-api -n todo-app
```

#### Kafka connection issues

```bash
# Check Kafka cluster status
kubectl get kafka -n kafka

# Check Kafka broker pods
kubectl get pods -n kafka

# View Kafka logs
kubectl logs -n kafka kafka-0

# Check topic creation
kubectl get kafkatopics -n kafka
```

### Resource Monitoring

```bash
# Real-time cluster metrics
kubectl top nodes
kubectl top pods -n todo-app

# Describe pod resource allocation
kubectl describe pod -n todo-app <pod-name> | grep -A 5 "Limits\|Requests"

# Check namespace resource quotas (if configured)
kubectl describe resourcequota -n todo-app
```

## Testing

### Unit Tests

```bash
pytest tests/unit/ -v
```

### Integration Tests

```bash
# Start port-forward in background
kubectl port-forward -n todo-app svc/chat-api 8000:8000 &
PORTFWD_PID=$!

# Run tests
pytest tests/integration/ -v

# Stop port-forward
kill $PORTFWD_PID
```

### End-to-End Tests

```bash
# Start port-forward in background
kubectl port-forward -n todo-app svc/chat-api 8000:8000 &
PORTFWD_PID=$!

# Run tests
pytest tests/e2e/ -v

# Stop port-forward
kill $PORTFWD_PID
```

### Load Testing with k6

```bash
# Install k6
npm install -g k6

# Run load test
k6 run tests/load/test_load.k6.js --duration 60s --vus 10

# Run with custom settings
k6 run tests/load/test_load.k6.js \
  --duration 120s \
  --vus 50 \
  --ramp-up 30s
```

## Scaling and Configuration

### Scale Replicas

```bash
# Scale Chat API to 3 replicas
kubectl scale deployment chat-api -n todo-app --replicas=3

# Scale Notification Service to 5 replicas
kubectl scale deployment notification-service -n todo-app --replicas=5

# View scaled deployments
kubectl get deployments -n todo-app
```

### Update Configuration

```bash
# Edit ConfigMap
kubectl edit configmap app-config -n todo-app

# Update environment variable
kubectl set env deployment/chat-api LOG_LEVEL=DEBUG -n todo-app

# Patch deployment
kubectl patch deployment chat-api -n todo-app \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"chat-api","env":[{"name":"DEBUG","value":"true"}]}]}}}}'
```

### Restart Services

```bash
# Restart all deployments
kubectl rollout restart deployment -n todo-app

# Restart specific deployment
kubectl rollout restart deployment/chat-api -n todo-app

# Verify rollout status
kubectl rollout status deployment/chat-api -n todo-app
```

## Production Considerations

### Security Hardening

1. **Use Sealed Secrets** for sensitive data:
   ```bash
   kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.18.0/controller.yaml
   ```

2. **Enable Network Policies**:
   ```bash
   kubectl apply -f k8s/network-policies.yaml  # Create this file
   ```

3. **Use Pod Security Policies**:
   ```bash
   kubectl apply -f k8s/pod-security-policies.yaml  # Create this file
   ```

### High Availability

1. **Increase replicas**:
   ```yaml
   replicas: 3  # From manifests
   ```

2. **Add pod anti-affinity**:
   ```yaml
   affinity:
     podAntiAffinity:
       requiredDuringSchedulingIgnoredDuringExecution:
       - labelSelector:
           matchExpressions:
           - key: app
             operator: In
             values:
             - chat-api
         topologyKey: kubernetes.io/hostname
   ```

3. **Configure PDB (Pod Disruption Budget)**:
   Already configured in manifests for chat-api, notification-service, and recurring-task-service.

### Monitoring and Observability

1. **Install Prometheus**:
   ```bash
   helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
   helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring
   ```

2. **Install Grafana** (for dashboards):
   ```bash
   helm repo add grafana https://grafana.github.io/helm-charts
   helm install grafana grafana/grafana -n monitoring
   ```

3. **Install Jaeger** (for tracing):
   ```bash
   kubectl apply -f https://github.com/jaegertracing/jaeger-kubernetes/blob/master/jaeger-all-in-one/jaeger-all-in-one-template.yml
   ```

## Cleanup

### Delete All Resources

```bash
# Keep Minikube running
./scripts/cleanup-minikube.sh

# Delete everything including Minikube
./scripts/cleanup-minikube.sh --full
```

### Selective Cleanup

```bash
# Delete only application namespace
kubectl delete namespace todo-app

# Delete only Kafka resources
kubectl delete kafkatopics --all -n kafka
kubectl delete kafka --all -n kafka

# Delete only Dapr resources
dapr uninstall -k
```

## Additional Resources

- **Kubernetes Documentation**: https://kubernetes.io/docs/
- **Dapr Documentation**: https://dapr.io/
- **Strimzi Kafka**: https://strimzi.io/
- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **Minikube Documentation**: https://minikube.sigs.k8s.io/docs/

## Support

For issues or questions:

1. Check logs: `kubectl logs -n todo-app <pod-name>`
2. Review manifests: `kubectl describe pod -n todo-app <pod-name>`
3. Check resources: `kubectl top pods -n todo-app`
4. Review troubleshooting section in this guide

---

**Generated**: Phase 5 Implementation (T046-T054)
**Last Updated**: 2025-02-05
