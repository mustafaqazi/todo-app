#!/bin/bash
###############################################################################
# Phase 6A Task T6-106: OKE Cluster Provisioning
#
# Purpose: Create OKE managed Kubernetes cluster with worker node pool
# Status: Production-ready, idempotent, error-handled
# Version: 1.0
# Date: 2026-02-07
#
# This script creates:
# 1. OKE managed Kubernetes cluster (todo-app-prod)
# 2. Worker node pool with 3 nodes (VM.Standard.E4.Flex, 2 OCPU, 16GB RAM)
# 3. Kubernetes cluster kubeconfig for kubectl access
#
# Usage: ./scripts/03-oci-cluster.sh
#
# Prerequisites:
# - 02-oci-network.sh completed
# - .env.oci file with network resource IDs
#
# Expected: Creates OKE cluster and saves kubeconfig
###############################################################################

set -euo pipefail

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_DIR="${PROJECT_ROOT}/logs"
LOG_FILE="${LOG_DIR}/phase6-setup.log"
ENV_FILE="${PROJECT_ROOT}/.env.oci"

# Kubernetes configuration
K8S_VERSION="v1.28.0"
NODE_SHAPE="VM.Standard.E4.Flex"
NODE_OCPUS="2"
NODE_MEMORY="16"
NODE_COUNT="3"

# Functions
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[${timestamp}] [${level}] ${message}" >> "$LOG_FILE"
    echo -e "${BLUE}[${level}]${NC} ${message}"
}

log_success() {
    local message="$@"
    echo -e "${GREEN}✓${NC} $message" | tee -a "$LOG_FILE"
}

log_error() {
    local message="$@"
    echo -e "${RED}✗${NC} $message" | tee -a "$LOG_FILE"
}

log_warning() {
    local message="$@"
    echo -e "${YELLOW}⚠${NC} $message" | tee -a "$LOG_FILE"
}

log_section() {
    local title="$@"
    echo -e "\n${BLUE}=== ${title} ===${NC}\n" | tee -a "$LOG_FILE"
}

# Load environment variables
load_env() {
    if [ ! -f "$ENV_FILE" ]; then
        log_error "Environment file not found: $ENV_FILE"
        exit 1
    fi

    source "$ENV_FILE"

    # Verify required variables
    if [ -z "${OCI_COMPARTMENT_ID:-}" ] || [ -z "${OCI_VCN_ID:-}" ] || [ -z "${OCI_PRIVATE_SUBNET_ID:-}" ]; then
        log_error "Required environment variables not set in $ENV_FILE"
        log_error "Please run 02-oci-network.sh first"
        exit 1
    fi

    log_success "Environment variables loaded"
}

# Wait for resource to reach desired state
wait_for_state() {
    local resource_type=$1
    local resource_id=$2
    local desired_state=$3
    local max_attempts=${4:-120}
    local attempt=0

    log "Waiting for $resource_type to reach state: $desired_state"

    while [ $attempt -lt $max_attempts ]; do
        case $resource_type in
            "cluster")
                current_state=$(oci ce cluster get --cluster-id "$resource_id" \
                    --query "data.lifecycle-state" --raw-output 2>/dev/null || echo "UNKNOWN")
                ;;
            "nodepool")
                current_state=$(oci ce node-pool get --node-pool-id "$resource_id" \
                    --query "data.lifecycle-state" --raw-output 2>/dev/null || echo "UNKNOWN")
                ;;
            *)
                current_state="UNKNOWN"
                ;;
        esac

        if [ "$current_state" = "$desired_state" ]; then
            log_success "$resource_type reached state: $desired_state"
            return 0
        fi

        attempt=$((attempt + 1))
        if [ $((attempt % 6)) -eq 0 ]; then
            log "  Attempt $attempt/$max_attempts - Current state: $current_state"
        fi
        sleep 10
    done

    log_error "Timeout waiting for $resource_type to reach $desired_state (current: $current_state)"
    return 1
}

# Save resource ID to environment file
save_to_env() {
    local key=$1
    local value=$2

    if [ -z "$value" ]; then
        log_warning "Skipping save for empty value: $key"
        return
    fi

    if grep -q "^export $key=" "$ENV_FILE"; then
        sed -i.bak "s|^export $key=\".*\"|export $key=\"${value}\"|g" "$ENV_FILE"
        rm -f "${ENV_FILE}.bak"
    else
        echo "export $key=\"${value}\"" >> "$ENV_FILE"
    fi

    log_success "Saved to .env.oci: $key"
}

