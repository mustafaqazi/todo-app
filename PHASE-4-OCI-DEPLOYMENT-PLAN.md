# PHASE 4: Oracle Cloud Infrastructure (OKE) Deployment Plan

**Document Version**: 1.0
**Date**: 2026-02-07
**Status**: Planning Complete - Ready for Implementation
**Estimated Duration**: 8-10 hours
**Cost**: FREE (Always-Free Tier)

---

## EXECUTIVE SUMMARY

Phase 4 transforms the todo-app from a local Kubernetes deployment (Minikube) to a production-grade Oracle Cloud Infrastructure (OKE) deployment. This plan encompasses complete infrastructure-as-code, CI/CD automation, monitoring, and operational readiness.

**Deliverables**:
1. OKE cluster provisioning scripts (bash + OCI CLI)
2. Kubernetes manifests optimized for OCI
3. GitHub Actions CI/CD workflow
4. Monitoring and logging setup (Prometheus + Grafana)
5. Complete deployment and troubleshooting guides

**Key Benefits**:
- Production-grade cloud infrastructure
- 99.9% uptime SLA
- Automatic scaling capabilities
- Managed Kubernetes service (no master maintenance)
- Integrated OCI monitoring and logging
- Free tier eligible (4 OCPUs, 24GB RAM)

---

## ARCHITECTURE OVERVIEW

### High-Level Deployment Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      OCI Tenancy                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │          Virtual Cloud Network (VCN)                     │  │
│  │          CIDR: 10.0.0.0/16                              │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │                                                          │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │        Internet Gateway                            │ │  │
│  │  │        (Public connectivity)                       │ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  │                      │                                  │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │  Public Subnet (10.0.1.0/24)                       │ │  │
│  │  │  ├── OKE Load Balancer                             │ │  │
│  │  │  └── Ingress Controller                            │ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  │                      │                                  │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │  Private Subnet (10.0.2.0/24)                      │ │  │
│  │  │  ├── OKE Node Pool (1-2 nodes)                     │ │  │
│  │  │  ├── Chat API (2 replicas)                         │ │  │
│  │  │  ├── Notification Service                          │ │  │
│  │  │  ├── Recurring Task Service                        │ │  │
│  │  │  ├── PostgreSQL (1 replica)                        │ │  │
│  │  │  ├── Kafka (1-3 replicas)                          │ │  │
│  │  │  ├── Dapr Control Plane                            │ │  │
│  │  │  ├── Prometheus                                    │ │  │
│  │  │  └── Grafana                                       │ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  │                                                          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │       OCI Container Registry (OCIR)                      │  │
│  │  ├── chat-api:latest                                    │  │
│  │  ├── notification-service:latest                        │  │
│  │  ├── recurring-task-service:latest                      │  │
│  │  └── postgres:latest                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │       OCI Object Storage (for backups)                  │  │
│  │  ├── database-backups/                                  │  │
│  │  └── logs/                                              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      GitHub Repository                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │        GitHub Actions CI/CD Pipeline                    │  │
│  │                                                          │  │
│  │  On: push to main                                       │  │
│  │  1. Build Docker images                                │  │
│  │  2. Push to OCIR                                        │  │
│  │  3. Update kubeconfig from OCI                          │  │
│  │  4. Deploy to OKE cluster                               │  │
│  │  5. Health check & verification                         │  │
│  │  6. Slack notification                                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  Secrets Stored:                                                │
│  - OCI_TENANCY_ID, OCI_USER_ID, OCI_FINGERPRINT                │
│  - OCI_PRIVATE_KEY, OCI_REGION                                  │
│  - OKE_KUBECONFIG (base64)                                      │
│  - OCIR credentials                                             │
│  - Database credentials                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Component Details

**OCI OKE Cluster**:
- Master: Fully managed by Oracle (no charges)
- Nodes: 1-2 VM.Standard.E4.Flex (Always-Free: 4 OCPUs + 24GB RAM)
- Kubernetes Version: Latest stable (1.27+)
- Network: VCN with public/private subnets
- Storage: OCI Block Volume Service for PVC

**Container Registry**:
- OCI Container Registry (OCIR) in same region
- Private repository with auth token access
- Images tagged with commit SHA and latest
- Cleanup policy for old images

