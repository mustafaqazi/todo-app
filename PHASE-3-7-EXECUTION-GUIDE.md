# Phase 3-7: Complete Kubernetes Deployment Execution Guide

**Status**: Ready for Execution
**Date**: 2026-02-08
**Phase**: 3-7 (Kubernetes Core → Monitoring → Security → Validation)
**Infrastructure**: OCI OKE Cluster (ap-mumbai-1)

---

## Executive Summary

This guide provides step-by-step instructions for executing a complete Kubernetes deployment on OCI, covering:

- **Phase 3**: Kubernetes Core Infrastructure (Namespaces, Ingress, Cert-Manager, RBAC)
- **Phase 4**: Application Deployment (Kafka, Backend, Frontend, Ingress Rules)
- **Phase 5**: Monitoring & Alerting (Prometheus, Grafana, AlertManager)
- **Phase 6**: Security Hardening (Network Policies, Storage, TLS)
- **Phase 7**: Validation & Testing (Health checks, Connectivity, Verification)

**Estimated Duration**: 30-45 minutes (including deployment wait times)

---

## Prerequisites

### Required Tools

```bash
# Check all prerequisites are installed
which oci          # OCI CLI v3.0+
which kubectl      # Kubernetes CLI
which helm         # Helm 3.x
which docker       # Docker (optional, for image builds)
```

### Required Files

```
.env.oci                           # OCI credentials and configuration
k8s/oci/                           # OCI-specific manifests
  ├── namespace.yaml               # Namespaces
  ├── rbac.yaml                    # RBAC & Service Accounts
  ├── cert-issuer.yaml             # Certificate Issuer
  ├── ingress.yaml                 # Ingress Rules
  ├── network-policies.yaml        # Network Policies
  └── storage-class.yaml           # Storage Classes

k8s/kafka/                         # Kafka manifests
  ├── kafka-cluster.yaml           # Kafka StatefulSet
  └── kafka-topics.yaml            # Kafka Topics

k8s/manifests/                     # Application manifests
  ├── 00-namespace.yaml            # Namespaces
  ├── 01-secrets.yaml              # Secrets
  ├── 02-postgresql.yaml           # PostgreSQL
  ├── 03-kafka.yaml                # Kafka Service
  ├── 04-configmap.yaml            # ConfigMaps
  ├── 05-chat-api-deployment.yaml  # Backend
  ├── 06-notification-service-deployment.yaml  # Notification Service
  ├── 07-recurring-task-service-deployment.yaml # Task Service
  ├── 08-dapr-components.yaml      # Dapr Components
  └── 09-network-policy.yaml       # Network Policies

k8s/monitoring/                    # Monitoring manifests
  ├── prometheus-configmap.yaml    # Prometheus config
  ├── prometheus-statefulset.yaml  # Prometheus
  ├── alert-rules.yaml             # Alert Rules
  └── alertmanager-configmap.yaml  # AlertManager config

scripts/
  ├── 04-oci-phase3-kubernetes-deployment.sh  # Main deployment script
  └── 05-oci-validate-deployment.sh           # Validation script
```

### Required Configuration

Ensure `.env.oci` is properly configured with:

```bash
# Essential variables that must be set
export OCI_CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaa..."
export OCI_REGION="ap-mumbai-1"
export KUBECONFIG="$HOME/.kube/config-oci"

# Optional but recommended
export DATABASE_URL="postgresql://..."
export KAFKA_BOOTSTRAP_SERVERS="kafka-0.kafka.kafka.svc.cluster.local:9092,..."
export APP_DOMAIN="todo-app.example.com"
```

---

## Quick Start

### One-Command Deployment

```bash
# Navigate to project root
cd /path/to/todo-app-Phase5

# Load OCI environment
source .env.oci

# Run Phase 3-7 deployment
./scripts/04-oci-phase3-kubernetes-deployment.sh

# Monitor progress
kubectl get pods -A -w
```

---

## Detailed Execution Steps

### Step 1: Validate Environment

