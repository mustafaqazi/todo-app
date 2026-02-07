# Phase V Minikube Local Development Deployment Specification

**One-line summary**: Complete local Kubernetes cluster setup using Minikube with Dapr, Strimzi Kafka, PostgreSQL, Prometheus, and Grafana for Phase V development and testing.

---

## TABLE OF CONTENTS

1. Prerequisites & System Requirements
2. Cluster Initialization
3. Dapr Installation & Configuration
4. Kafka Setup (Strimzi)
5. PostgreSQL Setup
6. Prometheus & Grafana Monitoring
7. Application Deployment
8. Verification & Health Checks
9. Common Issues & Troubleshooting
10. Development Workflow
11. Cleanup & Teardown

---

## 1. PREREQUISITES & SYSTEM REQUIREMENTS

### 1.1 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU Cores | 4 | 6-8 |
| RAM | 8 GB | 16 GB |
| Disk Space | 30 GB | 50 GB |
| Network | 1 Gbps | 1 Gbps |
| OS | Linux/macOS/Windows | Any (Docker Desktop required) |

### 1.2 Software Prerequisites

```bash
# Minikube v1.33+ (Latest)
minikube version

# Kubernetes 1.28+
kubectl version --client

# Docker (for image building)
docker version

# Helm 3.x+ (for package management)
helm version

# Optional: kubectx for easy context switching
# Optional: k9s for cluster management UI
```

### 1.3 Installation Commands

```bash
# macOS
brew install minikube kubectl helm docker

# Ubuntu/Debian
curl -LO https://dl.k8s.io/release/stable.txt
curl -LO https://github.com/kubernetes/minikube/releases/latest/download/minikube-linux-amd64

# Windows
# Use Windows Subsystem for Linux (WSL2) or Hyper-V

# Verify installations
minikube version
kubectl version --client
helm version
```

---

## 2. CLUSTER INITIALIZATION

### 2.1 Start Minikube Cluster

```bash
# Create cluster with sufficient resources for Phase V
minikube start \
  --cpus=4 \
  --memory=8192 \
  --disk-size=30g \
  --driver=docker \
  --kubernetes-version=v1.28.0 \
  --addons=ingress,metrics-server \
  --profile=phase5

# Verify cluster is running
minikube status
kubectl cluster-info
kubectl get nodes

# Output should show:
# NAME       STATUS   ROLES                  AGE   VERSION
# minikube   Ready    control-plane,master   2m    v1.28.0
```

### 2.2 Configure Context

```bash
# Set current context to Minikube
kubectl config use-context minikube

# Verify context
kubectl config current-context

# Optional: Create alias
alias k=kubectl
```

### 2.3 Enable Required Add-ons

```bash
# Ingress controller (for external access)
minikube addons enable ingress

# Metrics server (for resource monitoring)
minikube addons enable metrics-server

# Docker registry (for local image caching)
minikube addons enable registry

# List all add-ons
minikube addons list
```

### 2.4 Configure Docker Access

To build images and push to Minikube:

```bash
# Point Docker to Minikube's Docker daemon
eval $(minikube docker-env)

# Build image directly in Minikube (no push needed)
docker build -f docker/backend.Dockerfile -t todo-app/chat-api:latest .

# Verify image is available in Minikube
kubectl get images
minikube image ls
```

---

## 3. DAPR INSTALLATION & CONFIGURATION

### 3.1 Install Dapr

```bash
# Initialize Dapr on Kubernetes cluster
dapr init -k --wait

# Verify Dapr installation
kubectl get pods -n dapr-system
kubectl get crds | grep dapr

# Output should show:
# NAME                   READY   STATUS    RESTARTS   AGE
# dapr-operator-...      1/1     Running   0          2m
# dapr-sidecar-...       1/1     Running   0          2m
# dapr-placement-...     1/1     Running   0          2m
```

### 3.2 Create Namespace & Label for Dapr

