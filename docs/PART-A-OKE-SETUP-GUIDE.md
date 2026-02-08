# PART A: Oracle Cloud OKE Setup Guide

**Duration**: 30-40 minutes
**Complexity**: Intermediate
**Prerequisites**: OCI account, OCI CLI installed

---

## OVERVIEW

This guide walks you through provisioning a production-ready OKE (Oracle Kubernetes Engine) cluster on the Always-Free tier. We'll create:

1. Virtual Cloud Network (VCN) with public/private subnets
2. Internet Gateway for external connectivity
3. OKE Kubernetes cluster (master fully managed)
4. Node pool with flexible shape instances
5. kubectl access and validation

**Estimated Cost**: FREE (Always-Free tier)

---

## PREREQUISITES VERIFICATION

Before starting, verify you have all prerequisites installed:

### Step 1: Verify OCI CLI Installation

```bash
oci --version
```

Expected output:
```
Oracle Cloud Infrastructure CLI, version 3.27.0
Python 3.11.0
```

**Install if missing**:
- Windows/Mac/Linux: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm

### Step 2: Verify OCI CLI Configuration

```bash
oci session validate
```

Expected output:
```
{
  "configuration_file_status": "valid",
  "profile": "DEFAULT",
  ...
}
```

**Configure if needed**:
```bash
oci setup config
```

### Step 3: Verify kubectl Installation

```bash
kubectl version --client
```

Expected output:
```
Client Version: v1.27.2
```

**Install if missing**: https://kubernetes.io/docs/tasks/tools/

### Step 4: List Your Compartments

```bash
oci iam compartment list --all
```

Note the compartment ID where you want to create resources.

---

## STEP 1: PREPARE ENVIRONMENT (5 minutes)

### 1.1 Set Environment Variables

Create a file `~/oci-env.sh` with your configuration:

```bash
#!/bin/bash

# OCI Configuration
export OCI_TENANCY_ID="ocid1.tenancy.oc1..xxxxx"
export OCI_USER_ID="ocid1.user.oc1..xxxxx"
export OCI_FINGERPRINT="xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx"
export OCI_REGION="us-phoenix-1"
export OCI_COMPARTMENT_ID="ocid1.compartment.oc1..xxxxx"

# Network Configuration
export VCN_NAME="todo-app-vcn"
export VCN_CIDR="10.0.0.0/16"
export PUBLIC_SUBNET_CIDR="10.0.1.0/24"
export PRIVATE_SUBNET_CIDR="10.0.2.0/24"
export PUBLIC_SUBNET_NAME="public-subnet"
export PRIVATE_SUBNET_NAME="private-subnet"

# OKE Configuration
export CLUSTER_NAME="todo-app-cluster"
export CLUSTER_VERSION="v1.27.2"
export NODE_SHAPE="VM.Standard.E4.Flex"
export NODE_OCPU=1
export NODE_MEMORY=8
export INITIAL_NODE_COUNT=1
export MAX_NODE_COUNT=2

# Application Configuration
export APP_NAMESPACE="default"
export MONITORING_NAMESPACE="monitoring"
export KAFKA_NAMESPACE="kafka"

# Paths
export SCRIPTS_DIR="$HOME/oke-scripts"
export KUBECONFIG="$HOME/.kube/config"
```

### 1.2 Source Environment Variables

```bash
source ~/oci-env.sh
```

### 1.3 Verify Configuration

```bash
echo "Compartment: $OCI_COMPARTMENT_ID"
echo "Region: $OCI_REGION"
echo "Cluster Name: $CLUSTER_NAME"
```

---

## STEP 2: CREATE VIRTUAL CLOUD NETWORK (5-10 minutes)

### 2.1 Create VCN

```bash
echo "Creating VCN: $VCN_NAME with CIDR $VCN_CIDR..."

VCN_RESPONSE=$(oci network vcn create \
  --cidr-block "$VCN_CIDR" \
  --display-name "$VCN_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE)

VCN_ID=$(echo "$VCN_RESPONSE" | jq -r '.data.id')
echo "VCN Created: $VCN_ID"
```

### 2.2 Create Internet Gateway

```bash
echo "Creating Internet Gateway..."

IGW_RESPONSE=$(oci network internet-gateway create \
  --vcn-id "$VCN_ID" \
  --is-enabled true \
  --display-name "todo-app-igw" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE)

IGW_ID=$(echo "$IGW_RESPONSE" | jq -r '.data.id')
echo "Internet Gateway Created: $IGW_ID"
```

### 2.3 Update Default Route Table