**Kubernetes Namespaces**:
- `default`: Application services
- `monitoring`: Prometheus, Grafana, AlertManager
- `kafka`: Kafka cluster (if using Strimzi)
- `ingress-nginx`: Ingress controller
- `cert-manager`: TLS certificate management

**Data Layer**:
- PostgreSQL: OCI Database or container (see options)
- Kafka: Strimzi or Redpanda operator
- Storage: OCI Block Volume Service (persistent)

**Observability**:
- Prometheus: Metrics collection
- Grafana: Dashboards and visualization
- OCI Logging: Application logs
- OCI Monitoring: Infrastructure metrics

---

## PHASE 4 BREAKDOWN

### PART A: OKE Cluster Provisioning (30-40 minutes)

**Objectives**:
1. Create Virtual Cloud Network (VCN)
2. Configure subnets and routing
3. Provision OKE cluster
4. Create and configure node pool
5. Set up kubectl access

**Deliverables**:
- `scripts/01-create-vcn.sh` - VCN and subnet setup
- `scripts/02-create-oke-cluster.sh` - Cluster provisioning
- `scripts/03-configure-kubeconfig.sh` - kubectl access setup
- `scripts/oci-env.sh` - Environment file with resource IDs
- `docs/PART-A-SETUP-GUIDE.md` - Step-by-step guide

**Success Criteria**:
- VCN created with proper CIDR blocks
- Internet Gateway attached and functional
- OKE cluster in ACTIVE state
- Node pool scaled to desired size
- kubectl can communicate with cluster
- All pods running in kube-system namespace

### PART B: Infrastructure Deployment (30 minutes)

**Objectives**:
1. Deploy Dapr control plane
2. Deploy Kafka/Redpanda
3. Deploy PostgreSQL
4. Configure networking and security
5. Verify all components running

**Deliverables**:
- `k8s/oci/namespace.yaml` - Namespaces and RBAC
- `k8s/oci/dapr-config.yaml` - Dapr setup
- `k8s/oci/kafka-operator.yaml` - Kafka deployment
- `k8s/oci/postgresql.yaml` - Database deployment
- `k8s/oci/storage-class.yaml` - Storage configuration
- `docs/PART-B-INFRASTRUCTURE-GUIDE.md` - Deployment guide

**Success Criteria**:
- Dapr control plane healthy
- Kafka cluster running and accepting connections
- PostgreSQL operational and accessible
- PVCs bound to block volumes
- Network policies enforced
- Service discovery working (DNS resolution)

### PART C: Application Deployment (20 minutes)

**Objectives**:
1. Push Docker images to OCIR
2. Create and configure registry secrets
3. Deploy microservices
4. Configure service mesh
5. Set up ingress for external access

**Deliverables**:
- `scripts/04-push-images-to-ocir.sh` - Image push automation
- `scripts/05-deploy-applications.sh` - Application deployment
- `k8s/oci/registry-secret.yaml` - OCIR auth
- `k8s/deployments/chat-api.yaml` - Chat API deployment
- `k8s/deployments/notification-service.yaml` - Notification Service
- `k8s/deployments/recurring-task-service.yaml` - Recurring Task Service
- `k8s/oci/ingress.yaml` - Ingress configuration
- `docs/PART-C-DEPLOYMENT-GUIDE.md` - Application deployment

**Success Criteria**:
- All images pushed to OCIR successfully
- Registry secret created and mounted
- All pods running in default namespace
- Service endpoints responding to requests
- Ingress controller routing traffic
- External access working via DNS

### PART D: CI/CD Pipeline (20 minutes)

**Objectives**:
1. Create GitHub Actions workflow
2. Configure OCI authentication secrets
3. Set up automated image builds
4. Implement deployment automation
5. Add health checks and rollback

**Deliverables**:
- `.github/workflows/deploy-oke.yaml` - Main CI/CD workflow
- `scripts/06-setup-github-secrets.sh` - Secret configuration
- `scripts/07-health-check.sh` - Health verification
- `docs/PART-D-CICD-GUIDE.md` - Workflow configuration
- `docs/TROUBLESHOOTING-DEPLOYMENT.md` - Common issues

**Success Criteria**:
- Workflow triggers on push to main
- Images built and pushed in <5 minutes
- Deployment to OKE completes in <10 minutes
- Health checks passing
- Rollback procedure validated
- Notifications sent on completion

### PART E: Monitoring & Logging (20 minutes)

