# PHASE 4: Oracle Cloud OKE Deployment - Implementation Roadmap

**Document Version**: 1.0
**Date**: 2026-02-07
**Status**: Ready for Execution
**Total Duration**: 8-10 hours

---

## EXECUTIVE SUMMARY

Phase 4 provides complete infrastructure-as-code and automation for deploying the todo-app to Oracle Cloud Infrastructure (OKE). This roadmap guides you through all 5 parts in sequence, with clear success criteria and troubleshooting procedures.

**What You'll Get**:
- Production-ready OKE cluster
- Automated CI/CD pipeline with GitHub Actions
- Comprehensive monitoring and observability
- Full infrastructure-as-code automation
- Cost-free deployment (Always-Free tier eligible)

---

## QUICK START TIMELINE

```
Part A: OKE Setup           30-40 minutes
  ├─ VCN creation           5-10 minutes
  ├─ OKE cluster            10-15 minutes
  └─ kubectl config         5 minutes

Part B: Infrastructure      30 minutes
  ├─ Dapr deployment        5 minutes
  ├─ Kafka setup            10 minutes
  └─ PostgreSQL             10 minutes

Part C: Application Deploy  20 minutes
  ├─ Push images            10 minutes
  └─ Deploy services        10 minutes

Part D: CI/CD Pipeline      20 minutes
  ├─ GitHub secrets         10 minutes
  └─ Workflow testing       10 minutes

Part E: Monitoring          20 minutes
  ├─ Prometheus            5 minutes
  ├─ Grafana               5 minutes
  └─ Dashboards            10 minutes

Testing & Validation        2-3 hours
  ├─ Health checks
  ├─ Performance tests
  └─ Failure scenarios

Documentation               1-2 hours
  ├─ Runbooks
  ├─ Troubleshooting
  └─ Best practices

TOTAL: 8-10 hours
```

---

## PART A: OKE CLUSTER SETUP (30-40 minutes)

### Objectives
- [ ] Create Virtual Cloud Network (VCN) with public/private subnets
- [ ] Provision OKE Kubernetes cluster
- [ ] Configure kubectl access
- [ ] Verify cluster connectivity

### Deliverables

**Scripts**:
- `scripts/01-create-vcn.sh` - VCN and networking setup
- `scripts/02-create-oke-cluster.sh` - OKE cluster provisioning
- `scripts/03-configure-kubeconfig.sh` - kubectl configuration

**Documentation**:
- `docs/PART-A-OKE-SETUP-GUIDE.md` - Step-by-step guide

**Configuration Files**:
- `~/oci-env.sh` - Environment variables
- `~/oke-config.env` - Resource IDs

### Execution Steps

#### Step 1: Prepare Environment (5 minutes)

```bash
# 1. Create environment file
cat > ~/oci-env.sh << 'EOF'
export OCI_TENANCY_ID="ocid1.tenancy.oc1..."
export OCI_USER_ID="ocid1.user.oc1..."
export OCI_FINGERPRINT="xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx"
export OCI_REGION="us-phoenix-1"
export OCI_COMPARTMENT_ID="ocid1.compartment.oc1..."

# Network Configuration
export VCN_NAME="todo-app-vcn"
export VCN_CIDR="10.0.0.0/16"
export PUBLIC_SUBNET_CIDR="10.0.1.0/24"
export PRIVATE_SUBNET_CIDR="10.0.2.0/24"

# OKE Configuration
export CLUSTER_NAME="todo-app-cluster"
export CLUSTER_VERSION="v1.27.2"
export NODE_SHAPE="VM.Standard.E4.Flex"
export NODE_OCPU=1
export NODE_MEMORY=8
export INITIAL_NODE_COUNT=1
EOF

# 2. Source environment
source ~/oci-env.sh

# 3. Verify OCI CLI
oci --version
oci session validate
```

#### Step 2: Create VCN (5-10 minutes)

```bash
# Run VCN creation script
bash scripts/01-create-vcn.sh

# Expected output:
# [SUCCESS] VCN Created: ocid1.vcn.oc1...
# [SUCCESS] Internet Gateway Created: ocid1.internetgateway.oc1...
# [SUCCESS] Public Subnet Created: ocid1.subnet.oc1...
# [SUCCESS] Private Subnet Created: ocid1.subnet.oc1...
```