```bash
echo "Updating route table to route to Internet Gateway..."

ROUTE_TABLE=$(oci network route-table list \
  --vcn-id "$VCN_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'data[0].id' \
  --raw-output)

echo "Route Table: $ROUTE_TABLE"

oci network route-table update \
  --rt-id "$ROUTE_TABLE" \
  --route-rules '[{"cidrBlock":"0.0.0.0/0","networkEntityId":"'$IGW_ID'"}]' \
  --force
```

### 2.4 Create Public Subnet

```bash
echo "Creating public subnet: $PUBLIC_SUBNET_CIDR..."

PUBLIC_SUBNET_RESPONSE=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PUBLIC_SUBNET_CIDR" \
  --display-name "$PUBLIC_SUBNET_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE)

PUBLIC_SUBNET_ID=$(echo "$PUBLIC_SUBNET_RESPONSE" | jq -r '.data.id')
echo "Public Subnet Created: $PUBLIC_SUBNET_ID"
```

### 2.5 Create Private Subnet

```bash
echo "Creating private subnet: $PRIVATE_SUBNET_CIDR..."

PRIVATE_SUBNET_RESPONSE=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PRIVATE_SUBNET_CIDR" \
  --display-name "$PRIVATE_SUBNET_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --prohibit-public-ip-on-instance true \
  --wait-for-state AVAILABLE)

PRIVATE_SUBNET_ID=$(echo "$PRIVATE_SUBNET_RESPONSE" | jq -r '.data.id')
echo "Private Subnet Created: $PRIVATE_SUBNET_ID"
```

### 2.6 Verify Network Setup

```bash
echo "=== VCN Summary ==="
echo "VCN ID: $VCN_ID"
echo "IGW ID: $IGW_ID"
echo "Public Subnet ID: $PUBLIC_SUBNET_ID"
echo "Private Subnet ID: $PRIVATE_SUBNET_ID"

# Display network details
oci network vcn get --vcn-id "$VCN_ID"
```

Expected output shows VCN in AVAILABLE state.

---

## STEP 3: CREATE OKE CLUSTER (10-15 minutes)

### 3.1 Create Kubernetes Cluster

This is the longest step. The cluster will be created with managed master (no charges for master).

```bash
echo "Creating OKE Cluster: $CLUSTER_NAME..."
echo "This may take 5-10 minutes..."

CLUSTER_RESPONSE=$(oci ce cluster create \
  --name "$CLUSTER_NAME" \
  --kubernetes-version "$CLUSTER_VERSION" \
  --vcn-id "$VCN_ID" \
  --kubernetes-network-config \
    "{\"serviceLbSubnetIds\":[\"$PUBLIC_SUBNET_ID\"]}" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE)

CLUSTER_ID=$(echo "$CLUSTER_RESPONSE" | jq -r '.data.id')
echo "Cluster Created: $CLUSTER_ID"
```

**What's happening**:
- OCI creates managed Kubernetes master nodes (you pay nothing for these)
- Configures service load balancer in public subnet
- Sets up networking and security policies

### 3.2 Monitor Cluster Creation

While waiting, you can check progress:

```bash
oci ce cluster get --cluster-id "$CLUSTER_ID"
```

Expected states:
- CREATING (wait)
- ACTIVE (ready to proceed)

### 3.3 Create Node Pool

After cluster reaches ACTIVE state, create the worker node pool:

```bash
echo "Creating Node Pool..."

NODE_POOL_RESPONSE=$(oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --name "worker-pool" \
  --kubernetes-version "$CLUSTER_VERSION" \
  --node-shape "$NODE_SHAPE" \
  --node-shape-config "{\"ocpus\":$NODE_OCPU,\"memory_in_gbs\":$NODE_MEMORY}" \
  --initial-node-labels "workload=app" \
  --subnet-ids "[\"$PRIVATE_SUBNET_ID\"]" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE)

NODE_POOL_ID=$(echo "$NODE_POOL_RESPONSE" | jq -r '.data.id')
echo "Node Pool Created: $NODE_POOL_ID"
```

**Configuration breakdown**:
- Shape: VM.Standard.E4.Flex (flexible shape, cheaper)
- OCPUs: 1 (adjust if needed)
- Memory: 8GB (adjust if needed)
- Placement: Private subnet (more secure)
- Count: 1 initial (can auto-scale)

### 3.4 Scale Node Pool

Wait for nodes to become ACTIVE:

```bash
echo "Waiting for nodes to be ACTIVE..."
while true; do
  STATUS=$(oci ce node-pool get --node-pool-id "$NODE_POOL_ID" | jq -r '.data.lifecycle-state')
  echo "Status: $STATUS"
  if [ "$STATUS" = "ACTIVE" ]; then
    break
  fi
  sleep 30
done

echo "Node Pool is ACTIVE"
```

### 3.5 Verify Cluster Status

