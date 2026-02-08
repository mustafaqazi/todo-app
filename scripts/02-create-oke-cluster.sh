#!/bin/bash

################################################################################
# PART A: Create OKE Cluster and Node Pool
# Description: Provisions OKE cluster with node pool
# Duration: 10-15 minutes
# Prerequisites: VCN and subnets created (01-create-vcn.sh)
################################################################################

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() {
  echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
  echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_error() {
  echo -e "${RED}[ERROR]${NC} $1"
}

log_warning() {
  echo -e "${YELLOW}[WARNING]${NC} $1"
}

################################################################################
# CONFIGURATION
################################################################################

# Source environment variables
if [ ! -f "$HOME/oci-env.sh" ]; then
  log_error "Environment file not found: $HOME/oci-env.sh"
  exit 1
fi

source "$HOME/oci-env.sh"

# Verify network resources exist
if [ -z "$OCI_VCN_ID" ] || [ -z "$OCI_PUBLIC_SUBNET" ] || [ -z "$OCI_PRIVATE_SUBNET" ]; then
  log_error "Network resources not found. Run 01-create-vcn.sh first"
  exit 1
fi

log_info "Starting OKE cluster creation..."
log_info "Cluster Name: $CLUSTER_NAME"
log_info "Kubernetes Version: $CLUSTER_VERSION"

################################################################################
# CREATE OKE CLUSTER
################################################################################

log_info "Step 1: Creating OKE Cluster (this may take 5-10 minutes)..."

CLUSTER_RESPONSE=$(oci ce cluster create \
  --name "$CLUSTER_NAME" \
  --kubernetes-version "$CLUSTER_VERSION" \
  --vcn-id "$OCI_VCN_ID" \
  --kubernetes-network-config "{\"serviceLbSubnetIds\":[\"$OCI_PUBLIC_SUBNET\"]}" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create OKE cluster"
  echo "$CLUSTER_RESPONSE"
  exit 1
fi

CLUSTER_ID="$CLUSTER_RESPONSE"
log_success "OKE Cluster Created: $CLUSTER_ID"

# Verify cluster is ACTIVE
log_info "Verifying cluster status..."
CLUSTER_STATE=$(oci ce cluster get --cluster-id "$CLUSTER_ID" --query 'data.lifecycle_state' --raw-output)
if [ "$CLUSTER_STATE" != "ACTIVE" ]; then
  log_error "Cluster is not in ACTIVE state: $CLUSTER_STATE"
  exit 1
fi
log_success "Cluster is ACTIVE"

################################################################################
# CREATE NODE POOL
################################################################################

log_info "Step 2: Creating Node Pool..."

NODE_POOL_RESPONSE=$(oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --name "worker-pool" \
  --kubernetes-version "$CLUSTER_VERSION" \
  --node-shape "$NODE_SHAPE" \
  --node-shape-config "{\"ocpus\":$NODE_OCPU,\"memory_in_gbs\":$NODE_MEMORY}" \
  --initial-node-labels "workload=app" \
  --subnet-ids "[\"$OCI_PRIVATE_SUBNET\"]" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state ACTIVE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create node pool"
  echo "$NODE_POOL_RESPONSE"
  exit 1
fi

NODE_POOL_ID="$NODE_POOL_RESPONSE"
log_success "Node Pool Created: $NODE_POOL_ID"

################################################################################
# WAIT FOR NODES TO BE ACTIVE
################################################################################

log_info "Step 3: Waiting for nodes to become ACTIVE..."

WAIT_COUNT=0
MAX_WAIT=60  # 30 minutes max (60 * 30 seconds)

while [ $WAIT_COUNT -lt $MAX_WAIT ]; do
  NODE_POOL_STATE=$(oci ce node-pool get --node-pool-id "$NODE_POOL_ID" --query 'data.lifecycle_state' --raw-output)

  if [ "$NODE_POOL_STATE" = "ACTIVE" ]; then
    log_success "Node Pool is ACTIVE"
    break
  fi

  WAIT_COUNT=$((WAIT_COUNT + 1))
  ELAPSED=$((WAIT_COUNT * 30))
  log_info "Waiting... ($ELAPSED seconds elapsed, state: $NODE_POOL_STATE)"
  sleep 30
done

if [ $WAIT_COUNT -eq $MAX_WAIT ]; then
  log_warning "Timeout waiting for node pool to be ACTIVE"
  log_info "Check OCI Console for node pool status"
fi

################################################################################
# VERIFY NODES ARE READY
################################################################################

log_info "Step 4: Verifying node creation..."

NODE_COUNT=$(oci ce node list \
  --cluster-id "$CLUSTER_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'length(data)' \
  --raw-output)

log_success "Nodes created: $NODE_COUNT"

# List nodes
log_info "Node details:"
oci ce node list \
  --cluster-id "$CLUSTER_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'data[*].[id,lifecycle_state]' \
  --output table

################################################################################
# SAVE CONFIGURATION
################################################################################

log_info "Step 5: Saving cluster configuration..."

cat >> "$HOME/oke-config.env" << EOF

# OKE Cluster Resources (created $(date '+%Y-%m-%d %H:%M:%S'))
OCI_CLUSTER_ID="$CLUSTER_ID"
OCI_CLUSTER_NAME="$CLUSTER_NAME"
OCI_NODE_POOL_ID="$NODE_POOL_ID"
OCI_NODE_SHAPE="$NODE_SHAPE"
OCI_NODE_OCPU="$NODE_OCPU"
OCI_NODE_MEMORY="$NODE_MEMORY"
EOF

log_success "Configuration saved to ~/oke-config.env"

################################################################################
# SUMMARY
################################################################################

echo ""
log_success "OKE CLUSTER CREATION COMPLETE"
echo ""
echo "=== Cluster Summary ==="
echo "Cluster Name:       $CLUSTER_NAME"
echo "Cluster ID:         $CLUSTER_ID"
echo "Kubernetes Version: $CLUSTER_VERSION"
echo "Node Pool ID:       $NODE_POOL_ID"
echo "Node Shape:         $NODE_SHAPE"
echo "Node Count:         $NODE_COUNT"
echo "CPUs per Node:      $NODE_OCPU"
echo "Memory per Node:    ${NODE_MEMORY}GB"
echo ""
log_info "Next step: Run 03-configure-kubeconfig.sh"
echo ""