```bash
# Create todo-phase5 namespace
kubectl create namespace todo-phase5

# Label namespace for Dapr sidecar injection
kubectl label namespace todo-phase5 dapr.io/enabled=true

# Verify label
kubectl get namespace todo-phase5 --show-labels
```

### 3.3 Deploy Dapr Components

Create and deploy Dapr components for pub/sub, state store, and scheduler:

```bash
# Create directory for component manifests
mkdir -p k8s/dapr-components

# Create PubSub component (Kafka)
cat > k8s/dapr-components/pubsub-kafka.yaml <<'EOF'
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
      value: "kafka-broker-0.kafka-broker-headless:9092"
    - name: consumerGroup
      value: "chat-api-dev"
    - name: clientID
      value: "chat-api"
    - name: initialOffset
      value: "newest"

scopes:
  - chat-api
  - notification-service
EOF

# Create State Store component (PostgreSQL)
cat > k8s/dapr-components/statestore-postgres.yaml <<'EOF'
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

scopes:
  - chat-api
EOF

# Create Secrets component (Kubernetes Secrets)
cat > k8s/dapr-components/secrets-kubernetes.yaml <<'EOF'
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: todo-phase5
spec:
  type: secretmanager.kubernetes
  version: v1

scopes:
  - chat-api
EOF

# Apply components
kubectl apply -f k8s/dapr-components/
kubectl get components -n todo-phase5
```

---

## 4. KAFKA SETUP (STRIMZI)

### 4.1 Install Strimzi Operator

```bash
# Create kafka namespace
kubectl create namespace kafka

# Add Strimzi Helm repository
helm repo add strimzi https://strimzi.io/charts
helm repo update

# Install Strimzi Operator
helm install strimzi-operator strimzi/strimzi-kafka-operator \
  --namespace kafka \
  --version 0.40.0 \
  --wait

# Verify operator is running
kubectl get pods -n kafka | grep operator
```

### 4.2 Deploy Kafka Cluster

```bash
# Create Kafka cluster manifest (minimal, 1 broker for local dev)
cat > k8s/kafka/kafka-cluster.yaml <<'EOF'
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: todo-kafka
  namespace: kafka
spec:
  kafka:
    version: 3.7.0
    replicas: 1
    resources:
      requests:
        memory: 512Mi
        cpu: 250m
      limits:
        memory: 1Gi
        cpu: 500m
    storage:
      type: ephemeral
    config:
      auto.create.topics.enable: false
      log.retention.hours: 168
      num.partitions: 3
      default.replication.factor: 1
      min.insync.replicas: 1

  zookeeper:
    replicas: 1
    resources:
      requests:
        memory: 256Mi
        cpu: 100m
      limits:
        memory: 512Mi
        cpu: 200m
    storage:
      type: ephemeral

  entityOperator:
    topicOperator: {}
    userOperator: {}
EOF

# Apply Kafka cluster
kubectl apply -f k8s/kafka/kafka-cluster.yaml

# Wait for Kafka broker to be ready
kubectl wait kafka/todo-kafka --for=condition=Ready -n kafka --timeout=300s
kubectl get pods -n kafka | grep todo-kafka
```

### 4.3 Create Kafka Topics

```bash
# Create topics manifest
cat > k8s/kafka/kafka-topics.yaml <<'EOF'
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-events
  namespace: kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000
    min.insync.replicas: 1
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: reminders
  namespace: kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 259200000
    min.insync.replicas: 1
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-updates
  namespace: kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 86400000
    min.insync.replicas: 1
EOF

# Apply topics
kubectl apply -f k8s/kafka/kafka-topics.yaml

# Verify topics created
kubectl get kafkatopic -n kafka
```

### 4.4 Verify Kafka Cluster

```bash
# Check broker logs
kubectl logs -f pod/todo-kafka-kafka-0 -n kafka --container kafka

# Access Kafka CLI tools (from pod)
kubectl exec -it pod/todo-kafka-kafka-0 -n kafka -- bash

# Inside pod:
bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic task-events
```