```bash
# Get cluster details
oci ce cluster get --cluster-id "$CLUSTER_ID"

# List node pools
oci ce node-pool list --cluster-id "$CLUSTER_ID" --compartment-id "$OCI_COMPARTMENT_ID"

# Get nodes
oci ce node-pool get --node-pool-id "$NODE_POOL_ID"
```

Expected output shows:
- Cluster: ACTIVE
- Node Pool: ACTIVE
- Nodes: Running

---

## STEP 4: CONFIGURE KUBECTL ACCESS (5 minutes)

### 4.1 Create kubeconfig

```bash
echo "Configuring kubectl access..."
mkdir -p ~/.kube

oci ce cluster create-kubeconfig \
  --cluster-id "$CLUSTER_ID" \
  --file ~/.kube/config \
  --region "$OCI_REGION"

echo "Kubeconfig saved to ~/.kube/config"
```

### 4.2 Set KUBECONFIG Environment Variable

```bash
export KUBECONFIG=$HOME/.kube/config
```

Add to your shell profile to persist:

**For bash** (`~/.bashrc`):
```bash
export KUBECONFIG=$HOME/.kube/config
```

**For zsh** (`~/.zshrc`):
```bash
export KUBECONFIG=$HOME/.kube/config
```

### 4.3 Verify kubectl Access

Test connection to cluster:

```bash
kubectl cluster-info
```

Expected output:
```
Kubernetes control plane is running at https://xxx.oke.oraclecloud.com:6443
CoreDNS is running at https://xxx.oke.oraclecloud.com:6443/api/v1/namespaces/kube-system/services/kube-dns:dns/proxy
```

### 4.4 Get Cluster Nodes

```bash
kubectl get nodes
```

Expected output:
```
NAME                   STATUS   ROLES    AGE     VERSION
oke-xxx-worker-xxx     Ready    node     2m      v1.27.2
```

### 4.5 Check System Namespace

```bash
kubectl get pods -n kube-system
```

Expected output shows kube-apiserver, kube-controller-manager, kube-scheduler, etc.

---

## STEP 5: CREATE SECURITY GROUPS (5 minutes)

### 5.1 Create Security List for Ingress

```bash
echo "Creating security list for ingress traffic..."

# Get default security list
SECURITY_LIST=$(oci network security-list list \
  --vcn-id "$VCN_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'data[0].id' \
  --raw-output)

echo "Default Security List: $SECURITY_LIST"

# Add ingress rules for HTTP and HTTPS
oci network security-list update \
  --security-list-id "$SECURITY_LIST" \
  --ingress-security-rules \
    '[
      {
        "isStateless": false,
        "protocol": "6",
        "source": "0.0.0.0/0",
        "tcpOptions": {"destinationPortRange": {"min": 80, "max": 80}},
        "description": "HTTP"
      },
      {
        "isStateless": false,
        "protocol": "6",
        "source": "0.0.0.0/0",
        "tcpOptions": {"destinationPortRange": {"min": 443, "max": 443}},
        "description": "HTTPS"
      },
      {
        "isStateless": false,
        "protocol": "6",
        "source": "10.0.0.0/16",
        "tcpOptions": {"destinationPortRange": {"min": 1, "max": 65535}},
        "description": "Internal traffic"
      }
    ]' \
  --force
```

### 5.2 Verify Security Configuration

```bash
oci network security-list get --security-list-id "$SECURITY_LIST" \
  | jq '.data.ingress_security_rules'
```

---

## STEP 6: SAVE CONFIGURATION (2 minutes)

### 6.1 Create Configuration File

Save all resource IDs to a file for future reference:

```bash
cat > ~/oke-config.env << EOF
# OCI Configuration
OCI_TENANCY_ID="$OCI_TENANCY_ID"
OCI_REGION="$OCI_REGION"
OCI_COMPARTMENT_ID="$OCI_COMPARTMENT_ID"

# Network Resources
VCN_ID="$VCN_ID"
IGW_ID="$IGW_ID"
PUBLIC_SUBNET_ID="$PUBLIC_SUBNET_ID"
PRIVATE_SUBNET_ID="$PRIVATE_SUBNET_ID"

# OKE Resources
CLUSTER_ID="$CLUSTER_ID"
CLUSTER_NAME="$CLUSTER_NAME"
NODE_POOL_ID="$NODE_POOL_ID"
NODE_SHAPE="$NODE_SHAPE"
INITIAL_NODE_COUNT="$INITIAL_NODE_COUNT"

# Paths
KUBECONFIG_PATH="$HOME/.kube/config"
EOF

echo "Configuration saved to ~/oke-config.env"
cat ~/oke-config.env
```

---

## VALIDATION CHECKLIST

Complete each validation to ensure successful setup:

### Network Validation