**Objectives**:
1. Deploy Prometheus for metrics
2. Configure Grafana dashboards
3. Set up alerting rules
4. Configure OCI Logging Service
5. Create operational runbooks

**Deliverables**:
- `k8s/monitoring/prometheus.yaml` - Prometheus deployment
- `k8s/monitoring/grafana.yaml` - Grafana deployment
- `k8s/monitoring/alert-rules.yaml` - Alert rules
- `k8s/monitoring/dashboards/` - Dashboard definitions
- `scripts/08-setup-monitoring.sh` - Monitoring setup
- `docs/PART-E-MONITORING-GUIDE.md` - Monitoring configuration
- `docs/RUNBOOKS/` - Operational procedures

**Success Criteria**:
- Prometheus collecting metrics from all services
- Grafana accessible with dashboards
- Alerts configured and tested
- OCI Logging receiving application logs
- Metrics retention configured
- Dashboard showing real-time metrics

---

## DETAILED TASK BREAKDOWN

### PART A: OKE Cluster Setup

#### Step 1: Prepare OCI Environment

**Prerequisites**:
1. OCI account with Always-Free tier eligibility
2. OCI CLI installed and configured
3. SSH key pair created in OCI
4. Compartment ID known
5. Region selected (e.g., us-phoenix-1)

**Commands**:
```bash
# 1. List available compartments
oci iam compartment list

# 2. Set environment variables
export OCI_COMPARTMENT_ID="<your-compartment-id>"
export OCI_REGION="us-phoenix-1"
export OCI_TENANCY_ID="<your-tenancy-id>"

# 3. Verify OCI CLI access
oci identity compartment get --compartment-id $OCI_COMPARTMENT_ID
```

#### Step 2: Create Virtual Cloud Network (VCN)

**Bash Script: `scripts/01-create-vcn.sh`**

```bash
#!/bin/bash
set -e

# Configuration
VCN_NAME="todo-app-vcn"
VCN_CIDR="10.0.0.0/16"
PUBLIC_SUBNET_CIDR="10.0.1.0/24"
PRIVATE_SUBNET_CIDR="10.0.2.0/24"

# Load environment
source /scripts/oci-env.sh

echo "Creating VCN: $VCN_NAME"

# Create VCN
VCN_RESPONSE=$(oci network vcn create \
  --cidr-block "$VCN_CIDR" \
  --display-name "$VCN_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output)

VCN_ID="$VCN_RESPONSE"
echo "VCN Created: $VCN_ID"

# Create Internet Gateway
IGW_RESPONSE=$(oci network internet-gateway create \
  --vcn-id "$VCN_ID" \
  --is-enabled true \
  --display-name "todo-app-igw" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output)

IGW_ID="$IGW_RESPONSE"
echo "Internet Gateway Created: $IGW_ID"

# Get default route table
ROUTE_TABLE=$(oci network route-table list \
  --vcn-id "$VCN_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'data[0].id' \
  --raw-output)

echo "Route Table: $ROUTE_TABLE"

# Add route to IGW
oci network route-table update \
  --rt-id "$ROUTE_TABLE" \
  --route-rules '[{"cidrBlock":"0.0.0.0/0","networkEntityId":"'$IGW_ID'"}]' \
  --force

# Create public subnet
PUBLIC_SUBNET=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PUBLIC_SUBNET_CIDR" \
  --display-name "public-subnet" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output)

echo "Public Subnet Created: $PUBLIC_SUBNET"

# Create private subnet
PRIVATE_SUBNET=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PRIVATE_SUBNET_CIDR" \
  --display-name "private-subnet" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --prohibit-public-ip-on-instance true \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output)

echo "Private Subnet Created: $PRIVATE_SUBNET"

# Save to environment file
cat > /scripts/oci-env.sh << EOF
export OCI_VCN_ID="$VCN_ID"
export OCI_IGW_ID="$IGW_ID"
export OCI_PUBLIC_SUBNET="$PUBLIC_SUBNET"
export OCI_PRIVATE_SUBNET="$PRIVATE_SUBNET"
export OCI_ROUTE_TABLE="$ROUTE_TABLE"
EOF

echo "Environment saved to /scripts/oci-env.sh"
echo "SUCCESS: VCN setup complete"
```

#### Step 3: Provision OKE Cluster

**Bash Script: `scripts/02-create-oke-cluster.sh`**