---

## 5. POSTGRESQL SETUP

### 5.1 Deploy PostgreSQL (Local)

For development, use a simple PostgreSQL pod with PersistentVolumeClaim:

```bash
# Create PostgreSQL Secret for credentials
kubectl create secret generic postgres-credentials \
  -n todo-phase5 \
  --from-literal=password=postgres123 \
  --from-literal=connection-string='postgresql://postgres:postgres123@postgres-service:5432/tododb'

# Create PostgreSQL deployment and service manifest
cat > k8s/postgres/postgres.yaml <<'EOF'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
  namespace: todo-phase5
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: todo-phase5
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
        image: postgres:15
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: password
        - name: POSTGRES_DB
          value: tododb
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        resources:
          requests:
            memory: 256Mi
            cpu: 100m
          limits:
            memory: 512Mi
            cpu: 500m
      volumes:
      - name: postgres-storage
        persistentVolumeClaim:
          claimName: postgres-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-service
  namespace: todo-phase5
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
  type: ClusterIP
EOF

# Apply PostgreSQL
kubectl apply -f k8s/postgres/postgres.yaml
kubectl get pods -n todo-phase5 -l app=postgres
```

### 5.2 Initialize Database Schema

```bash
# Connect to PostgreSQL pod
kubectl exec -it pod/postgres-<hash> -n todo-phase5 -- bash

# Inside pod, connect to database
psql -U postgres -d tododb

# Copy and run migration from specs/features/phase-v-advanced-features.spec.md
# (Section 6.1: Complete SQL Migration Script)

# Or, run migration from file:
kubectl exec -it pod/postgres-<hash> -n todo-phase5 -- psql -U postgres -d tododb < migration.sql
```

---

## 6. PROMETHEUS & GRAFANA MONITORING

### 6.1 Install Prometheus

```bash
# Add Prometheus Helm repository
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set prometheus.prometheusSpec.retention=24h \
  --set grafana.adminPassword=admin \
  --wait

# Verify Prometheus is running
kubectl get pods -n monitoring | grep prometheus
```

### 6.2 Configure Prometheus Scraping

```bash
# Create ServiceMonitor for Chat API (Prometheus scrapes metrics)
cat > k8s/monitoring/servicemonitor-chat-api.yaml <<'EOF'
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: chat-api-monitor
  namespace: todo-phase5
spec:
  selector:
    matchLabels:
      app: chat-api
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
EOF

kubectl apply -f k8s/monitoring/servicemonitor-chat-api.yaml
```

### 6.3 Install Grafana

```bash
# Grafana already installed with Prometheus stack above
# Access Grafana dashboard

# Port forward Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80 &

# Open browser: http://localhost:3000
# Login: admin / admin (default)
# Add Prometheus data source: http://prometheus:9090
```

### 6.4 Create Grafana Dashboards

```bash
# Import pre-built dashboards or create custom
# Dashboard IDs to import:
# - 6417: Kubernetes Cluster Monitoring
# - 8684: Prometheus Metrics Overview

# Or create dashboard manually:
# - Settings > Data Sources > Add Prometheus
# - Create > Dashboard
# - Add panels for:
#   - Task creation rate
#   - Search latency (p50, p95, p99)
#   - Kafka consumer lag
#   - Pod CPU/memory usage
```

---

## 7. APPLICATION DEPLOYMENT

### 7.1 Build Docker Images

```bash
# Set Docker env to use Minikube's registry
eval $(minikube docker-env)

# Build Chat API image
docker build -f docker/backend.Dockerfile -t todo-app/chat-api:latest .

# Build Notification Service image (if separate)
docker build -f docker/notification-service.Dockerfile -t todo-app/notification-service:latest .

# Verify images
docker images | grep todo-app
```