#### Step 3: Create OKE Cluster (10-15 minutes)

```bash
# Run cluster creation script
bash scripts/02-create-oke-cluster.sh

# Expected output:
# [INFO] Creating OKE Cluster (this may take 5-10 minutes)...
# [SUCCESS] OKE Cluster Created: ocid1.cluster.oc1...
# [SUCCESS] Node Pool Created: ocid1.nodepool.oc1...
# [SUCCESS] Cluster is ACTIVE
# [SUCCESS] Node Pool is ACTIVE

# Monitor in OCI Console:
# Container Clusters > Clusters > todo-app-cluster
# Status should change from CREATING to ACTIVE
```

#### Step 4: Configure kubectl (5 minutes)

```bash
# Run kubeconfig configuration
bash scripts/03-configure-kubeconfig.sh

# Expected output:
# [SUCCESS] Kubeconfig created: /home/user/.kube/config
# [INFO] kubectl cluster-info successful
# [SUCCESS] Nodes are Ready: 1/1
# [SUCCESS] System pods running: 12/14

# Verify connectivity
kubectl cluster-info
kubectl get nodes
kubectl get pods -n kube-system
```

### Success Criteria - Part A

- [x] VCN created and in AVAILABLE state
- [x] Internet Gateway attached to VCN
- [x] Public subnet created (10.0.1.0/24)
- [x] Private subnet created (10.0.2.0/24)
- [x] OKE cluster in ACTIVE state
- [x] Node pool in ACTIVE state
- [x] Nodes in Ready state
- [x] kubectl commands working
- [x] Configuration saved to files

### Troubleshooting - Part A

**Issue**: "Insufficient privileges" error
```bash
# Solution: Check OCI policies
oci iam policy list --compartment-id $OCI_COMPARTMENT_ID
# Ensure you have "Manage clusters" and "Manage virtual cloud networks" policies
```

**Issue**: OKE cluster creation timeout
```bash
# Solution: Monitor in OCI Console
# May take 10-15 minutes
# Check for error messages in cluster details
```

**Issue**: kubectl not connecting
```bash
# Solution: Recreate kubeconfig
rm ~/.kube/config
oci ce cluster create-kubeconfig --cluster-id $CLUSTER_ID --file ~/.kube/config
```

---

## PART B: INFRASTRUCTURE DEPLOYMENT (30 minutes)

### Objectives
- [ ] Deploy Dapr control plane
- [ ] Deploy Kafka cluster
- [ ] Deploy PostgreSQL database
- [ ] Configure networking and security
- [ ] Verify all components operational

### Deliverables

**Kubernetes Manifests**:
- `k8s/oci/namespace.yaml` - Namespaces and RBAC
- `k8s/oci/registry-secret.yaml` - Docker registry credentials
- `k8s/oci/storage-class.yaml` - OCI Block Volume storage
- `k8s/oci/dapr-config.yaml` - Dapr components
- `k8s/oci/kafka-setup.yaml` - Kafka operator and cluster
- `k8s/oci/postgresql.yaml` - Database deployment

**Documentation**:
- `docs/PART-B-INFRASTRUCTURE-GUIDE.md` - Deployment procedures

### Execution Steps

#### Step 1: Create Namespaces (2 minutes)

```bash
# Apply namespace configuration
kubectl apply -f k8s/oci/namespace.yaml

# Verify
kubectl get namespaces
# Expected: default, monitoring, kafka, ingress-nginx, cert-manager
```

#### Step 2: Deploy Dapr (5 minutes)

```bash
# Install Dapr
dapr init -k --wait

# Verify installation
kubectl get pods -n dapr-system

# Expected pods:
# - dapr-dashboard
# - dapr-operator
# - dapr-placement
# - dapr-sentry
# - dapr-sidecar-injector
```

#### Step 3: Deploy Kafka (10 minutes)

```bash
# Install Strimzi operator
kubectl apply -f 'https://strimzi.io/install/latest?namespace=kafka'

# Wait for operator to be ready
kubectl wait --for=condition=ready pod -l name=strimzi-cluster-operator -n kafka --timeout=60s

# Create Kafka cluster
kubectl apply -f k8s/kafka/kafka-cluster.yaml

# Wait for Kafka brokers
kubectl wait --for=condition=Ready pod -l app.kubernetes.io/name=kafka -n kafka --timeout=600s

# Verify
kubectl get kafka -n kafka
kubectl get pods -n kafka
```