```bash
# Load OCI credentials
source .env.oci

# Verify OCI CLI
oci --version
oci iam user get --user-id $OCI_USER_OCID

# Verify cluster exists
oci ce cluster get --cluster-id $OCI_CLUSTER_ID

# Verify kubeconfig
export KUBECONFIG="$HOME/.kube/config-oci"

# Generate kubeconfig if missing
mkdir -p $HOME/.kube

oci ce cluster create-kubeconfig \
  --cluster-id $OCI_CLUSTER_ID \
  --file $KUBECONFIG \
  --region $OCI_REGION

chmod 600 $KUBECONFIG

# Test kubectl access
kubectl cluster-info
kubectl get nodes
```

### Step 2: Run Phase 3-7 Deployment

```bash
# Make script executable
chmod +x ./scripts/04-oci-phase3-kubernetes-deployment.sh

# Execute deployment
./scripts/04-oci-phase3-kubernetes-deployment.sh

# Expected output:
# - Namespaces created (5 total)
# - NGINX Ingress installed
# - Cert-Manager installed
# - RBAC configured
# - Kafka cluster deploying
# - Backend/Frontend deploying
# - Monitoring stack deploying
# - Network policies applied
# - All validations passing
```

### Step 3: Monitor Deployment Progress

```bash
# Watch pod creation in real-time
kubectl get pods -A -w

# Check specific namespace
kubectl get pods -n kafka
kubectl get pods -n monitoring
kubectl get pods -n default

# View pod logs
kubectl logs -n kafka kafka-0
kubectl logs -n default backend-xyz

# Check service status
kubectl get svc -A

# Check ingress status
kubectl get ingress -A

# Monitor events
kubectl get events -A --sort-by='.lastTimestamp'
```

### Step 4: Validate Deployment

```bash
# Run comprehensive validation
./scripts/05-oci-validate-deployment.sh

# Expected output:
# - Cluster health: OK
# - All nodes: Ready
# - All namespaces: Active
# - Pods: Running
# - Services: Available
# - LoadBalancer: Assigned IP
# - Network policies: Applied
# - Certificates: Issued
```

### Step 5: Access Applications

#### Get LoadBalancer IP

```bash
kubectl get svc -n ingress-nginx nginx-ingress-ingress-nginx-controller \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}'

# Expected output: X.X.X.X (OCI public IP)
```

#### Access Frontend

```bash
# Option 1: Direct via LoadBalancer IP
open http://<LOAD_BALANCER_IP>

# Option 2: Using DNS (nip.io)
open http://<LOAD_BALANCER_IP>.nip.io

# Option 3: Port forward
kubectl port-forward -n default svc/frontend 3000:3000
open http://localhost:3000
```

#### Access Grafana

```bash
# Get Grafana password
kubectl get secret -n monitoring grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode

# Port forward to Grafana
kubectl port-forward -n monitoring svc/grafana 3000:80

# Access Grafana
# URL: http://localhost:3000
# Username: admin
# Password: (from above)
```

#### Access Prometheus

```bash
# Port forward to Prometheus
kubectl port-forward -n monitoring svc/prometheus 9090:9090

# Access Prometheus
# URL: http://localhost:9090
```

---

## Architecture Overview

### Kubernetes Namespaces

```
default
├── backend-sa (Service Account)
├── frontend-sa (Service Account)
├── backend (Deployment: 3 replicas)
├── frontend (Deployment: 3 replicas)
├── backend-svc (Service: ClusterIP)
└── frontend-svc (Service: ClusterIP)

monitoring
├── prometheus (StatefulSet: 1 replica)
├── grafana (Deployment: 1 replica)
├── alertmanager (Deployment: 1 replica)
└── [services for monitoring]

kafka
├── kafka (StatefulSet: 3 replicas)
├── kafka-zookeeper (StatefulSet: 1 replica)
├── kafka-svc (Service: ClusterIP)
└── [topics]

ingress-nginx
├── nginx-ingress (Deployment)
└── nginx-ingress-svc (Service: LoadBalancer)

cert-manager
├── cert-manager (Deployment)
├── cert-manager-webhook (Deployment)
└── cert-manager-cainjector (Deployment)
```

### Traffic Flow