### 7.2 Create Kubernetes Secrets

```bash
# Create secrets for sensitive data
kubectl create secret generic app-secrets \
  -n todo-phase5 \
  --from-literal=cohere-api-key='YOUR_COHERE_API_KEY' \
  --from-literal=sendgrid-api-key='YOUR_SENDGRID_API_KEY' \
  --from-literal=better-auth-secret='your-jwt-secret-key'

# Verify secrets
kubectl get secrets -n todo-phase5
```

### 7.3 Deploy Chat API

```bash
# Create Chat API deployment manifest
cat > k8s/manifests/chat-api.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: todo-phase5
  labels:
    app: chat-api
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
        dapr.io/enabled: "true"
        dapr.io/app-id: "chat-api"
        dapr.io/app-port: "8000"
        dapr.io/app-protocol: "http"
        dapr.io/log-level: "debug"
    spec:
      serviceAccountName: chat-api
      containers:
      - name: chat-api
        image: todo-app/chat-api:latest
        imagePullPolicy: Never  # Use local image (Minikube)
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: connection-string
        - name: COHERE_API_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: cohere-api-key
        - name: BETTER_AUTH_SECRET
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: better-auth-secret
        - name: LOG_LEVEL
          value: "DEBUG"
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
---
apiVersion: v1
kind: Service
metadata:
  name: chat-api-service
  namespace: todo-phase5
  labels:
    app: chat-api
spec:
  type: ClusterIP
  ports:
  - port: 8000
    targetPort: 8000
    name: http
  selector:
    app: chat-api
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: chat-api
  namespace: todo-phase5
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: chat-api-role
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: chat-api-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: chat-api-role
subjects:
- kind: ServiceAccount
  name: chat-api
  namespace: todo-phase5
EOF

# Apply deployment
kubectl apply -f k8s/manifests/chat-api.yaml

# Wait for pods to be ready
kubectl wait deployment/chat-api --for=condition=available -n todo-phase5 --timeout=60s
kubectl get pods -n todo-phase5 -l app=chat-api
```

### 7.4 Deploy Notification Service

```bash
# Create Notification Service deployment
cat > k8s/manifests/notification-service.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-service
  namespace: todo-phase5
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
      serviceAccountName: notification-service
      containers:
      - name: notification-service
        image: todo-app/notification-service:latest
        imagePullPolicy: Never
        ports:
        - containerPort: 8001
        env:
        - name: SENDGRID_API_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: sendgrid-api-key
        resources:
          requests:
            cpu: 50m
            memory: 64Mi
          limits:
            cpu: 200m
            memory: 256Mi
---
apiVersion: v1
kind: Service
metadata:
  name: notification-service
  namespace: todo-phase5
spec:
  selector:
    app: notification-service
  ports:
  - port: 8001
    targetPort: 8001
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: notification-service
  namespace: todo-phase5
EOF

kubectl apply -f k8s/manifests/notification-service.yaml
```

---

## 8. VERIFICATION & HEALTH CHECKS

### 8.1 Verify All Deployments

```bash
# Check all pods are running
kubectl get pods -n todo-phase5
kubectl get pods -n kafka
kubectl get pods -n dapr-system

# Output should show all pods in Running state
# STATUS: Running
# READY: 1/1 or 2/2 (for multi-container pods with sidecar)
```

### 8.2 Check Dapr Sidecars

```bash
# Verify Dapr sidecar is injected into Chat API pods
kubectl describe pod <chat-api-pod-name> -n todo-phase5 | grep daprd

# Should show: daprd container in the pod
```

### 8.3 Test Connectivity

```bash
# Port forward to Chat API
kubectl port-forward -n todo-phase5 svc/chat-api-service 8000:8000 &

# Test health endpoint
curl http://localhost:8000/health

# Expected response:
# {"status":"ok"}
```

### 8.4 Test Dapr Pub/Sub