#### Step 4: Deploy PostgreSQL (10 minutes)

```bash
# Create storage for PostgreSQL
kubectl apply -f k8s/oci/storage-class.yaml

# Deploy PostgreSQL
kubectl apply -f k8s/manifests/postgresql-deployment.yaml

# Wait for pod to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n default --timeout=300s

# Verify
kubectl get pvc -n default
kubectl get pod -l app=postgres -n default
```

### Success Criteria - Part B

- [x] All namespaces created
- [x] Dapr control plane running
- [x] Dapr sidecar injection working
- [x] Kafka cluster operational
- [x] PostgreSQL pod running
- [x] PVCs bound to volumes
- [x] Services discoverable via DNS
- [x] Network policies in place

### Troubleshooting - Part B

**Issue**: Kafka brokers stuck in pending state
```bash
# Check node resources
kubectl top nodes
kubectl describe nodes

# May need to increase node pool size
# If memory/CPU exhausted, scale down other resources
```

**Issue**: PostgreSQL pod won't start
```bash
# Check PVC binding
kubectl get pvc -n default
# If stuck, delete PVC and re-create

# Check pod logs
kubectl logs -l app=postgres -n default

# Check storage class
kubectl get storageclass
```

---

## PART C: APPLICATION DEPLOYMENT (20 minutes)

### Objectives
- [ ] Push Docker images to OCIR
- [ ] Create registry secrets
- [ ] Deploy microservices
- [ ] Configure service mesh
- [ ] Set up ingress for external access

### Deliverables

**Scripts**:
- `scripts/04-push-images-to-ocir.sh` - Image push automation
- `scripts/05-deploy-applications.sh` - Application deployment

**Kubernetes Manifests**:
- `k8s/oci/registry-secret.yaml` - Docker registry credentials
- `k8s/deployments/chat-api.yaml` - Chat API deployment
- `k8s/deployments/notification-service.yaml` - Notification Service
- `k8s/deployments/recurring-task-service.yaml` - Recurring Task Service
- `k8s/oci/ingress.yaml` - Ingress configuration

**Documentation**:
- `docs/PART-C-DEPLOYMENT-GUIDE.md` - Application deployment guide

### Execution Steps

#### Step 1: Create OCIR Registry (2 minutes)

```bash
# List repositories
oci artifacts repository list --compartment-id $OCI_COMPARTMENT_ID

# Create if needed (via OCI Console)
# Container Registry > Repositories > Create Repository
# Name: todo-app
# Visibility: Private
```

#### Step 2: Generate Auth Token (2 minutes)

```bash
# Create auth token (do this in OCI Console)
# User Settings > Auth Tokens > Generate Token
# Name: github-actions
# Save the token securely

# Or via CLI:
oci iam auth-token create --user-id $OCI_USER_ID \
  --description "GitHub Actions deployment"
```

#### Step 3: Build and Push Images (10 minutes)

```bash
# Set variables
export OCIR_REGION="phx"
export OCIR_USERNAME="mynamespace/your.email@example.com"
export OCIR_AUTH_TOKEN="your-auth-token"

# Run push script
bash scripts/04-push-images-to-ocir.sh

# Or manually:
docker login phx.ocir.io -u $OCIR_USERNAME -p $OCIR_AUTH_TOKEN

# Build and push each service
for SERVICE in chat-api notification-service recurring-task-service; do
  docker build -t phx.ocir.io/mynamespace/$SERVICE:latest -f $SERVICE/Dockerfile .
  docker push phx.ocir.io/mynamespace/$SERVICE:latest
done
```

#### Step 4: Create Registry Secret (2 minutes)

```bash
# Create docker config
kubectl create secret docker-registry ocir-secret \
  --docker-server=phx.ocir.io \
  --docker-username=$OCIR_USERNAME \
  --docker-password=$OCIR_AUTH_TOKEN \
  --docker-email=your.email@example.com \
  -n default
```

#### Step 5: Deploy Applications (4 minutes)