```
Client
  ↓
LoadBalancer IP
  ↓
NGINX Ingress Controller
  ├→ example.com → Frontend (Port 3000)
  └→ api.example.com → Backend (Port 8000)

Backend
  ↓
PostgreSQL (External)
Kafka (Internal: kafka.kafka.svc.cluster.local:9092)
```

### Data Flow

```
Kafka Brokers (3 replicas)
  ├→ Notification Service
  ├→ Recurring Task Service
  └→ Chat API

Persistent Storage
  ├→ Kafka (OCI Block Volume)
  ├→ Prometheus (OCI Block Volume)
  └→ Grafana (ephemeral)
```

---

## Phase-by-Phase Details

### PHASE 3: Kubernetes Core (5-10 minutes)

#### Task T6-301: Create Namespaces

**What it does**: Creates 5 isolated namespaces

```yaml
Namespaces Created:
  - default            (application services)
  - monitoring         (metrics & alerting)
  - kafka             (event streaming)
  - ingress-nginx     (API gateway)
  - cert-manager      (SSL/TLS certificates)
```

**Verification**:
```bash
kubectl get namespaces
# Should show 5 new namespaces plus system ones
```

#### Task T6-302: Install NGINX Ingress Controller

**What it does**: Deploys ingress controller for routing external traffic

```yaml
Deployment:
  - Helm chart: ingress-nginx
  - Type: LoadBalancer
  - Replicas: 2-3
  - Metrics: enabled
```

**Verification**:
```bash
kubectl get svc -n ingress-nginx
# Look for LoadBalancer with EXTERNAL-IP assigned

kubectl get pods -n ingress-nginx
# Should show ingress controller pods
```

**Expected LoadBalancer IP**: Public IP from OCI (e.g., 132.145.x.x)

#### Task T6-303: Install Cert-Manager

**What it does**: Deploys certificate management for automatic TLS

```yaml
Deployment:
  - Helm chart: cert-manager
  - CRDs: installed
  - ClusterIssuer: Let's Encrypt Production
  - TLS: automatic renewal
```

**Verification**:
```bash
kubectl get crd | grep cert-manager
kubectl get clusterissuer
kubectl get issuer -A
```

#### Task T6-304: Create RBAC

**What it does**: Sets up service accounts and permission boundaries

```yaml
Service Accounts:
  - backend-sa       (limited permissions)
  - frontend-sa      (read-only)
  - monitoring-sa    (cluster-wide read)
  - kafka-sa         (Kafka broker)

Roles:
  - backend-role     (secrets, configmaps, endpoints)
  - frontend-role    (configmaps only)
  - monitoring-role  (all read permissions)
```

**Verification**:
```bash
kubectl get sa -A
kubectl get roles -A
kubectl get rolebindings -A
```

**Security**: Each service account has minimal required permissions (principle of least privilege)

---

### PHASE 4: Application Deployment (10-15 minutes)

#### Task T6-401: Deploy Kafka Cluster

**What it does**: Deploys Apache Kafka with 3 broker replicas

```yaml
Kafka Architecture:
  - Brokers: 3 (statefulset)
  - Zookeeper: 1 (for coordination)
  - Storage: OCI Block Volumes
  - Topics: auto-created from kafka-topics.yaml
  - Replication: 3
```

**Verification**:
```bash
kubectl get statefulset -n kafka
kubectl get pods -n kafka
# Should show kafka-0, kafka-1, kafka-2, zookeeper-0

kubectl logs -n kafka kafka-0
# Look for "Kafka Server started"

# Test broker connectivity
kubectl run -it --rm --image=kafkacat --restart=Never \
  -- kafkacat -b kafka.kafka.svc.cluster.local:9092 -L
```

**Wait Time**: 5-10 minutes for PVCs to mount and brokers to start

#### Task T6-402: Deploy Backend Service

**What it does**: Deploys FastAPI backend with 3 replicas

```yaml
Backend Deployment:
  - Replicas: 3
  - Image: from OCIR (bom.ocir.io/...)
  - Port: 8000
  - Probes: liveness & readiness
  - Env: DATABASE_URL, KAFKA_BOOTSTRAP_SERVERS
  - Resources: 200m CPU, 256Mi memory
```

