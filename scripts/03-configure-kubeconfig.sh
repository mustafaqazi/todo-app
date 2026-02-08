#!/bin/bash

################################################################################
# PART A: Configure kubectl Access
# Description: Creates kubeconfig file and validates cluster connectivity
# Duration: 5 minutes
# Prerequisites: OKE cluster created (02-create-oke-cluster.sh)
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

# Check configuration file
if [ ! -f "$HOME/oke-config.env" ]; then
  log_error "Cluster configuration not found: $HOME/oke-config.env"
  log_info "Run 02-create-oke-cluster.sh first"
  exit 1
fi

source "$HOME/oke-config.env"

# Verify required variables
if [ -z "$OCI_CLUSTER_ID" ]; then
  log_error "Cluster ID not found in configuration"
  exit 1
fi

log_info "Configuring kubectl access..."
log_info "Cluster ID: $OCI_CLUSTER_ID"

################################################################################
# CREATE KUBECONFIG DIRECTORY
################################################################################

log_info "Step 1: Creating kubeconfig directory..."

KUBECONFIG_DIR="$HOME/.kube"
mkdir -p "$KUBECONFIG_DIR"

if [ ! -d "$KUBECONFIG_DIR" ]; then
  log_error "Failed to create kubeconfig directory"
  exit 1
fi

log_success "Kubeconfig directory ready: $KUBECONFIG_DIR"

################################################################################
# CREATE KUBECONFIG FILE
################################################################################

log_info "Step 2: Generating kubeconfig..."

oci ce cluster create-kubeconfig \
  --cluster-id "$OCI_CLUSTER_ID" \
  --file "$KUBECONFIG_DIR/config" \
  --region "$OCI_REGION" 2>&1

if [ $? -ne 0 ]; then
  log_error "Failed to create kubeconfig"
  exit 1
fi

# Set proper permissions
chmod 600 "$KUBECONFIG_DIR/config"

log_success "Kubeconfig created: $KUBECONFIG_DIR/config"

################################################################################
# CONFIGURE KUBECONFIG ENVIRONMENT VARIABLE
################################################################################

log_info "Step 3: Setting KUBECONFIG environment variable..."

export KUBECONFIG="$KUBECONFIG_DIR/config"

# Add to shell profile for persistence
for PROFILE in "$HOME/.bashrc" "$HOME/.bash_profile" "$HOME/.zshrc"; do
  if [ -f "$PROFILE" ]; then
    if ! grep -q "export KUBECONFIG=" "$PROFILE"; then
      echo "export KUBECONFIG=$HOME/.kube/config" >> "$PROFILE"
      log_info "Added KUBECONFIG to $PROFILE"
    fi
  fi
done

log_success "KUBECONFIG environment variable set"

################################################################################
# VERIFY KUBECTL ACCESS
################################################################################

log_info "Step 4: Verifying kubectl access..."

# Wait for cluster to be fully ready
WAIT_COUNT=0
MAX_WAIT=30  # 5 minutes max

while [ $WAIT_COUNT -lt $MAX_WAIT ]; do
  if kubectl cluster-info > /dev/null 2>&1; then
    break
  fi
  WAIT_COUNT=$((WAIT_COUNT + 1))
  log_info "Waiting for cluster to be ready... (attempt $WAIT_COUNT/$MAX_WAIT)"
  sleep 10
done

# Test cluster connectivity
CLUSTER_INFO=$(kubectl cluster-info 2>&1)
if [ $? -ne 0 ]; then
  log_error "Failed to connect to cluster"
  echo "$CLUSTER_INFO"
  exit 1
fi

log_success "kubectl cluster-info successful"
echo "$CLUSTER_INFO"

################################################################################
# VERIFY NODES
################################################################################

log_info "Step 5: Checking nodes..."

NODES=$(kubectl get nodes 2>&1)
if [ $? -ne 0 ]; then
  log_error "Failed to list nodes"
  exit 1
fi

echo "$NODES"