```bash
# Port forward to Dapr sidecar
kubectl port-forward -n todo-phase5 pod/<chat-api-pod> 3500:3500 &

# Publish test event
curl -X POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "task.created",
    "user_id": "test-user",
    "task_id": 1,
    "data": {"title": "Test task"}
  }'

# Check Kafka topic
kubectl exec -it pod/todo-kafka-kafka-0 -n kafka -- bash
bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic task-events --from-beginning
```

### 8.5 Test Database Connection

```bash
# Connect to PostgreSQL pod
kubectl exec -it pod/postgres-<hash> -n todo-phase5 -- psql -U postgres -d tododb

# Run test query
SELECT version();
SELECT COUNT(*) FROM tasks;

# Exit with \q
```

---

## 9. COMMON ISSUES & TROUBLESHOOTING

### 9.1 Pods Not Starting

**Issue**: Pods stuck in Pending or ImagePullBackOff

```bash
# Check pod status
kubectl describe pod <pod-name> -n todo-phase5

# If ImagePullBackOff: Image not found
# Solution: Rebuild image with `docker build`
eval $(minikube docker-env)
docker build -f docker/backend.Dockerfile -t todo-app/chat-api:latest .

# If Pending: Insufficient resources
# Solution: Increase Minikube resources
minikube stop
minikube start --cpus=6 --memory=12288
```

### 9.2 Dapr Sidecar Not Injecting

**Issue**: Pod has no daprd container

```bash
# Check namespace label
kubectl get namespace todo-phase5 --show-labels

# Should show: dapr.io/enabled=true
# If not:
kubectl label namespace todo-phase5 dapr.io/enabled=true --overwrite

# Restart pod to trigger injection
kubectl rollout restart deployment/chat-api -n todo-phase5
```

### 9.3 Kafka Not Responding

**Issue**: Producer/consumer errors talking to Kafka

```bash
# Check Kafka broker is running
kubectl get pods -n kafka | grep todo-kafka

# Check broker logs
kubectl logs pod/todo-kafka-kafka-0 -n kafka --container kafka

# Verify topic exists
kubectl get kafkatopic -n kafka

# Test Kafka connectivity from pod
kubectl exec -it pod/chat-api-<hash> -n todo-phase5 -- bash
nc -zv kafka-broker-0.kafka-broker-headless 9092  # Should succeed
```

### 9.4 PostgreSQL Connection Failed

**Issue**: `connection refused` or `database doesn't exist`

```bash
# Check PostgreSQL pod is running
kubectl get pods -n todo-phase5 -l app=postgres

# Check logs
kubectl logs pod/postgres-<hash> -n todo-phase5

# Verify secret exists
kubectl get secret postgres-credentials -n todo-phase5

# Connect directly
kubectl exec -it pod/postgres-<hash> -n todo-phase5 -- psql -U postgres
```

### 9.5 Metrics Not Showing in Prometheus

**Issue**: Prometheus not scraping metrics from Chat API

```bash
# Check ServiceMonitor exists
kubectl get servicemonitor -n todo-phase5

# Check Prometheus targets
kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090 &
# Open http://localhost:9090/targets
# Should show chat-api targets as "Up"

# If not: Check app exposes /metrics endpoint
curl http://localhost:8000/metrics
```

---

## 10. DEVELOPMENT WORKFLOW

### 10.1 Local Development Loop

```bash
# 1. Make code changes
# vi backend/main.py

# 2. Rebuild Docker image
eval $(minikube docker-env)
docker build -f docker/backend.Dockerfile -t todo-app/chat-api:latest .

# 3. Force pod restart to pull new image
kubectl rollout restart deployment/chat-api -n todo-phase5

# 4. Watch pod restart
kubectl get pods -n todo-phase5 -w

# 5. View logs
kubectl logs -f deployment/chat-api -n todo-phase5

# 6. Test endpoints
kubectl port-forward svc/chat-api-service 8000:8000 -n todo-phase5
curl http://localhost:8000/api/tasks
```