**Verification**:
```bash
kubectl get deployment -n default backend
kubectl get pods -n default -l app=backend
kubectl get svc -n default backend

# Test backend health
kubectl exec -n default <backend-pod> -- curl http://localhost:8000/health
```

#### Task T6-403: Deploy Frontend Service

**What it does**: Deploys Next.js frontend with 3 replicas

```yaml
Frontend Deployment:
  - Replicas: 3
  - Image: from OCIR
  - Port: 3000
  - Probes: liveness & readiness
  - Env: BACKEND_URL=http://backend:8000
  - Resources: 100m CPU, 128Mi memory
```

**Verification**:
```bash
kubectl get deployment -n default frontend
kubectl get pods -n default -l app=frontend
kubectl get svc -n default frontend
```

#### Task T6-404: Create Ingress Rules

**What it does**: Configures external traffic routing

```yaml
Ingress Configuration:
  - Hosts: example.com, api.example.com
  - TLS: automatic via cert-manager
  - Routes:
    - example.com → frontend:3000
    - api.example.com → backend:8000
  - Certificates: auto-issued by Let's Encrypt
```

**Verification**:
```bash
kubectl get ingress -A
kubectl describe ingress -n default
kubectl get certificate -n default
```

**Expected**: Ingress will show HOSTS and certificate will show status "Issued"

---

### PHASE 5: Monitoring & Alerting (10 minutes)

#### Task T6-501: Deploy Prometheus

**What it does**: Deploys metrics collection and storage

```yaml
Prometheus:
  - Type: StatefulSet
  - Replicas: 1
  - Storage: 50Gi OCI Block Volume
  - Retention: 15 days
  - Scrape Targets: Kubernetes, Kafka, Apps
  - Port: 9090
```

**Verification**:
```bash
kubectl get statefulset -n monitoring prometheus
kubectl get pvc -n monitoring
# Should show prometheus-0 PVC in Bound state

# Port forward to access
kubectl port-forward -n monitoring prometheus-0 9090:9090
# Visit http://localhost:9090 (Targets tab)
```

#### Task T6-502: Deploy Grafana

**What it does**: Deploys dashboards and visualization

```yaml
Grafana:
  - Type: Helm Deployment
  - Replicas: 1
  - Storage: 10Gi OCI Block Volume
  - Datasource: Prometheus
  - Dashboards: community (Kubernetes, Kafka)
  - Port: 3000
  - Admin: admin/admin123
```

**Verification**:
```bash
kubectl get deployment -n monitoring grafana
kubectl get pods -n monitoring -l app.kubernetes.io/name=grafana

# Get admin password
kubectl get secret -n monitoring grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode

# Access Grafana
kubectl port-forward -n monitoring svc/grafana 3000:80
# Visit http://localhost:3000
```

#### Task T6-503: Configure AlertManager

**What it does**: Sets up alerting rules and notifications

```yaml
Alerts Configured:
  - PodRestartingTooOften: >5 restarts/hour
  - HighAPILatency: p95 > 500ms
  - HighErrorRate: > 5%
  - KafkaConsumerLag: > 60s
  - NodeCPU: > 80%
  - NodeMemory: > 85%

Notifications:
  - Slack webhook (if configured)
  - Email (if configured)
```

**Verification**:
```bash
kubectl get PrometheusRule -A
kubectl get alert -n monitoring
kubectl get alertmanager -n monitoring
```

---

### PHASE 6: Security Hardening (5 minutes)

#### Task T6-601: Deploy Network Policies

**What it does**: Restricts pod-to-pod communication

```yaml
Policies Configured:
  - Default: Deny all ingress/egress
  - Allow:
    - ingress-nginx → backend:8000
    - ingress-nginx → frontend:3000
    - backend → kafka:9092
    - frontend → backend:8000
    - monitoring → all services (prometheus scrape)
```

**Verification**:
```bash
kubectl get networkpolicy -A
kubectl describe networkpolicy -n default

# Test connectivity (should be restricted)
kubectl exec -n default <pod> -- nc -zv <service> <port>
```

**Impact**: Services not explicitly allowed will have traffic denied

#### Task T6-602: Configure Storage Classes

**What it does**: Sets up OCI Block Volume storage

```yaml
Storage Classes:
  - oci-bv-standard: For persistent data
  - oci-bv-high-performance: For Kafka
```