```bash
# Deploy each service
kubectl apply -f k8s/deployments/chat-api.yaml
kubectl apply -f k8s/deployments/notification-service.yaml
kubectl apply -f k8s/deployments/recurring-task-service.yaml

# Wait for deployments
kubectl rollout status deployment/chat-api -n default --timeout=5m
kubectl rollout status deployment/notification-service -n default --timeout=5m
kubectl rollout status deployment/recurring-task-service -n default --timeout=5m

# Verify
kubectl get deployments -n default
kubectl get pods -n default
```

### Success Criteria - Part C

- [x] Images built successfully
- [x] Images pushed to OCIR
- [x] Registry secret created
- [x] All pods running
- [x] All replicas ready
- [x] Service endpoints responding
- [x] Dapr sidecar injected
- [x] Ingress rules configured

### Troubleshooting - Part C

**Issue**: Images not found in OCIR
```bash
# List images in registry
oci artifacts container image list --repository-id <REPO_ID> --compartment-id $OCI_COMPARTMENT_ID

# Verify push completed
docker push phx.ocir.io/mynamespace/chat-api:latest
```

**Issue**: ImagePullBackOff error
```bash
# Check registry secret
kubectl get secret ocir-secret -n default -o yaml

# Check pod events
kubectl describe pod <pod-name> -n default

# Verify credentials
echo -n "USERNAME:PASSWORD" | base64
```

---

## PART D: CI/CD PIPELINE (20 minutes)

### Objectives
- [ ] Create GitHub Actions workflow
- [ ] Configure OCI authentication secrets
- [ ] Set up automated image builds
- [ ] Implement deployment automation
- [ ] Test health checks and rollback

### Deliverables

**GitHub Workflow**:
- `.github/workflows/deploy-oke.yaml` - Main CI/CD pipeline

**Documentation**:
- `docs/PART-D-CICD-GUIDE.md` - Workflow setup guide

### Execution Steps

#### Step 1: Prepare Secrets (5 minutes)

```bash
# Gather required information
echo "OCI_TENANCY_ID: $OCI_TENANCY_ID"
echo "OCI_USER_ID: $OCI_USER_ID"
echo "OCI_FINGERPRINT: $OCI_FINGERPRINT"
echo "OCI_REGION: $OCI_REGION"
echo "OCIR_NAMESPACE: mynamespace"
echo "OCIR_USERNAME: mynamespace/your.email@example.com"

# Encode kubeconfig
base64 -w 0 ~/.kube/config > /tmp/kubeconfig.b64
cat /tmp/kubeconfig.b64
```

#### Step 2: Add GitHub Secrets (5 minutes)

Go to GitHub repository:
1. Settings > Secrets and variables > Actions
2. Click "New repository secret"
3. Add each secret:

```
OCI_TENANCY_ID
OCI_USER_ID
OCI_FINGERPRINT
OCI_REGION
OCI_PRIVATE_KEY (with BEGIN/END lines)
OCIR_NAMESPACE
OCIR_USERNAME
OCIR_AUTH_TOKEN
OKE_KUBECONFIG (base64-encoded)
```

#### Step 3: Test Workflow (10 minutes)

```bash
# Option 1: Manual trigger
# 1. Go to GitHub Actions tab
# 2. Select "Deploy to OKE" workflow
# 3. Click "Run workflow" button
# 4. Follow execution

# Option 2: Push to trigger
# 1. Make small code change
# 2. git add, commit, push
# 3. Watch Actions tab for workflow execution
```

### Success Criteria - Part D

- [x] All secrets configured in GitHub
- [x] Workflow file present and valid
- [x] Manual workflow trigger succeeds
- [x] Images built in <5 minutes
- [x] Images pushed to OCIR
- [x] Deployment to OKE succeeds
- [x] Health checks pass
- [x] Rollout status verified
- [x] Automatic triggers work

### Troubleshooting - Part D

**Issue**: Workflow timeout during build
```bash
# Check Docker build cache
# GitHub > Actions > Caches
# May need to clear cache if corrupted
```

**Issue**: Image push fails
```bash
# Verify OCIR credentials in secrets
# Test locally:
docker login phx.ocir.io -u $OCIR_USERNAME -p $OCIR_AUTH_TOKEN
docker push phx.ocir.io/namespace/image:tag
```