# Count ready nodes
READY_NODES=$(kubectl get nodes --no-headers | grep " Ready " | wc -l)
TOTAL_NODES=$(kubectl get nodes --no-headers | wc -l)

if [ "$READY_NODES" -eq 0 ]; then
  log_warning "No nodes are Ready yet. Cluster may still be initializing."
  log_info "Nodes will become Ready in 2-5 minutes. Run this check again:"
  log_info "  kubectl get nodes"
else
  log_success "Nodes are Ready: $READY_NODES/$TOTAL_NODES"
fi

################################################################################
# VERIFY SYSTEM NAMESPACE
################################################################################

log_info "Step 6: Checking system components..."

SYSTEM_PODS=$(kubectl get pods -n kube-system 2>&1)
if [ $? -ne 0 ]; then
  log_error "Failed to list system pods"
  exit 1
fi

echo "$SYSTEM_PODS"

# Count running system pods
RUNNING_PODS=$(kubectl get pods -n kube-system --no-headers | grep "Running" | wc -l)
TOTAL_PODS=$(kubectl get pods -n kube-system --no-headers | wc -l)

log_success "System pods running: $RUNNING_PODS/$TOTAL_PODS"

################################################################################
# CREATE TEST POD (OPTIONAL)
################################################################################

log_info "Step 7: Testing pod creation..."

# Create test namespace
kubectl create namespace test --dry-run=client -o yaml | kubectl apply -f - 2>/dev/null || true

# Create test pod
TEST_POD=$(kubectl run test-nginx \
  --image=nginx:latest \
  --namespace=test \
  --dry-run=client -o yaml | kubectl apply -f - 2>&1)

if [ $? -eq 0 ]; then
  log_success "Test pod created successfully"

  # Wait for test pod to run
  log_info "Waiting for test pod to be ready..."
  sleep 10

  TEST_POD_STATUS=$(kubectl get pod test-nginx -n test --no-headers 2>/dev/null || echo "")

  if [ ! -z "$TEST_POD_STATUS" ]; then
    echo "$TEST_POD_STATUS"

    # Clean up test pod
    kubectl delete pod test-nginx -n test > /dev/null 2>&1 || true
    kubectl delete namespace test > /dev/null 2>&1 || true
    log_success "Test pod cleaned up"
  fi
else
  log_warning "Test pod creation skipped (first time setup)"
fi

################################################################################
# SAVE CONFIGURATION
################################################################################

log_info "Step 8: Saving configuration..."

cat >> "$HOME/oke-config.env" << EOF

# kubectl Configuration (created $(date '+%Y-%m-%d %H:%M:%S'))
KUBECONFIG_PATH="$KUBECONFIG_DIR/config"
KUBECONFIG="$KUBECONFIG_DIR/config"
EOF

log_success "Configuration saved"

################################################################################
# VALIDATION SUMMARY
################################################################################

echo ""
log_success "KUBECONFIG CONFIGURATION COMPLETE"
echo ""
echo "=== Validation Summary ==="
echo "Kubeconfig:        $KUBECONFIG_DIR/config"
echo "Cluster:           $(kubectl config current-context)"
echo "Total Nodes:       $TOTAL_NODES"
echo "Ready Nodes:       $READY_NODES"
echo "System Pods:       $RUNNING_PODS/$TOTAL_PODS running"
echo ""

# Final validation
if [ "$READY_NODES" -eq 0 ]; then
  log_warning "Nodes are not yet Ready. This is normal for new clusters."
  log_info "Wait 2-5 minutes and check again with: kubectl get nodes"
else
  log_success "All nodes are Ready. Cluster is ready for deployment!"
fi

echo ""
log_info "Useful commands:"
echo "  kubectl cluster-info              # Cluster info"
echo "  kubectl get nodes                 # List nodes"
echo "  kubectl get pods -A               # List all pods"
echo "  kubectl describe node <name>      # Node details"
echo ""
log_info "Next step: Run PART-B infrastructure deployment"
echo ""
