# OCI Kubernetes Engine (OKE) Deployment Guide

## Phase V: Production Deployment to Oracle Cloud Infrastructure

This guide covers deploying the Phase V todo-app to OCI Kubernetes Engine (OKE).

### Table of Contents
1. [Prerequisites](#prerequisites)
2. [OKE Cluster Setup](#oke-cluster-setup)
3. [Manifest Modifications for OCI](#manifest-modifications-for-oci)
4. [Database Setup (Neon PostgreSQL)](#database-setup)
5. [Deployment](#deployment)
6. [Monitoring and Observability](#monitoring-and-observability)
7. [Cost Optimization](#cost-optimization)

---

## Prerequisites

### Required Tools
- `oci` CLI (Oracle Cloud CLI)
- `kubectl` (1.28+)
- `helm` (3.0+)
- Valid OCI account with:
  - Compute quota (VMs, load balancers)
  - Networking quota (VCN, subnets)
  - Container registry access

### Setup Steps

```bash
# 1. Install OCI CLI
curl -L https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh | bash

# 2. Configure OCI CLI
oci setup config

# 3. Install kubectl (if not present)
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/

# 4. Verify installation
oci --version
kubectl version --client
```

---

## OKE Cluster Setup

### Option 1: Using OCI Console (Recommended for beginners)

1. Navigate to **Container Clusters (OKE)** in OCI Console
2. Click **Create cluster**
3. Choose **Quick Create** for automatic setup
4. Configure:
   - **Name**: todo-app-prod
   - **Kubernetes Version**: 1.28.x
   - **Shape**: VM.Standard.E4.Flex (2 OCPUs, 16GB RAM - minimum for Kafka)
   - **Node Pool Replicas**: 3 (for HA)
   - **Network**: Create new VCN or use existing

5. Review and click **Create Cluster**
6. Wait for cluster to be in ACTIVE state (~5-10 minutes)

### Option 2: Using OCI CLI (IaC approach)

```bash
# 1. Create VCN (Virtual Cloud Network)
oci network vcn create \
  --compartment-id <COMPARTMENT_OCID> \
  --cidr-block 10.0.0.0/16 \
  --display-name todo-app-vcn

# 2. Get VCN OCID
VCN_OCID=$(oci network vcn list \
  --compartment-id <COMPARTMENT_OCID> \
  --query "data[?display_name=='todo-app-vcn'].id" \
  --raw-output)

# 3. Create Kubernetes cluster
oci ce cluster create \
  --name "todo-app-prod" \
  --vcn-id "$VCN_OCID" \
  --kubernetes-version "v1.28.0" \
  --compartment-id <COMPARTMENT_OCID>

# 4. Wait for cluster to be ACTIVE
oci ce cluster get --cluster-id <CLUSTER_OCID> --query "data.lifecycle-state" --raw-output
```

### Configure kubectl

```bash
# 1. Get cluster credentials
oci ce cluster create-kubeconfig \
  --cluster-id <CLUSTER_OCID> \
  --file $HOME/.kube/config \
  --region <REGION>

# 2. Verify connection
kubectl cluster-info
kubectl get nodes
```

---

## Manifest Modifications for OCI

### 1. Storage Classes (Use OCI Block Volumes)

Create `k8s/manifests/storage-class-oci.yaml`:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: oci-bv-standard
provisioner: blockvolume.csi.oraclecloud.com
parameters:
  vpusPerGB: "10"
allowVolumeExpansion: true

---

apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: oci-bv-high-performance
provisioner: blockvolume.csi.oraclecloud.com
parameters:
  vpusPerGB: "20"
allowVolumeExpansion: true
```

### 2. PostgreSQL Persistence (Use PVC instead of ephemeral)

Modify `postgresql-deployment.yaml`:

```yaml
# Change from emptyDir to PersistentVolumeClaim
volumes:
- name: postgres-storage
  persistentVolumeClaim:
    claimName: postgres-pvc

---

# Add PersistentVolumeClaim
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
  namespace: todo-app
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: oci-bv-standard
  resources:
    requests:
      storage: 50Gi
```

### 3. Kafka Persistence (Use PVC)

Modify `k8s/kafka/kafka-cluster.yaml`:

```yaml
spec:
  kafka:
    replicas: 3  # Production: 3+ brokers
    storage:
      type: persistent-claim
      size: 100Gi
      class: oci-bv-high-performance

  zookeeper:
    replicas: 3  # Production: 3 ZK nodes
    storage:
      type: persistent-claim
      size: 20Gi
      class: oci-bv-standard
```

### 4. Increase Resource Limits

Modify deployment replicas and limits:

```yaml
# chat-api-deployment.yaml
spec:
  replicas: 3  # Production: 3 replicas (was 2)

  containers:
  - resources:
      requests:
        cpu: 500m    # Increased from 250m
        memory: 512Mi # Increased from 256Mi
      limits:
        cpu: 1000m   # Increased from 500m
        memory: 1Gi  # Increased from 512Mi
```

### 5. Load Balancer Service

For external access, create `k8s/manifests/chat-api-loadbalancer.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: chat-api-lb
  namespace: todo-app
  annotations:
    oci.oraclecloud.com/load-balancer-type: "lb"
spec:
  type: LoadBalancer
  selector:
    app: chat-api
  ports:
  - port: 80
    targetPort: 8000
    protocol: TCP
```

---

## Database Setup (Neon PostgreSQL)

### Option 1: Neon PostgreSQL (Serverless - Recommended for production)

Neon provides managed PostgreSQL with branching, automatic scaling, and backups.

```bash
# 1. Sign up at https://neon.tech

# 2. Create project and database
# Project: todo-app-prod
# Database: todo_db
# User: todo_user

# 3. Get connection string from Neon console
# Format: postgresql://todo_user:PASSWORD@ep-xxxxx.us-east-1.neon.tech/todo_db

# 4. Update ConfigMap
kubectl patch configmap app-config -n todo-app --type merge -p \
  '{
    "data": {
      "DATABASE_URL": "postgresql+asyncpg://todo_user:PASSWORD@ep-xxxxx.us-east-1.neon.tech/todo_db"
    }
  }'

# 5. Create secret for Neon password
kubectl create secret generic neon-db-password \
  -n todo-app \
  --from-literal=password="<NEON_PASSWORD>" \
  --dry-run=client -o yaml | kubectl apply -f -
```

### Option 2: OCI MySQL Database Service

```bash
# 1. Create MySQL DB instance in OCI Console
# Name: todo-app-db
# Admin user: admin
# Save password securely

# 2. Get endpoint from OCI Console
# Format: mysql://admin:PASSWORD@xxx.mysql.oraclecloud.com:3306/todo_db

# Note: Requires schema migration from PostgreSQL to MySQL
```

### Database Initialization

```bash
# 1. Port-forward to database pod (or use Neon console)
kubectl port-forward -n todo-app svc/postgres 5432:5432 &

# 2. Initialize schema
psql -h localhost -U todo_user -d todo_db -f database-schema.sql

# 3. Run migrations
alembic upgrade head
```

---

## Deployment

### 1. Create Namespaces and Secrets

```bash
# Create namespaces
kubectl create namespace todo-app
kubectl create namespace kafka
kubectl label namespace kafka name=kafka  # For network policies

# Create secrets (from vault or environment)
export JWT_SECRET=$(openssl rand -hex 32)
export DATABASE_PASSWORD="<SECURE_PASSWORD>"
export SENDGRID_API_KEY="<API_KEY>"
# ... set other secrets

kubectl create secret generic app-secrets \
  -n todo-app \
  --from-literal=JWT_SECRET="$JWT_SECRET" \
  --from-literal=DATABASE_PASSWORD="$DATABASE_PASSWORD" \
  --from-literal=SENDGRID_API_KEY="$SENDGRID_API_KEY" \
  # ... other secrets
```

### 2. Deploy Infrastructure

```bash
# 1. Apply storage classes
kubectl apply -f k8s/manifests/storage-class-oci.yaml

# 2. Apply RBAC and network policies
kubectl apply -f k8s/manifests/rbac.yaml
kubectl apply -f k8s/manifests/network-policies.yaml
kubectl apply -f k8s/manifests/resource-quotas.yaml

# 3. Deploy PostgreSQL
kubectl apply -f k8s/manifests/postgresql-deployment.yaml

# 4. Install Dapr
dapr init -k --runtime-version=1.12.0

# 5. Deploy Dapr components
kubectl apply -f k8s/dapr/

# 6. Install Strimzi and deploy Kafka
kubectl apply -f https://github.com/strimzi/strimzi-kafka-operator/releases/download/0.35.0/strimzi-cluster-operator-0.35.0.yaml -n kafka

# 7. Deploy Kafka cluster and topics
kubectl apply -f k8s/kafka/
```

### 3. Deploy Applications

```bash
# 1. Build and push Docker images to OCI Registry

# Get OCI Registry URL
REGISTRY_URL=$(oci artifacts container repository get-container-repository \
  --query "data.image-repositories[0].image_url" --raw-output)

# Build images
docker build -f backend/Dockerfile -t $REGISTRY_URL/chat-api:v1.0.0 .
docker build -f notification-service/Dockerfile -t $REGISTRY_URL/notification-service:v1.0.0 .
docker build -f recurring-task-service/Dockerfile -t $REGISTRY_URL/recurring-task-service:v1.0.0 .

# Push to registry
docker push $REGISTRY_URL/chat-api:v1.0.0
docker push $REGISTRY_URL/notification-service:v1.0.0
docker push $REGISTRY_URL/recurring-task-service:v1.0.0

# 2. Update image references in manifests
sed -i "s|todo-app-backend:latest|$REGISTRY_URL/chat-api:v1.0.0|g" k8s/manifests/chat-api-deployment.yaml

# 3. Update imagePullPolicy for production
sed -i 's/imagePullPolicy: Never/imagePullPolicy: IfNotPresent/g' k8s/manifests/*-deployment.yaml

# 4. Deploy applications
kubectl apply -f k8s/manifests/
```

### 4. Verify Deployment

```bash
# Check all resources
kubectl get all -n todo-app
kubectl get all -n kafka

# View pod logs
kubectl logs -f deployment/chat-api -n todo-app -c chat-api

# Get LoadBalancer IP
kubectl get svc -n todo-app
# Access API at: http://<EXTERNAL-IP>/api/v1/...
```

---

## Monitoring and Observability

### 1. Enable OCI Monitoring

```bash
# Create monitoring dashboard
oci monitoring dashboard create \
  --dashboard-details \
  --compartment-id <COMPARTMENT_OCID>
```

### 2. Install Prometheus and Grafana

```bash
# Add Prometheus community Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus
helm install prometheus prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace

# Install Grafana (or use OCI dashboards)
helm install grafana grafana/grafana \
  -n monitoring --create-namespace

# Port-forward to Grafana
kubectl port-forward -n monitoring svc/grafana 3000:80
# Access at: http://localhost:3000 (admin/prom-operator)
```

### 3. Setup Alerting

Configure alert rules for:
- Pod crashes (livenessProbe failures)
- High latency (p95 > 500ms)
- High error rate (>1%)
- Resource exhaustion (CPU/memory >80%)

---

## Cost Optimization

### 1. Autoscaling

Enable cluster and pod autoscaling:

```bash
# Enable cluster autoscaling
oci ce node-pool update \
  --node-pool-id <NODE_POOL_OCID> \
  --node-config-details nodeShapeConfig.ocpus=2,nodeShapeConfig.memoryInGBs=16

# Apply HPA to deployments
kubectl apply -f - <<EOF
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: chat-api-hpa
  namespace: todo-app
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: chat-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
EOF
```

### 2. Cost Monitoring

```bash
# View OCI cost analysis in Console
# Menu > Billing > Cost Analysis

# Set budget alerts
oci budgets budget create \
  --compartment-id <COMPARTMENT_OCID> \
  --display-name "todo-app-monthly" \
  --amount 500
```

### 3. Resource Optimization

- Use spot instances (99% cost reduction)
- Right-size node shapes based on actual usage
- Set resource quotas to prevent waste
- Use container image optimization

---

## Troubleshooting

### Common Issues

**1. Pods stuck in Pending**
```bash
kubectl describe pod <POD_NAME> -n todo-app
# Check: PVC binding, node selectors, resource constraints
```

**2. Database connection timeouts**
```bash
# Verify network connectivity
kubectl run -it --rm debug --image=busybox --restart=Never -- sh
nc -zv postgres.todo-app.svc.cluster.local 5432
```

**3. Kafka broker not reachable**
```bash
# Check Kafka pod logs
kubectl logs -f <KAFKA_POD> -n kafka

# Verify bootstrap service
kubectl get svc -n kafka
```

**4. OutOfMemory errors**
```bash
# Check resource usage
kubectl top nodes
kubectl top pods -n todo-app

# Increase node resources or pod limits
kubectl set resources deployment chat-api -n todo-app --limits=memory=1Gi
```

---

## Next Steps

1. Configure CI/CD pipeline (GitHub Actions/OCI DevOps)
2. Setup secret management (OCI Vault or HashiCorp Vault)
3. Implement blue-green or canary deployments
4. Setup disaster recovery and backups
5. Implement multi-region failover

---

## References

- [OCI Kubernetes Engine Documentation](https://docs.oracle.com/en-us/iaas/kubernetes/)
- [Strimzi Kafka Operator](https://strimzi.io/)
- [Dapr Documentation](https://docs.dapr.io/)
- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/best-practices/)