---

## PART E: MONITORING & LOGGING (20 minutes)

### Objectives
- [ ] Deploy Prometheus for metrics
- [ ] Configure Grafana dashboards
- [ ] Set up alerting rules
- [ ] Configure OCI Logging Service
- [ ] Create operational dashboards

### Deliverables

**Kubernetes Manifests**:
- `k8s/monitoring/prometheus.yaml` - Prometheus deployment
- `k8s/monitoring/grafana.yaml` - Grafana deployment
- `k8s/monitoring/alert-rules.yaml` - Alert rules
- `k8s/monitoring/dashboards/` - Dashboard definitions

**Documentation**:
- `docs/PART-E-MONITORING-GUIDE.md` - Monitoring setup
- `docs/RUNBOOKS/` - Operational procedures

### Execution Steps

#### Step 1: Deploy Prometheus (5 minutes)

```bash
# Apply Prometheus configuration
kubectl apply -f k8s/monitoring/prometheus.yaml

# Wait for pod
kubectl wait --for=condition=ready pod -l app=prometheus -n monitoring --timeout=300s

# Port forward to verify
kubectl port-forward -n monitoring svc/prometheus 9090:9090 &

# Access http://localhost:9090
# Check Status > Targets
```

#### Step 2: Deploy Grafana (5 minutes)

```bash
# Apply Grafana configuration
kubectl apply -f k8s/monitoring/grafana.yaml

# Wait for pod
kubectl wait --for=condition=ready pod -l app=grafana -n monitoring --timeout=300s

# Port forward to verify
kubectl port-forward -n monitoring svc/grafana 3000:3000 &

# Access http://localhost:3000
# Login: admin / admin123
# Add Prometheus datasource: http://prometheus:9090
```

#### Step 3: Create Dashboards (5 minutes)

In Grafana:
1. Click **+** (Create) > **Import**
2. Import Kubernetes dashboard (ID: 6417)
3. Create custom application dashboard:
   - Panel: Pod count
   - Panel: Memory usage
   - Panel: CPU usage
   - Panel: Request rate
   - Panel: Error rate

#### Step 4: Configure Alerts (3 minutes)

Already configured in Prometheus ConfigMap:
- Pod down alerts
- High memory/CPU alerts
- Database connection errors
- API error rate alerts

#### Step 5: Setup OCI Logging (2 minutes)

```bash
# Create log group in OCI Console
# Logging > Log Groups > Create Log Group
# Name: todo-app-logs
# Compartment: your-compartment

# View logs
# Logging > Log Groups > todo-app-logs > Logs
```

### Success Criteria - Part E

- [x] Prometheus pod running
- [x] Prometheus scraping all targets
- [x] Grafana pod running
- [x] Grafana datasource connected
- [x] Dashboards showing metrics
- [x] Alerts configured
- [x] AlertManager running
- [x] OCI Logging receiving logs
- [x] Metrics retention configured

### Troubleshooting - Part E

**Issue**: Prometheus targets DOWN
```bash
# Check pod annotations
kubectl get pods -A -o yaml | grep -A 5 "prometheus.io"

# Verify service discovery
kubectl logs -n monitoring -l app=prometheus -f
```

**Issue**: Grafana no data in dashboards
```bash
# Check datasource connection
# Grafana > Configuration > Data Sources > Test

# Verify Prometheus is healthy
# Prometheus > Status > Runtime & Build Info
```

---

## TESTING & VALIDATION (2-3 hours)

### Health Checks

```bash
# 1. Cluster Health
kubectl cluster-info
kubectl get nodes -o wide
kubectl top nodes

# 2. Application Health
kubectl get deployments -n default
kubectl get pods -n default
kubectl get svc -n default

# 3. Database Connectivity
kubectl run -it --rm debug --image=postgres:latest --restart=Never -- \
  psql -h postgres:5432 -U postgres -c "SELECT 1"

# 4. Kafka Connectivity
kubectl run -it --rm debug --image=confluentinc/cp-kafka:7.0.0 --restart=Never -- \
  kafka-broker-api-versions.sh --bootstrap-server kafka-cluster-kafka-bootstrap:9092

# 5. Service-to-Service Communication
kubectl run -it --rm debug --image=busybox:latest --restart=Never -- \
  wget -O- http://chat-api:8000/health
```