**Verification**:
```bash
kubectl get storageclass
kubectl get pvc -A

# PVCs should be Bound
kubectl get pvc -A | grep Bound
```

#### Task T6-603: Verify TLS Certificates

**What it does**: Validates automatic certificate provisioning

```yaml
Certificates:
  - Issuer: Let's Encrypt Production
  - Domains: example.com, api.example.com
  - Renewal: automatic 30 days before expiry
  - Storage: Kubernetes Secret (todo-app-tls)
```

**Verification**:
```bash
kubectl get certificate -n default
kubectl describe certificate todo-app-tls -n default

# Check certificate details
kubectl get secret todo-app-tls -n default -o jsonpath='{.data.tls\.crt}' | \
  base64 -d | openssl x509 -text -noout | grep -A5 "Subject:\|Issuer:"

# Test HTTPS access
curl -k https://<LoadBalancer-IP>/
```

---

### PHASE 7: Validation & Testing (5 minutes)

#### Task T6-701: Health Checks

**What it does**: Validates all components are operational

```bash
# Run validation script
./scripts/05-oci-validate-deployment.sh

# Expected output:
# ✓ Cluster health: OK
# ✓ Nodes: All Ready
# ✓ Namespaces: All created
# ✓ Pods: All running
# ✓ Services: All available
# ✓ Ingress: Configured
# ✓ Storage: Bound
# ✓ Network policies: Applied
# ✓ Certificates: Issued
```

#### Task T6-702: Service Connectivity

**What it does**: Tests inter-service communication

```bash
# Test backend → Kafka
kubectl exec -n default <backend-pod> -- \
  python -c "from kafka import KafkaProducer; \
  p = KafkaProducer(bootstrap_servers='kafka.kafka.svc.cluster.local:9092'); \
  p.send('test', b'test-message')"

# Test frontend → backend
kubectl exec -n default <frontend-pod> -- \
  curl http://backend:8000/api/health

# Test ingress routing
curl http://<LoadBalancer-IP>/
curl http://<LoadBalancer-IP>/api/health
```

#### Task T6-703: Security Audit

**What it does**: Validates security policies

```bash
# Check RBAC enforcement
kubectl auth can-i get secrets --as=system:serviceaccount:default:backend-sa
# Expected: yes (for app-secrets only)

# Check network policies
kubectl get networkpolicy -A
# Should show policies restricting traffic

# Check TLS
curl -k https://<LoadBalancer-IP>/ | head -20
# Should show valid certificate

# Check secrets not exposed
kubectl logs -n default <pod> | grep -i password
# Should return nothing
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue: Kubeconfig not found

**Symptom**: `kubectl cluster-info` fails with "no such file or directory"

**Solution**:
```bash
mkdir -p $HOME/.kube

oci ce cluster create-kubeconfig \
  --cluster-id $OCI_CLUSTER_ID \
  --file $HOME/.kube/config-oci \
  --region $OCI_REGION

chmod 600 $HOME/.kube/config-oci
export KUBECONFIG=$HOME/.kube/config-oci
```

#### Issue: Pods stuck in Pending

**Symptom**: `kubectl get pods` shows many Pending pods

**Causes & Solutions**:
```bash
# Check node capacity
kubectl describe nodes
# If nodes show NotReady, wait 5 minutes for initialization

# Check PVC binding
kubectl get pvc -A
# If pending, storage class may not be configured

# Check resource requests
kubectl describe pod <pending-pod> | grep -A10 "Events:"
# May need to adjust resource requests/limits
```

#### Issue: LoadBalancer IP not assigned

**Symptom**: `EXTERNAL-IP` shows `<pending>` after 5+ minutes

**Solution**:
```bash
# Check OCI security lists allow traffic
# Check OCI compartment has available public IPs
# Use cluster IP for testing
kubectl port-forward -n default svc/frontend 3000:3000
```

#### Issue: Kafka brokers not starting

**Symptom**: Kafka pods in CrashLoopBackOff or pending

**Solution**:
```bash
# Check PVC status
kubectl get pvc -n kafka
# If pending, check StorageClass

# Check broker logs
kubectl logs -n kafka kafka-0