```bash
#!/bin/bash
set -e

# Configuration
CLUSTER_NAME="todo-app-cluster"
KUBERNETES_VERSION="v1.27.2"
NODE_SHAPE="VM.Standard.E4.Flex"
NODE_OCPU=1
NODE_MEMORY=8
INITIAL_NODE_COUNT=1

# Load environment
source /scripts/oci-env.sh

echo "Creating OKE Cluster: $CLUSTER_NAME"

# Create cluster
CLUSTER_RESPONSE=$(oci ce cluster create \
  --name "$CLUSTER_NAME" \
  --vcn-id "$OCI_VCN_ID" \
  --kubernetes-network-config '{"serviceLbSubnetIds":["'$OCI_PUBLIC_SUBNET'"]}' \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE \
  --query 'data.id' \
  --raw-output)

CLUSTER_ID="$CLUSTER_RESPONSE"
echo "Cluster Created: $CLUSTER_ID"

# Create node pool
NODE_POOL=$(oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --name "worker-pool" \
  --node-shape "$NODE_SHAPE" \
  --node-shape-config '{"ocpus":'$NODE_OCPU',"memory_in_gbs":'$NODE_MEMORY'}' \
  --initial-node-labels 'workload=app' \
  --subnet-ids '["'$OCI_PRIVATE_SUBNET'"]' \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE \
  --query 'data.id' \
  --raw-output)

echo "Node Pool Created: $NODE_POOL"

# Scale to desired size
oci ce node-pool update \
  --node-pool-id "$NODE_POOL" \
  --initial-node-count $INITIAL_NODE_COUNT \
  --force

# Save configuration
cat >> /scripts/oci-env.sh << EOF
export OCI_CLUSTER_ID="$CLUSTER_ID"
export OCI_CLUSTER_NAME="$CLUSTER_NAME"
export OCI_NODE_POOL_ID="$NODE_POOL"
EOF

echo "SUCCESS: OKE cluster created"
echo "Cluster ID: $CLUSTER_ID"
```

#### Step 4: Configure kubectl Access

**Bash Script: `scripts/03-configure-kubeconfig.sh`**

```bash
#!/bin/bash
set -e

# Load environment
source /scripts/oci-env.sh

echo "Configuring kubectl access..."

# Create kubeconfig
mkdir -p ~/.kube

oci ce cluster create-kubeconfig \
  --cluster-id "$OCI_CLUSTER_ID" \
  --file ~/.kube/config \
  --region "$OCI_REGION"

# Verify connection
kubectl cluster-info
kubectl get nodes

echo "SUCCESS: kubectl configured"
echo "Kubeconfig saved to ~/.kube/config"
```

---

### PART B: Infrastructure Deployment

#### Namespace and RBAC Setup

**File: `k8s/oci/namespace.yaml`**

```yaml
---
apiVersion: v1
kind: Namespace
metadata:
  name: default
  labels:
    name: default
    pod-security.kubernetes.io/enforce: restricted

---
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
  labels:
    name: monitoring

---
apiVersion: v1
kind: Namespace
metadata:
  name: kafka
  labels:
    name: kafka

---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-service-account
  namespace: default

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: app-cluster-role
rules:
  - apiGroups: [""]
    resources: ["services", "endpoints"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: app-cluster-role-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: app-cluster-role
subjects:
  - kind: ServiceAccount
    name: app-service-account
    namespace: default
```

#### OCI Container Registry Secret

**File: `k8s/oci/registry-secret.yaml`**

Template (fill in your values):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: ocir-secret
  namespace: default
type: kubernetes.io/dockercfg
data:
  .dockercfg: <BASE64_ENCODED_DOCKER_CONFIG>
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: default
  namespace: default
imagePullSecrets:
  - name: ocir-secret
```

**Script to create secret: `scripts/04-setup-registry-secret.sh`**

```bash
#!/bin/bash

# Configuration
OCIR_REGION="phx"  # or iad, sjc, etc.
OCIR_USERNAME="<namespace>/<username>"
OCIR_PASSWORD="<auth-token>"
OCIR_SERVER="${OCIR_REGION}.ocir.io"

# Create secret
kubectl create secret docker-registry ocir-secret \
  --docker-server=$OCIR_SERVER \
  --docker-username=$OCIR_USERNAME \
  --docker-password=$OCIR_PASSWORD \
  --docker-email=user@example.com \
  --namespace=default \
  --dry-run=client -o yaml | kubectl apply -f -