### Performance Tests

```bash
# Load testing
kubectl run -it --rm load-test --image=grafana/k6:latest --restart=Never -- run - << 'EOF'
import http from 'k6/http';
import { check } from 'k6';

export let options = {
  vus: 10,
  duration: '30s',
};

export default function() {
  let res = http.get('http://chat-api:8000/health');
  check(res, {
    'status is 200': (r) => r.status === 200,
  });
}
EOF
```

### Failover Testing

```bash
# Kill a pod and watch recovery
kubectl delete pod -l app=chat-api -n default

# Watch pod restart
kubectl get pods -l app=chat-api -n default --watch

# Check ReplicaSet
kubectl get rs -l app=chat-api -n default
```

---

## COST ANALYSIS

### Always-Free Tier Resources

| Resource | Quantity | Cost |
|----------|----------|------|
| OKE Cluster Master | 1 | FREE |
| Worker Nodes (4 OCPU) | 1-2 | FREE |
| Container Registry | 10GB | FREE |
| Object Storage | 20GB | FREE |
| Monitoring | 1000 metrics | FREE |
| Logging | 10GB/month | FREE |
| **Total** | | **FREE** |

### Recommendations

**Development/Staging**:
- Use Always-Free tier
- 1 node with 1 OCPU
- No backups needed
- Cost: $0

**Production**:
- 2-3 nodes with 2-4 OCPUs
- Managed database (Database VM)
- Daily backups
- Additional monitoring
- Estimated cost: $50-100/month

---

## NEXT STEPS AFTER DEPLOYMENT

### Week 1
1. Monitor application performance
2. Review Prometheus metrics
3. Test failure scenarios
4. Validate backup procedures
5. Document operational procedures

### Week 2
1. Implement scaling policies
2. Configure autoscaling based on metrics
3. Optimize resource allocation
4. Review cost usage
5. Plan capacity for growth

### Ongoing
1. Review and update dashboards
2. Tune alert thresholds
3. Implement SLOs and SLIs
4. Regular backup testing
5. Security audits and patching

---

## SUPPORT & RESOURCES

### Documentation
- Phase 4 Main: `PHASE-4-OCI-DEPLOYMENT-PLAN.md`
- Part A Guide: `docs/PART-A-OKE-SETUP-GUIDE.md`
- Part B Guide: `docs/PART-B-INFRASTRUCTURE-GUIDE.md`
- Part C Guide: `docs/PART-C-DEPLOYMENT-GUIDE.md`
- Part D Guide: `docs/PART-D-CICD-GUIDE.md`
- Part E Guide: `docs/PART-E-MONITORING-GUIDE.md`

### External Resources
- [OCI OKE Documentation](https://docs.oracle.com/en-us/iaas/oke/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Dapr Documentation](https://dapr.io/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

### Support Channels
- OCI Support: https://support.oracle.com
- Kubernetes Community: https://kubernetes.io/community/
- Stack Overflow: Tag [kubernetes], [oracle-cloud], [github-actions]

---

## CHECKLIST

### Pre-Deployment
- [ ] OCI account with Always-Free tier
- [ ] OCI CLI installed and configured
- [ ] kubectl installed
- [ ] GitHub repository created
- [ ] Docker installed (for building images)
- [ ] Budget approval (if using paid resources)

### Deployment
- [ ] Part A: OKE cluster created
- [ ] Part B: Infrastructure deployed
- [ ] Part C: Applications deployed
- [ ] Part D: CI/CD pipeline configured
- [ ] Part E: Monitoring deployed

### Validation
- [ ] All pods running
- [ ] All services healthy
- [ ] kubectl commands working
- [ ] Monitoring dashboards showing data
- [ ] CI/CD workflow successful
- [ ] Health checks passing

### Post-Deployment
- [ ] Backups configured
- [ ] Alerts tested
- [ ] Runbooks documented
- [ ] Team trained on operations
- [ ] Cost optimization reviewed
- [ ] Security audit completed

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Status**: Ready for Execution
**Next Review**: Post-deployment validation
**Maintained By**: Cloud Infrastructure Team