```bash
# 1. Check VCN exists
oci network vcn get --vcn-id "$VCN_ID" | jq '.data.lifecycle_state'
# Expected: AVAILABLE

# 2. Check IGW is enabled
oci network internet-gateway get --ig-id "$IGW_ID" | jq '.data.is_enabled'
# Expected: true

# 3. Check subnets exist
oci network subnet list --vcn-id "$VCN_ID" --compartment-id "$OCI_COMPARTMENT_ID" | jq '.data | length'
# Expected: 2 (public and private)
```

### Cluster Validation

```bash
# 4. Check cluster status
oci ce cluster get --cluster-id "$CLUSTER_ID" | jq '.data.lifecycle_state'
# Expected: ACTIVE

# 5. Check node pool status
oci ce node-pool get --node-pool-id "$NODE_POOL_ID" | jq '.data.lifecycle_state'
# Expected: ACTIVE

# 6. Check node count
oci ce node list --cluster-id "$CLUSTER_ID" --compartment-id "$OCI_COMPARTMENT_ID" | jq '.data | length'
# Expected: >= 1
```

### Kubernetes Validation

```bash
# 7. Check cluster connectivity
kubectl cluster-info
# Expected: Kubernetes running message

# 8. Check nodes ready
kubectl get nodes
# Expected: STATUS = Ready

# 9. Check system pods
kubectl get pods -n kube-system
# Expected: All pods running

# 10. Create test pod
kubectl run test-pod --image=nginx:latest
kubectl get pod test-pod
# Expected: Running

# 11. Clean up test pod
kubectl delete pod test-pod
```

### All Validations Passed

Once all 11 validations pass, you have successfully completed Part A.

---

## TROUBLESHOOTING

### Issue: OCI CLI Not Configured

**Symptom**: `OCI_CLI_REGION: not found`

**Solution**:
```bash
oci setup config
# Follow interactive prompts
source ~/oci-env.sh
```

### Issue: Insufficient Permissions

**Symptom**: `403 User is not authorized to perform this operation`

**Solution**:
- Check your OCI user has "Manage clusters" policy
- Contact your OCI administrator

### Issue: Cluster Still Creating After 15 Minutes

**Symptom**: `CREATING` state persists

**Solution**:
```bash
# Check cluster details for error messages
oci ce cluster get --cluster-id "$CLUSTER_ID" | jq '.data'

# Wait longer (can take 10-15 minutes)
# Monitor progress in OCI Console
```

### Issue: kubectl Not Connecting

**Symptom**: `Unable to connect to the server`

**Solution**:
```bash
# Recreate kubeconfig
rm ~/.kube/config
oci ce cluster create-kubeconfig --cluster-id "$CLUSTER_ID" --file ~/.kube/config

# Check firewall (may need to allow port 6443)
```

### Issue: Nodes Not Ready

**Symptom**: `kubectl get nodes` shows `NotReady` status

**Solution**:
```bash
# Check node logs
kubectl describe node <node-name>

# Wait for node to initialize (5-10 minutes)

# If persistent, check OCI Console for node issues
```

---

## NEXT STEPS

Once Part A is complete:

1. **Part B**: Deploy infrastructure (Dapr, Kafka, PostgreSQL)
   - Read: `PART-B-INFRASTRUCTURE-GUIDE.md`
   - Time: 30 minutes

2. **Part C**: Deploy applications
   - Read: `PART-C-DEPLOYMENT-GUIDE.md`
   - Time: 20 minutes

3. **Part D**: Set up CI/CD
   - Read: `PART-D-CICD-GUIDE.md`
   - Time: 20 minutes

4. **Part E**: Configure monitoring
   - Read: `PART-E-MONITORING-GUIDE.md`
   - Time: 20 minutes

---

## COST ESTIMATE

### Part A Resources Created

| Resource | Quantity | Always-Free | Cost |
|----------|----------|-------------|------|
| VCN | 1 | Yes | FREE |
| Internet Gateway | 1 | Yes | FREE |
| Subnets | 2 | Yes | FREE |
| OKE Cluster (master) | 1 | Yes | FREE |
| Worker Node (4 OCPU) | 1 | Yes | FREE |
| **Total** | | | **FREE** |

**Monthly Cost**: $0.00 (within Always-Free tier)

---

## REFERENCES

- [OCI OKE Documentation](https://docs.oracle.com/en-us/iaas/oke/)
- [OCI CLI Reference](https://docs.oracle.com/en-us/iaas/tools/oci-cli/3.27.0/oci_cli_docs/)
- [OCI VCN Documentation](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/overview.htm)
- [Kubernetes Documentation](https://kubernetes.io/docs/)

---

**Guide Version**: 1.0
**Last Updated**: 2026-02-07
**Status**: Complete
**Estimated Time**: 30-40 minutes