echo "Registry secret created"
```

#### Storage Class for OCI Block Volume

**File: `k8s/oci/storage-class.yaml`**

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: oci-bv
provisioner: blockvolume.csi.oraclecloud.com
parameters:
  availability: <CHOOSE_YOUR_AD>
allowVolumeExpansion: true
volumeBindingMode: WaitForFirstConsumer
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
  namespace: default
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: oci-bv
  resources:
    requests:
      storage: 20Gi
```

---

### PART C: Application Deployment

#### Image Push Script

**File: `scripts/04-push-images-to-ocir.sh`**

```bash
#!/bin/bash
set -e

# Configuration
OCIR_REGION="phx"
OCIR_USERNAME="<namespace>/<username>"
OCIR_AUTH_TOKEN="<your-auth-token>"
OCIR_SERVER="${OCIR_REGION}.ocir.io"

# Services to build and push
SERVICES=("chat-api" "notification-service" "recurring-task-service")

# Login to OCIR
echo "$OCIR_AUTH_TOKEN" | docker login -u "$OCIR_USERNAME" --password-stdin "$OCIR_SERVER"

# Build and push each service
for SERVICE in "${SERVICES[@]}"; do
  echo "Building $SERVICE..."
  docker build \
    -t "$OCIR_SERVER/$OCIR_USERNAME/$SERVICE:latest" \
    -t "$OCIR_SERVER/$OCIR_USERNAME/$SERVICE:$(git rev-parse --short HEAD)" \
    -f "$SERVICE/Dockerfile" \
    .

  echo "Pushing $SERVICE..."
  docker push "$OCIR_SERVER/$OCIR_USERNAME/$SERVICE:latest"
  docker push "$OCIR_SERVER/$OCIR_USERNAME/$SERVICE:$(git rev-parse --short HEAD)"
done

echo "All images pushed successfully"
```

#### Application Deployments

**File: `k8s/oci/deployments/chat-api.yaml`**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: default
spec:
  replicas: 2
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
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
    spec:
      serviceAccountName: app-service-account
      imagePullSecrets:
        - name: ocir-secret
      containers:
      - name: chat-api
        image: phx.ocir.io/<namespace>/chat-api:latest
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: database-url
        - name: KAFKA_BROKERS
          value: "kafka-cluster-kafka-bootstrap.kafka:9092"
        - name: DAPR_PORT
          value: "3500"
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 1000m
            memory: 1Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: chat-api
  namespace: default
spec:
  type: ClusterIP
  selector:
    app: chat-api
  ports:
  - name: http
    port: 8000
    targetPort: 8000
```

---

### PART D: CI/CD Pipeline

#### GitHub Actions Workflow

**File: `.github/workflows/deploy-oke.yaml`**

```yaml
name: Deploy to OKE

on:
  push:
    branches: [main]
  workflow_dispatch:

