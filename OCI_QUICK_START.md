# OCI Deployment Quick Start Guide

**Estimated Time**: 30 minutes setup + 20 minutes waiting for infrastructure

## Prerequisites

Ensure you have the following installed and available:

- OCI CLI v3.0+ (`oci --version`)
- kubectl v1.28+ (`kubectl version --client`)
- helm v3.0+ (`helm version`)
- docker (`docker --version`)
- bash 4.0+
- Active OCI tenancy with sufficient quota

## Step 1: Gather OCI Credentials (5 minutes)

1. Log in to [Oracle Cloud Console](https://cloud.oracle.com/):
   - Navigate to **Profile** → **User settings**
   - Record your **User OCID** and **Tenancy OCID**

2. Create API signing key:
   - In **Profile** → **API Keys** → **Add API Key**
   - Click **Download Private Key** (save the .pem file)
   - Note the **Fingerprint**

3. Create auth token for container registry:
   - In **Profile** → **Auth Tokens** → **Generate Token**
   - Save the token value (shown once)

4. Note your OCI region (e.g., `us-phoenix-1`)

## Step 2: Configure OCI CLI (10 minutes)

1. Configure the OCI CLI:
   ```bash
   oci setup config
   ```

   When prompted, enter:
   - Tenancy OCID: `ocid1.tenancy.oc1...`
   - User OCID: `ocid1.user.oc1...`
   - Fingerprint: (from API key)
   - Path to private key: `/path/to/api_key.pem`
   - Default region: `us-phoenix-1`

2. Verify configuration:
   ```bash
   oci iam user get --user-id <USER_OCID>
   ```

3. Create environment file:
   ```bash
   cd /path/to/todo-app-Phase5
   cat > .env.oci << 'EOF'
   export OCI_TENANCY_OCID="ocid1.tenancy.oc1..."
   export OCI_USER_OCID="ocid1.user.oc1..."
   export OCI_FINGERPRINT="xx:xx:xx:..."
   export OCI_KEY_FILE="~/.oci/oci_api_key.pem"
   export OCI_REGION="us-phoenix-1"
   EOF
   source .env.oci
   ```

## Step 3: Deploy Infrastructure (30 minutes)

### Option A: Automated Deployment (Recommended)

```bash
# Make script executable
chmod +x scripts/oci-deployment.sh

# Deploy all components (infrastructure, cluster, apps, monitoring)
./scripts/oci-deployment.sh all

# Or deploy in phases:
./scripts/oci-deployment.sh infrastructure   # VCN, subnets, gateways
./scripts/oci-deployment.sh cluster          # OKE cluster + nodes
./scripts/oci-deployment.sh registry         # Container registry
./scripts/oci-deployment.sh kubernetes       # Ingress, cert-manager
./scripts/oci-deployment.sh apps             # Deploy services
./scripts/oci-deployment.sh monitoring       # Prometheus, Grafana
./scripts/oci-deployment.sh health           # Verify deployment
```

### Option B: Manual Step-by-Step

See `specs/6-oci-deployment/tasks.md` for detailed manual instructions.

## Step 4: Verify Deployment (5 minutes)

1. Check Kubernetes cluster:
   ```bash
   export KUBECONFIG=~/.kube/config-oci
   kubectl cluster-info
   kubectl get nodes
   ```

2. Check services:
   ```bash
   kubectl get pods -A
   kubectl get svc -A
   kubectl get ingress -A
   ```

3. Get load balancer IP:
   ```bash
   kubectl get svc -n ingress-nginx \
     nginx-ingress-ingress-nginx-controller \
     -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
   ```

4. Access applications (replace with your domain):
   - Frontend: `https://example.com`
   - Backend API: `https://api.example.com`
   - Grafana: `https://grafana.example.com` (user: admin)
   - Prometheus: `https://prometheus.example.com`

## Environment Configuration

### Required Environment Variables

```bash
# OCI Credentials
export OCI_TENANCY_OCID="ocid1.tenancy.oc1..."
export OCI_USER_OCID="ocid1.user.oc1..."
export OCI_FINGERPRINT="xx:xx:xx:..."
export OCI_KEY_FILE="~/.oci/oci_api_key.pem"
export OCI_REGION="us-phoenix-1"

# Application
export DATABASE_URL="postgresql://user:pass@host:5432/todo_db"
export KAFKA_BOOTSTRAP_SERVERS="kafka-0.kafka:9092,kafka-1.kafka:9092,kafka-2.kafka:9092"
export APP_DOMAIN="example.com"
```

### Optional Configuration

```bash
# OKE Cluster
export CLUSTER_NAME="todo-app-prod"
export K8S_VERSION="v1.28.0"
export NODE_COUNT=3
export NODE_SHAPE="VM.Standard.E4.Flex"
export NODE_OCPUS=2
export NODE_MEMORY=16

# Networking
export OCI_REGION="us-phoenix-1"
export VCN_CIDR="10.0.0.0/16"
export PUBLIC_SUBNET_CIDR="10.0.1.0/24"
export PRIVATE_SUBNET_CIDR="10.0.2.0/24"
```

## Accessing Applications

### Update DNS or Local Hosts

For local testing, add to `/etc/hosts` (or `C:\Windows\System32\drivers\etc\hosts` on Windows):

```
<LOAD_BALANCER_IP> example.com
<LOAD_BALANCER_IP> www.example.com
<LOAD_BALANCER_IP> api.example.com
<LOAD_BALANCER_IP> grafana.example.com
<LOAD_BALANCER_IP> prometheus.example.com
```

Or use DNS records:
```
example.com        A  <LOAD_BALANCER_IP>
www.example.com    A  <LOAD_BALANCER_IP>
api.example.com    A  <LOAD_BALANCER_IP>
grafana.example.com A <LOAD_BALANCER_IP>
prometheus.example.com A <LOAD_BALANCER_IP>
```

### Access URLs

- **Frontend**: https://example.com or https://www.example.com
- **Backend API**: https://api.example.com
- **Grafana Dashboard**: https://grafana.example.com (admin / changeme)
- **Prometheus**: https://prometheus.example.com (basic auth: admin / password)

## Monitoring and Observability

### Grafana Access

1. Get Grafana admin password:
   ```bash
   kubectl get secret -n monitoring grafana -o jsonpath="{.data.admin-password}" | base64 --decode
   ```

2. Access Grafana at `https://grafana.example.com`

3. Add Prometheus datasource:
   - URL: `http://prometheus:9090`
   - Access: `Server (default)`

4. Import dashboards:
   - ID 7249: Kubernetes Cluster Monitoring
   - ID 9513: Kafka Exporter

### Prometheus Queries

Common queries for monitoring:

```promql
# API Request Rate
rate(http_requests_total[5m])

# API Latency (p95)
histogram_quantile(0.95, http_request_duration_seconds_bucket)

# Pod Memory Usage
container_memory_usage_bytes{pod_name!=""}

# Kafka Consumer Lag
kafka_consumer_lag
```

## Troubleshooting

### Issue: Pods not starting

```bash
# Check pod logs
kubectl logs -n default deployment/backend

# Describe pod for events
kubectl describe pod <pod-name> -n default

# Check resource limits
kubectl top pods -A
```

### Issue: Ingress certificate not issued

```bash
# Check cert-manager logs
kubectl logs -n cert-manager deploy/cert-manager

# Check certificate status
kubectl describe certificate -n default
```

### Issue: Backend can't connect to Kafka

```bash
# Verify Kafka brokers are running
kubectl get pods -n kafka

# Test Kafka connectivity
kubectl run -it --rm debug --image=confluentinc/cp-kafka:7.4.0 \
  --restart=Never -- \
  kafka-broker-api-versions --bootstrap-server kafka-0.kafka:9092
```

### Issue: Database connection error

```bash
# Check database URL in secrets
kubectl get secret app-secrets -n default -o jsonpath='{.data.database-url}' | base64 -d

# Verify network connectivity to database
kubectl run -it --rm debug --image=busybox --restart=Never -- \
  sh -c 'nc -zv <database-host> 5432'
```

## Cost Optimization

### Scale Down for Development

```bash
# Reduce node count
oci ce node-pool update \
  --node-pool-id <NODEPOOL_ID> \
  --quantity-per-subnet 1

# Scale down pod replicas
kubectl scale deployment backend --replicas 1 -n default
kubectl scale deployment frontend --replicas 1 -n default
kubectl scale statefulset kafka --replicas 1 -n kafka
```

### Use Always Free Resources

- OKE cluster itself is free
- Use Always Free tier VM shapes if available
- Leverage OCI Container Registry (free)
- Leverage OCI Vault (free tier)

## Backup and Disaster Recovery

### Create Backups

```bash
# Backup Prometheus data
kubectl exec -n monitoring prometheus-0 -- \
  tar czf /tmp/prometheus-backup.tar.gz /prometheus

# Extract backup
kubectl cp monitoring/prometheus-0:/tmp/prometheus-backup.tar.gz ./backup/

# Create OCI Block Volume snapshot
oci bv volume create-backup-from-volume \
  --volume-id <VOLUME_ID> \
  --display-name "prometheus-backup-$(date +%Y%m%d)"
```

### Restore from Backup

```bash
# Delete PVC to trigger volume recreation
kubectl delete pvc prometheus-pvc -n monitoring

# Wait for new PVC to be created (or restore from snapshot)
kubectl get pvc -n monitoring

# Verify data
kubectl exec -n monitoring prometheus-0 -- ls -la /prometheus
```

## Cleanup and Teardown

### Delete Kubernetes Resources

```bash
# Delete all resources
kubectl delete -f k8s/ --recursive

# Delete namespaces
kubectl delete namespace monitoring kafka ingress-nginx cert-manager
```

### Delete OCI Infrastructure

```bash
# Delete OKE cluster (this may take 10-15 minutes)
oci ce cluster delete --cluster-id <CLUSTER_ID> --force

# Wait for cluster deletion
while oci ce cluster get --cluster-id <CLUSTER_ID> 2>/dev/null; do sleep 30; done

# Delete VCN (this deletes all subnets, gateways, etc.)
oci network vcn delete --vcn-id <VCN_ID> --force

# Delete other resources
oci iam auth-token delete --user-id <USER_OCID> --auth-token-id <TOKEN_ID>
```

### Cost Cleanup Verification

```bash
# List remaining resources in compartment
oci ce cluster list --compartment-id <COMPARTMENT_ID>
oci network vcn list --compartment-id <COMPARTMENT_ID>
oci compute instance list --compartment-id <COMPARTMENT_ID>
```

## Additional Resources

- [OCI Documentation](https://docs.oracle.com/)
- [OCI CLI Reference](https://docs.oracle.com/en-us/iaas/tools/oci-cli/latest/oci_cli_docs/)
- [OKE Documentation](https://docs.oracle.com/en-us/iaas/Content/ContEng/home.htm)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

## Support and Escalation

If you encounter issues:

1. Check logs: `./scripts/oci-deployment.sh logs`
2. Verify configuration: Review `.env.oci` and manifests
3. Check OCI quotas: OCI Console → Limits, Quotas and Usage
4. Review Kubernetes events: `kubectl describe nodes`, `kubectl describe pods`
5. Contact OCI support for infrastructure issues
6. Check GitHub issues for application-specific problems

---

**Last Updated**: 2026-02-07
**Support**: See PHASE_6_INFRASTRUCTURE_GUIDE.md for detailed information