# Verify broker requirements
kubectl describe statefulset -n kafka kafka
# Ensure storage is available

# Restart broker (only if necessary)
kubectl delete pod -n kafka kafka-0
# StatefulSet will recreate it
```

#### Issue: Certificate not issued

**Symptom**: Certificate shows "Pending" after 10+ minutes

**Solution**:
```bash
# Check cert-manager logs
kubectl logs -n cert-manager deployment/cert-manager

# Check clusterissuer
kubectl describe clusterissuer letsencrypt-prod

# Check certificate events
kubectl describe certificate -n default todo-app-tls

# Verify DNS or HTTP01 challenge
kubectl get challenge -A

# If stuck, delete certificate and let ingress recreate it
kubectl delete certificate -n default todo-app-tls
```

#### Issue: Backend/Frontend pods crashing

**Symptom**: Pods show `CrashLoopBackOff`

**Solution**:
```bash
# Check pod logs
kubectl logs -n default <pod-name>
kubectl logs -n default <pod-name> --previous

# Check environment variables
kubectl describe pod -n default <pod-name> | grep -A20 "Environment"

# Common issues:
# 1. DATABASE_URL not set
# 2. KAFKA_BOOTSTRAP_SERVERS not set
# 3. Invalid credentials

# Verify secrets exist
kubectl get secrets -n default
kubectl describe secret -n default app-secrets
```

#### Issue: Memory/CPU limits exceeded

**Symptom**: Pods evicted or restarted

**Solution**:
```bash
# Check node resources
kubectl top nodes
kubectl top pods -A

# Check resource usage
kubectl describe node <node-name> | grep -A10 "Allocated resources"

# If needed, increase pod limits
kubectl edit deployment -n default backend
# Increase resources.requests.memory and .cpu
```

---

## Monitoring and Observability

### Key Metrics to Monitor

```yaml
Application Metrics:
  - Request latency (p95, p99)
  - Error rate
  - Request throughput
  - Database connection pool

Kafka Metrics:
  - Consumer lag
  - Broker lag
  - Topic replication factor
  - Partition distribution

Kubernetes Metrics:
  - Pod CPU/Memory usage
  - Node CPU/Memory availability
  - Pod restart count
  - Network I/O
```

### Prometheus Queries

```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m])

# Latency p95
histogram_quantile(0.95, http_request_duration_seconds_bucket)

# Pod memory usage
container_memory_usage_bytes{namespace="default"}

# Kafka consumer lag
kafka_consumer_lag

# Node CPU usage
node_cpu_seconds_total
```

### Grafana Dashboards

Available dashboards (after adding Prometheus datasource):

1. **Kubernetes Cluster Monitoring**
   - Nodes: CPU, Memory, Disk
   - Pods: CPU, Memory, Network
   - Deployments: Replicas, Status

2. **Application Monitoring**
   - Request metrics
   - Error rates
   - Latency distribution

3. **Kafka Monitoring**
   - Broker metrics
   - Consumer lag
   - Topic health

4. **System Resources**
   - Node capacity
   - Storage usage
   - Network I/O

---

## Cleanup and Teardown

### Remove Specific Components

```bash
# Delete application deployments
kubectl delete deployment -n default backend frontend

# Delete ingress
kubectl delete ingress -n default todo-app-ingress

# Delete Kafka cluster
kubectl delete statefulset -n kafka kafka

# Delete monitoring stack
helm uninstall grafana -n monitoring
kubectl delete statefulset -n monitoring prometheus

# Delete NGINX Ingress
helm uninstall nginx-ingress -n ingress-nginx

# Delete cert-manager
helm uninstall cert-manager -n cert-manager
```

### Full Cluster Cleanup

```bash
# WARNING: This removes everything!

# Delete all namespaces (keeps system namespaces)
kubectl delete namespace default monitoring kafka ingress-nginx cert-manager

# Delete PVCs (if not auto-deleted)
kubectl delete pvc -A

# Delete LoadBalancer services (to release OCI IP)
kubectl delete svc -A --field-selector type=LoadBalancer
```

### OCI Resource Cleanup

```bash
source .env.oci