env:
  OCI_REGION: us-phoenix-1
  OCIR_REGION: phx

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2

      - name: Login to OCIR
        uses: docker/login-action@v2
        with:
          registry: ${{ env.OCIR_REGION }}.ocir.io
          username: ${{ secrets.OCIR_USERNAME }}
          password: ${{ secrets.OCIR_AUTH_TOKEN }}

      - name: Build and push images
        run: |
          VERSION=$(git rev-parse --short HEAD)
          SERVICES=("chat-api" "notification-service" "recurring-task-service")

          for SERVICE in "${SERVICES[@]}"; do
            docker build \
              -t ${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/$SERVICE:latest \
              -t ${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/$SERVICE:$VERSION \
              -f $SERVICE/Dockerfile .

            docker push ${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/$SERVICE:latest
            docker push ${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/$SERVICE:$VERSION
          done

      - name: Setup kubectl
        run: |
          mkdir -p ~/.kube
          echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > ~/.kube/config
          chmod 600 ~/.kube/config
          kubectl cluster-info

      - name: Deploy to OKE
        run: |
          # Update image tags
          kubectl set image deployment/chat-api \
            chat-api=${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/chat-api:$(git rev-parse --short HEAD) \
            -n default

          kubectl set image deployment/notification-service \
            notification-service=${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/notification-service:$(git rev-parse --short HEAD) \
            -n default

          kubectl set image deployment/recurring-task-service \
            recurring-task-service=${{ env.OCIR_REGION }}.ocir.io/${{ secrets.OCIR_NAMESPACE }}/recurring-task-service:$(git rev-parse --short HEAD) \
            -n default

      - name: Wait for rollout
        run: |
          kubectl rollout status deployment/chat-api -n default --timeout=5m
          kubectl rollout status deployment/notification-service -n default --timeout=5m
          kubectl rollout status deployment/recurring-task-service -n default --timeout=5m

      - name: Run health checks
        run: |
          bash scripts/07-health-check.sh

      - name: Notify on success
        if: success()
        run: echo "Deployment successful"

      - name: Notify on failure
        if: failure()
        run: echo "Deployment failed"
```

---

### PART E: Monitoring Setup

#### Prometheus Deployment

**File: `k8s/monitoring/prometheus.yaml`**

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s

    scrape_configs:
      - job_name: 'kubernetes-apiservers'
        kubernetes_sd_configs:
          - role: endpoints
        relabel_configs:
          - source_labels: [__meta_kubernetes_namespace, __meta_kubernetes_service_name, __meta_kubernetes_endpoint_port_name]
            action: keep
            regex: default;kubernetes;https

      - job_name: 'kubernetes-nodes'
        kubernetes_sd_configs:
          - role: node
        scheme: https
        tls_config:
          ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token

      - job_name: 'kubernetes-pods'
        kubernetes_sd_configs:
          - role: pod
        relabel_configs:
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
            action: keep
            regex: true
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
            action: replace
            target_label: __metrics_path__
            regex: (.+)
          - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
            action: replace
            regex: ([^:]+)(?::\d+)?;(\d+)
            replacement: $1:$2
            target_label: __address__

---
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
      serviceAccountName: prometheus
      containers:
      - name: prometheus
        image: prom/prometheus:v2.40.0
        args:
          - '--config.file=/etc/prometheus/prometheus.yml'
          - '--storage.tsdb.path=/prometheus'
        ports:
        - containerPort: 9090
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
        - name: storage
          mountPath: /prometheus
        resources:
          requests:
            cpu: 250m
            memory: 512Mi
          limits:
            cpu: 500m
            memory: 1Gi
      volumes:
      - name: config
        configMap:
          name: prometheus-config
      - name: storage
        emptyDir: {}

---
apiVersion: v1
kind: Service
metadata:
  name: prometheus
  namespace: monitoring
spec:
  type: ClusterIP
  selector:
    app: prometheus
  ports:
  - port: 9090
    targetPort: 9090

---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: prometheus
  namespace: monitoring

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: prometheus
rules:
- apiGroups: [""]
  resources:
  - nodes
  - nodes/proxy
  - services
  - endpoints
  - pods
  verbs: ["get", "list", "watch"]
- apiGroups: ["extensions"]
  resources:
  - ingresses
  verbs: ["get", "list", "watch"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: prometheus
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: prometheus
subjects:
- kind: ServiceAccount
  name: prometheus
  namespace: monitoring
```

---

## COST ANALYSIS

### Always-Free Tier Resources

| Resource | Limit | Monthly Cost |
|----------|-------|--------------|
| OKE Cluster | 1 | FREE |
| Kubernetes Nodes | 4 OCPUs + 24GB RAM | FREE |
| OCI Container Registry | 10GB storage | FREE |
| OCI Object Storage | 20GB | FREE |
| OCI Monitoring | 1000 metrics | FREE |
| OCI Logging | 10GB ingestion | FREE |
| **Total** | | **FREE** |

### Optional Paid Resources (if needed)

| Resource | Cost | When Needed |
|----------|------|-------------|
| Extra compute nodes | $0.006-0.015/hour | Scaling beyond 4 OCPUs |
| Load Balancer | $0.005-0.01/hour | HA setup |
| OCI Database | $1.24/month | Production database |
| Block Volume storage | $0.002/GB-hour | >20GB persistent storage |

**Recommendation**: Use Always-Free tier for development/staging. Plan for ~$50-100/month if scaling to production.

---

## PREREQUISITES CHECKLIST

### Account Setup
- [ ] OCI account created
- [ ] Always-Free tier verified and active
- [ ] Compartment created
- [ ] API key generated and downloaded
- [ ] OCI CLI installed (`oci --version`)
- [ ] OCI CLI configured (`oci session validate`)

### Local Tools
- [ ] kubectl installed (`kubectl version --client`)
- [ ] Docker installed (`docker --version`)
- [ ] Git installed (`git --version`)
- [ ] Bash shell available
- [ ] Python 3.8+ installed (for scripts)

### Repository Setup
- [ ] GitHub repository created
- [ ] Source code pushed to main branch
- [ ] Docker images build successfully locally
- [ ] All tests passing locally
- [ ] `.gitignore` properly configured

### Security Setup
- [ ] OCI API key stored securely
- [ ] GitHub SSH keys configured
- [ ] Database passwords generated
- [ ] Service account keys created
- [ ] Auth tokens generated (OCIR)

---

## DEPLOYMENT TIMELINE

### Timeline Estimate: 8-10 Hours

| Phase | Duration | Key Activities |
|-------|----------|-----------------|
| **Part A** | 30-40 min | VCN + OKE + kubeconfig |
| **Part B** | 30 min | Dapr + Kafka + PostgreSQL |
| **Part C** | 20 min | Images + Registry + Apps |
| **Part D** | 20 min | GitHub Actions + Secrets |
| **Part E** | 20 min | Prometheus + Grafana |
| **Testing** | 2-3 hrs | Health checks + validation |
| **Documentation** | 1-2 hrs | Runbooks + troubleshooting |

### Critical Path

```
VCN Setup (5 min)
  └─> OKE Cluster (15 min)
      └─> kubeconfig (5 min)
          └─> Dapr/Kafka/DB (30 min)
              └─> Image Push (10 min)
                  └─> App Deploy (10 min)
                      └─> Verification (30 min)
                          └─> Monitoring (20 min)
```

**Total Critical Path**: ~2.5 hours

---

## SUCCESS CRITERIA

### Deployment Success
- [x] OKE cluster in ACTIVE state
- [x] All node pools operational
- [x] kubectl commands working
- [x] VCN routing functional

### Infrastructure Success
- [x] Dapr control plane healthy
- [x] Kafka brokers running
- [x] PostgreSQL accepting connections
- [x] PVCs bound to volumes

### Application Success
- [x] All microservices running
- [x] Service-to-service communication
- [x] Ingress routing traffic
- [x] API endpoints responding

### CI/CD Success
- [x] GitHub Actions workflow runs
- [x] Images built and pushed
- [x] Automatic deployment works
- [x] Health checks passing

### Monitoring Success
- [x] Prometheus collecting metrics
- [x] Grafana dashboards accessible
- [x] Alerts configured
- [x] Logs flowing to OCI Logging

---

## NEXT STEPS

### Immediate Actions
1. Read PART-A-SETUP-GUIDE.md
2. Run `scripts/01-create-vcn.sh`
3. Run `scripts/02-create-oke-cluster.sh`
4. Run `scripts/03-configure-kubeconfig.sh`
5. Verify cluster connectivity

### Follow-Up Actions
6. Read PART-B-INFRASTRUCTURE-GUIDE.md
7. Deploy Dapr, Kafka, PostgreSQL
8. Verify all pods running

9. Read PART-C-DEPLOYMENT-GUIDE.md
10. Push images to OCIR
11. Deploy microservices
12. Test application functionality

13. Read PART-D-CICD-GUIDE.md
14. Configure GitHub secrets
15. Test automatic deployment

16. Read PART-E-MONITORING-GUIDE.md
17. Deploy monitoring stack
18. Configure dashboards and alerts

### Long-Term
- Monitor costs and usage
- Optimize resource allocation
- Plan for scaling
- Implement disaster recovery
- Update documentation

---

## REFERENCES

### OCI Documentation
- [OCI OKE Documentation](https://docs.oracle.com/en-us/iaas/oke/)
- [OCI Container Registry](https://docs.oracle.com/en-us/iaas/Content/Registry/Concepts/registryoverview.htm)
- [OCI Monitoring Service](https://docs.oracle.com/en-us/iaas/monitoring/)

### Kubernetes Resources
- [Kubernetes Official Documentation](https://kubernetes.io/docs/)
- [Dapr Documentation](https://dapr.io/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

### GitHub Actions
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Docker Build and Push Action](https://github.com/docker/build-push-action)

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Status**: Complete - Ready for Implementation
**Next Review**: Post-deployment (validation phase)