### 10.2 Debugging with kubectl

```bash
# Get shell access to pod
kubectl exec -it pod/chat-api-<hash> -n todo-phase5 -- bash

# View logs with timestamps
kubectl logs pod/chat-api-<hash> -n todo-phase5 -f --timestamps=true

# Describe pod for detailed status
kubectl describe pod chat-api-<hash> -n todo-phase5

# Get metrics for pod
kubectl top pod chat-api-<hash> -n todo-phase5

# Stream logs from all pods with label
kubectl logs -l app=chat-api -n todo-phase5 -f
```

### 10.3 Manual Testing with curl

```bash
# Port forward services
kubectl port-forward -n todo-phase5 svc/chat-api-service 8000:8000 &
kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090 &
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80 &

# Test Chat API
curl http://localhost:8000/api/tasks

# Test Prometheus
curl http://localhost:9090/api/v1/targets

# Access Grafana
open http://localhost:3000
```

---

## 11. CLEANUP & TEARDOWN

### 11.1 Delete Specific Resources

```bash
# Delete application deployments
kubectl delete -f k8s/manifests/ -n todo-phase5

# Delete namespace (cascades all resources in it)
kubectl delete namespace todo-phase5

# Delete Kafka cluster
kubectl delete -f k8s/kafka/ -n kafka

# Delete Strimzi operator
helm uninstall strimzi-operator -n kafka

# Delete Prometheus/Grafana
helm uninstall prometheus -n monitoring
```

### 11.2 Stop Minikube Cluster

```bash
# Pause cluster (saves state)
minikube pause

# Resume cluster
minikube unpause

# Stop cluster (cleans up resources)
minikube stop

# Delete cluster entirely (caution!)
minikube delete --profile=phase5
```

### 11.3 Clean Up Docker Images

```bash
# Remove images built for Phase V
docker rmi todo-app/chat-api:latest
docker rmi todo-app/notification-service:latest

# Clean up dangling images
docker image prune -f
```

---

## QUICK START COMMANDS (One-Liner Reference)

```bash
# Full setup from scratch
minikube start --cpus=4 --memory=8192 --driver=docker && \
kubectl create namespace todo-phase5 && \
kubectl label namespace todo-phase5 dapr.io/enabled=true && \
dapr init -k --wait && \
helm repo add strimzi https://strimzi.io/charts && helm install strimzi-operator strimzi/strimzi-kafka-operator -n kafka --create-namespace && \
kubectl apply -f k8s/kafka/kafka-cluster.yaml && \
kubectl apply -f k8s/kafka/kafka-topics.yaml && \
kubectl apply -f k8s/postgres/postgres.yaml && \
eval $(minikube docker-env) && \
docker build -f docker/backend.Dockerfile -t todo-app/chat-api:latest . && \
kubectl apply -f k8s/manifests/chat-api.yaml && \
echo "Setup complete! Verify with: kubectl get pods -n todo-phase5"

# Verify everything running
kubectl get pods -n todo-phase5
kubectl get pods -n kafka
kubectl get pods -n dapr-system

# Port forward to access services
kubectl port-forward -n todo-phase5 svc/chat-api-service 8000:8000 &
echo "Chat API available at http://localhost:8000"

# Test Chat API
curl http://localhost:8000/health
```

---

**Document Version**: 1.0
**Last Updated**: 2025-02-04
**Status**: Ready for Implementation

---

**References**:
- [Minikube Documentation](https://minikube.sigs.k8s.io/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Dapr on Kubernetes](https://docs.dapr.io/operations/hosting/kubernetes/)
- [Strimzi Kafka on Kubernetes](https://strimzi.io/docs/)
- [01-advanced-features.spec.md] - Feature requirements
- [02-kafka-architecture.spec.md] - Kafka topology
- [03-dapr-integration.spec.md] - Dapr components