# Delete OKE cluster (via OCI console or CLI)
oci ce cluster delete --cluster-id $OCI_CLUSTER_ID --force

# Delete OCI resources
oci ce node-pool delete --node-pool-id $OCI_NODEPOOL_ID --force

# Delete block volumes (if not auto-deleted)
oci bv volume list --compartment-id $OCI_COMPARTMENT_ID \
  --query "data[*].id" | grep "todo-app"
```

---

## Success Criteria Checklist

- [ ] All namespaces created (5 total)
- [ ] NGINX Ingress deployed with LoadBalancer IP
- [ ] Cert-Manager installed with ClusterIssuer ready
- [ ] RBAC configured with service accounts
- [ ] Kafka cluster running (3 brokers + ZooKeeper)
- [ ] Backend service deployed (3 replicas running)
- [ ] Frontend service deployed (3 replicas running)
- [ ] Ingress rules configured with TLS
- [ ] Prometheus collecting metrics
- [ ] Grafana accessible with Prometheus datasource
- [ ] AlertManager configured with alert rules
- [ ] Network policies enforced
- [ ] Storage classes available and PVCs bound
- [ ] TLS certificates issued and auto-renewing
- [ ] All health checks passing
- [ ] Services accessible via LoadBalancer IP
- [ ] Logs accessible without secrets exposed
- [ ] Backups/snapshots working

---

## Performance Targets

### Response Times

- Frontend load: < 2 seconds
- API response (p95): < 500ms
- Database queries (p95): < 100ms
- Kafka message latency: < 1 second

### Resource Usage

- Backend pod CPU: 100-200m average
- Backend pod Memory: 128-256Mi average
- Frontend pod CPU: 50-100m average
- Frontend pod Memory: 64-128Mi average
- Kafka broker Memory: 512Mi-1Gi per broker

### Availability

- Uptime target: 99.9% (43 seconds downtime/month)
- Pod restart limit: 5 per day
- Error rate: < 1%
- LoadBalancer IP assignment: < 2 minutes

---

## Next Steps

### After Successful Deployment

1. **Configure Monitoring Dashboards**
   - Add custom dashboards to Grafana
   - Configure alert thresholds
   - Set up Slack/email notifications

2. **Deploy Applications**
   - Push todo-app images to OCIR
   - Deploy additional services
   - Configure database migrations

3. **Set Up CI/CD**
   - Configure GitHub Actions workflows
   - Set up automated deployments
   - Configure secrets management

4. **Document Operations**
   - Create runbooks for common tasks
   - Document troubleshooting procedures
   - Set up on-call rotation

5. **Security Hardening**
   - Implement additional network policies
   - Set up audit logging
   - Configure OCI Vault integration
   - Implement Pod Security Standards

---

## Support and Documentation

### Useful Commands Reference

```bash
# Cluster info
kubectl cluster-info
kubectl get nodes -o wide
kubectl get namespaces

# Pod management
kubectl get pods -A
kubectl describe pod -n <namespace> <pod>
kubectl logs -n <namespace> <pod>
kubectl exec -it -n <namespace> <pod> -- /bin/bash

# Service management
kubectl get svc -A
kubectl describe svc -n <namespace> <service>
kubectl get endpoints -n <namespace>

# Ingress management
kubectl get ingress -A
kubectl describe ingress -n <namespace> <ingress>

# Storage management
kubectl get pvc -A
kubectl get pv -A
kubectl describe pvc -n <namespace> <pvc>

# Monitoring
kubectl top nodes
kubectl top pods -A

# Events
kubectl get events -A --sort-by='.lastTimestamp'

# Resource quotas
kubectl describe resourcequota -n <namespace>

# Network policies
kubectl get networkpolicy -A
kubectl describe networkpolicy -n <namespace> <policy>
```

### Documentation Links

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [OCI Kubernetes Engine (OKE)](https://docs.oracle.com/en-us/iaas/Container-Engine-for-Kubernetes/latest/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [Cert-Manager Documentation](https://cert-manager.io/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Apache Kafka Documentation](https://kafka.apache.org/documentation/)

---

**Document Version**: 1.0
**Last Updated**: 2026-02-08
**Maintained By**: Cloud Architecture Team