# Main execution
main() {
    log_section "Phase 6A: OKE Cluster Provisioning"

    load_env

    # Verify jq is available
    if ! command -v jq &> /dev/null; then
        log_error "jq is required. Install with: brew install jq"
        exit 1
    fi

    # Step 1: Check for existing cluster
    log "1. Checking for existing OKE cluster..."

    if [ -n "${OCI_CLUSTER_ID:-}" ]; then
        if oci ce cluster get --cluster-id "$OCI_CLUSTER_ID" > /dev/null 2>&1; then
            log_success "Cluster already exists: $OCI_CLUSTER_ID"
            CLUSTER_ID="$OCI_CLUSTER_ID"
            CLUSTER_EXISTS=true
        else
            log_warning "Cluster ID in env file not found, will create new cluster"
            CLUSTER_EXISTS=false
        fi
    else
        log "No existing cluster found, will create new cluster"
        CLUSTER_EXISTS=false
    fi

    # Step 2: Create OKE cluster (if needed)
    if [ "$CLUSTER_EXISTS" = false ]; then
        log "2. Creating OKE cluster (todo-app-prod)..."
        echo -e "\n${YELLOW}Note: Cluster creation may take 5-10 minutes${NC}\n"

        CLUSTER_RESULT=$(oci ce cluster create \
            --name "todo-app-prod" \
            --kubernetes-version "$K8S_VERSION" \
            --vcn-id "$OCI_VCN_ID" \
            --compartment-id "$OCI_COMPARTMENT_ID" \
            --skip-vcn-delete false \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create OKE cluster"
            log_error "$CLUSTER_RESULT"
            exit 1
        fi

        CLUSTER_ID=$(echo "$CLUSTER_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$CLUSTER_ID" ] || [ "$CLUSTER_ID" = "null" ]; then
            log_error "Could not parse cluster ID from response"
            exit 1
        fi

        log_success "OKE cluster created: $CLUSTER_ID"
        save_to_env "OCI_CLUSTER_ID" "$CLUSTER_ID"

        # Wait for cluster to be ACTIVE (this takes several minutes)
        log "3. Waiting for cluster to reach ACTIVE state..."
        if ! wait_for_state "cluster" "$CLUSTER_ID" "ACTIVE" 120; then
            log_error "Cluster failed to reach ACTIVE state"
            exit 1
        fi
    else
        log "2. Using existing cluster: $CLUSTER_ID"

        # Check cluster state
        CLUSTER_STATE=$(oci ce cluster get --cluster-id "$CLUSTER_ID" \
            --query "data.lifecycle-state" --raw-output 2>/dev/null || echo "UNKNOWN")
        log "Current cluster state: $CLUSTER_STATE"
    fi

    # Step 3: Check for existing node pool
    log "3. Checking for existing node pool..."

    NODEPOOL_EXISTS=false
    if [ -n "${OCI_NODEPOOL_ID:-}" ]; then
        if oci ce node-pool get --node-pool-id "$OCI_NODEPOOL_ID" > /dev/null 2>&1; then
            log_success "Node pool already exists: $OCI_NODEPOOL_ID"
            NODEPOOL_ID="$OCI_NODEPOOL_ID"
            NODEPOOL_EXISTS=true
        fi
    fi

    # Step 4: Create node pool (if needed)
    if [ "$NODEPOOL_EXISTS" = false ]; then
        log "4. Creating node pool (worker-pool-1)..."
        echo -e "\n${YELLOW}Note: Node pool creation may take 5-10 minutes${NC}\n"

        # Create node pool
        NODEPOOL_RESULT=$(oci ce node-pool create \
            --cluster-id "$CLUSTER_ID" \
            --compartment-id "$OCI_COMPARTMENT_ID" \
            --name "worker-pool-1" \
            --kubernetes-version "$K8S_VERSION" \
            --initial-node-label-keys "type" \
            --initial-node-label-values "worker" \
            --subnet-ids "[\"$OCI_PRIVATE_SUBNET_ID\"]" \
            --node-shape "$NODE_SHAPE" \
            --node-shape-config "{\"ocpus\":\"${NODE_OCPUS}\",\"memoryInGBs\":\"${NODE_MEMORY}\"}" \
            --quantity-per-subnet "$NODE_COUNT" \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create node pool"
            log_error "$NODEPOOL_RESULT"
            exit 1
        fi

        NODEPOOL_ID=$(echo "$NODEPOOL_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$NODEPOOL_ID" ] || [ "$NODEPOOL_ID" = "null" ]; then
            log_error "Could not parse node pool ID from response"
            exit 1
        fi

        log_success "Node pool created: $NODEPOOL_ID"
        save_to_env "OCI_NODEPOOL_ID" "$NODEPOOL_ID"

        # Wait for node pool to be ACTIVE
        log "5. Waiting for node pool to reach ACTIVE state..."
        if ! wait_for_state "nodepool" "$NODEPOOL_ID" "ACTIVE" 120; then
            log_error "Node pool failed to reach ACTIVE state"
            exit 1
        fi
    else
        log "4. Using existing node pool: $NODEPOOL_ID"
    fi

    # Step 5: Download kubeconfig
    log "5. Downloading kubeconfig..."

    KUBECONFIG_PATH="$HOME/.kube/config-oci"
    mkdir -p "$(dirname "$KUBECONFIG_PATH")"

    oci ce cluster create-kubeconfig \
        --cluster-id "$CLUSTER_ID" \
        --file "$KUBECONFIG_PATH" \
        --region "$OCI_REGION" \
        > /dev/null 2>&1

    if [ -f "$KUBECONFIG_PATH" ]; then
        log_success "Kubeconfig downloaded: $KUBECONFIG_PATH"

        # Update .env.oci with kubeconfig path
        save_to_env "KUBECONFIG" "$KUBECONFIG_PATH"
    else
        log_error "Failed to download kubeconfig"
        exit 1
    fi

    # Step 6: Verify cluster connectivity
    log "6. Verifying cluster connectivity..."

    export KUBECONFIG="$KUBECONFIG_PATH"

    # Check if kubectl is available
    if ! command -v kubectl &> /dev/null; then
        log_warning "kubectl not installed. Install from: https://kubernetes.io/docs/tasks/tools/"
        log "Skipping connectivity verification"
    else
        # Wait a bit for kubeconfig to be ready
        sleep 5

        # Test kubectl connectivity
        if kubectl cluster-info > /dev/null 2>&1; then
            log_success "kubectl cluster-info successful"

            # Get cluster info
            CLUSTER_INFO=$(kubectl cluster-info 2>&1 | head -3)
            log "Cluster info:\n$CLUSTER_INFO"
        else
            log_warning "kubectl cluster-info failed. Kubeconfig may need time to propagate."
            log "Try again in a few moments: kubectl cluster-info"
        fi
    fi

    # Step 7: Get nodes
    log "7. Checking cluster nodes..."

    if command -v kubectl &> /dev/null; then
        if NODES=$(kubectl get nodes -o wide 2>/dev/null); then
            echo "$NODES" | tee -a "$LOG_FILE"
            NODE_COUNT_READY=$(echo "$NODES" | grep -c "Ready" || echo "0")
            log_success "Found $NODE_COUNT_READY ready nodes"
        else
            log_warning "Could not retrieve nodes. Cluster may still be initializing."
        fi
    fi

    # Summary
    log_section "OKE Cluster Provisioning Complete"
    echo -e "${GREEN}✓ OKE Cluster Created Successfully${NC}\n"

    echo "Cluster Details:"
    echo "  Cluster ID:         $CLUSTER_ID"
    echo "  Kubernetes Version: $K8S_VERSION"
    echo "  Node Pool ID:       $NODEPOOL_ID"
    echo "  Node Shape:         $NODE_SHAPE"
    echo "  Node Count:         $NODE_COUNT"
    echo "  Node Resources:     ${NODE_OCPUS} OCPU, ${NODE_MEMORY}GB RAM"
    echo "  Kubeconfig:         $KUBECONFIG_PATH"
    echo ""

    echo -e "${YELLOW}Next Steps:${NC}"
    echo "1. Verify cluster is fully ready:"
    echo "   export KUBECONFIG=$KUBECONFIG_PATH"
    echo "   kubectl get nodes"
    echo ""
    echo "2. Wait for all nodes to show 'Ready' status (may take a few minutes)"
    echo ""
    echo "3. Deploy Kubernetes components:"
    echo "   ./scripts/04-oci-k8s-setup.sh (when available)"
    echo ""

    log "Cluster provisioning script completed. Check logs at: $LOG_FILE"
}

# Run main function
main "$@"
