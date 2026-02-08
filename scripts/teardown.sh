#!/bin/bash

################################################################################
# T050: Phase 5 Kubernetes Teardown Script
# Purpose: Clean up and remove all Phase 5 Kubernetes resources
# Usage: ./teardown.sh [options]
# Options: --force, --keep-data
################################################################################

set -e

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Options
FORCE=false
KEEP_DATA=false

NAMESPACE="todo-app"
KAFKA_NAMESPACE="kafka"

################################################################################
# Helper Functions
################################################################################

log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $*"
}

success() {
    echo -e "${GREEN}✓${NC} $*"
}

warn() {
    echo -e "${YELLOW}⚠${NC} $*"
}

error() {
    echo -e "${RED}✗${NC} $*"
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$*${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Parse arguments
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --force)
                FORCE=true
                warn "Force mode enabled - will not prompt for confirmation"
                shift
                ;;
            --keep-data)
                KEEP_DATA=true
                warn "Data preservation mode - PersistentVolumes will be kept"
                shift
                ;;
            *)
                error "Unknown option: $1"
                print_usage
                exit 1
                ;;
        esac
    done
}

print_usage() {
    cat <<EOF
Usage: $0 [options]

Options:
  --force       Skip confirmation prompts
  --keep-data   Keep PersistentVolumes (data preservation)

Example:
  $0                    # Interactive teardown with prompts
  $0 --force            # Force teardown without confirmation
  $0 --keep-data        # Keep database and Kafka data
EOF
}

# Check prerequisites
check_prerequisites() {
    print_section "Checking Prerequisites"

    if ! command -v kubectl &> /dev/null; then
        error "kubectl not found"
        exit 1
    fi

    if ! kubectl cluster-info &> /dev/null; then
        error "Cannot connect to Kubernetes cluster"
        exit 1
    fi

    success "Prerequisites check passed"
}

# Confirm action
confirm_teardown() {
    if [ "$FORCE" = true ]; then
        return 0  # Skip confirmation
    fi

    print_section "Confirmation Required"

    cat <<EOF

WARNING: This will delete ALL resources in the following namespaces:
  - $NAMESPACE (todo-app microservices)
  - $KAFKA_NAMESPACE (Kafka cluster)

This includes:
  - Deployments, StatefulSets, Pods
  - Services, ConfigMaps, Secrets
  - PostgreSQL data (unless --keep-data flag is used)
  - Kafka cluster and topics

This action CANNOT be undone without backup!

EOF

    if [ "$KEEP_DATA" = false ]; then
        warn "PostgreSQL and Kafka data WILL BE DELETED"
    else
        success "PostgreSQL and Kafka data WILL BE PRESERVED"
    fi

    read -p "Are you sure you want to proceed? (yes/no): " response
    if [ "$response" != "yes" ]; then
        warn "Teardown cancelled by user"
        exit 0
    fi
}

# Get resource summary before teardown
resource_summary() {
    print_section "Resource Summary (Before Teardown)"

    log "Namespaces:"
    kubectl get namespaces "$NAMESPACE" "$KAFKA_NAMESPACE" --no-headers 2>/dev/null || true

    log "Deployments in $NAMESPACE:"
    kubectl get deployments -n "$NAMESPACE" --no-headers 2>/dev/null || echo "  (none)"

    log "StatefulSets in $NAMESPACE:"
    kubectl get statefulsets -n "$NAMESPACE" --no-headers 2>/dev/null || echo "  (none)"

    log "PersistentVolumeClaims in $NAMESPACE:"
    kubectl get pvc -n "$NAMESPACE" --no-headers 2>/dev/null || echo "  (none)"

    log "PersistentVolumes (filtered):"
    kubectl get pv -o custom-columns=NAME:.metadata.name,CAPACITY:.spec.capacity.storage,STATUS:.status.phase,CLAIM:.spec.claimRef.namespace 2>/dev/null | grep -E "$NAMESPACE|$KAFKA_NAMESPACE" || echo "  (none)"
}

# Stop workloads gracefully
stop_workloads() {
    print_section "Stopping Workloads"

    # Scale down deployments to 0 replicas to trigger graceful shutdown
    local deployments=(
        "chat-api"
        "notification-service"
        "recurring-task-service"
    )

    for deployment in "${deployments[@]}"; do
        if kubectl get deployment "$deployment" -n "$NAMESPACE" &> /dev/null; then
            log "Scaling down deployment: $deployment"
            kubectl scale deployment "$deployment" --replicas=0 -n "$NAMESPACE" || true
        fi
    done

    # Wait for pods to terminate gracefully
    log "Waiting for pods to terminate gracefully..."
    sleep 5

    success "Workloads stopped"
}

# Delete namespaces (will cascade delete all resources)
delete_namespaces() {
    print_section "Deleting Namespaces"

    for namespace in "$NAMESPACE" "$KAFKA_NAMESPACE"; do
        if kubectl get namespace "$namespace" &> /dev/null; then
            log "Deleting namespace: $namespace"

            # Delete with grace period for graceful termination
            if kubectl delete namespace "$namespace" --grace-period=30 --wait=true 2>/dev/null; then
                success "Namespace $namespace deleted"
            else
                warn "Namespace $namespace deletion in progress (may take a few seconds)"
                # Wait a bit more for deletion to complete
                sleep 10
            fi
        else
            log "Namespace $namespace not found (already deleted?)"
        fi
    done
}

# Delete PersistentVolumeClaims if --keep-data not set
delete_persistent_volumes() {
    if [ "$KEEP_DATA" = true ]; then
        warn "Preserving PersistentVolumes (--keep-data flag set)"
        return 0
    fi

    print_section "Cleaning Up Persistent Volumes"

    log "Finding PersistentVolumeClaims in $NAMESPACE..."
    local pvcs=$(kubectl get pvc -n "$NAMESPACE" -o jsonpath='{.items[*].metadata.name}' 2>/dev/null)

    if [ -z "$pvcs" ]; then
        log "No PersistentVolumeClaims found"
        return 0
    fi

    for pvc in $pvcs; do
        log "Deleting PersistentVolumeClaim: $pvc"
        kubectl delete pvc "$pvc" -n "$NAMESPACE" --grace-period=0 --force 2>/dev/null || true
    done

    success "PersistentVolumeClaims removed"
}

# Clean up remaining resources
cleanup_resources() {
    print_section "Cleaning Up Remaining Resources"

    # Delete any remaining resources in namespaces
    for namespace in "$NAMESPACE" "$KAFKA_NAMESPACE"; do
        if kubectl get namespace "$namespace" &> /dev/null; then
            log "Force deleting remaining resources in $namespace..."
            kubectl delete all --all -n "$namespace" --grace-period=0 --force 2>/dev/null || true
        fi
    done

    # Delete CRDs if present (use caution - may affect other deployments)
    # Skip CRD deletion as it may be shared with other applications
    # log "Deleting Custom Resource Definitions..."
    # kubectl delete crd kafkas.kafka.strimzi.io kafkatopics.kafka.strimzi.io 2>/dev/null || true
}

# Verify deletion
verify_deletion() {
    print_section "Verifying Deletion"

    local ns_exists=false

    for namespace in "$NAMESPACE" "$KAFKA_NAMESPACE"; do
        if kubectl get namespace "$namespace" &> /dev/null; then
            ns_exists=true
            warn "Namespace $namespace still exists (terminating...)"
        fi
    done

    if [ "$ns_exists" = true ]; then
        log "Waiting for namespaces to be fully deleted..."
        sleep 10
        log "Checking again..."
        for namespace in "$NAMESPACE" "$KAFKA_NAMESPACE"; do
            if ! kubectl get namespace "$namespace" &> /dev/null; then
                success "Namespace $namespace fully deleted"
            else
                warn "Namespace $namespace still exists but is in terminating state"
            fi
        done
    else
        success "All namespaces successfully deleted"
    fi

    # Verify no pods are running
    log "Checking for remaining pods in deleted namespaces..."
    local remaining_pods=$(kubectl get pods -A 2>/dev/null | grep -E "$NAMESPACE|$KAFKA_NAMESPACE" | wc -l)
    if [ "$remaining_pods" -eq 0 ]; then
        success "No remaining pods found"
    else
        warn "Found $remaining_pods remaining pods (will auto-cleanup)"
    fi
}

# Print summary
print_summary() {
    print_section "Teardown Summary"

    if [ "$KEEP_DATA" = true ]; then
        warn "PostgreSQL and Kafka data preserved"
        cat <<EOF

To restore the data and redeploy:
  ./deploy.sh --minikube

To clean up data later:
  kubectl delete pvc postgres-storage-0 -n $NAMESPACE
  kubectl delete pvc kafka-0-data -n $KAFKA_NAMESPACE

EOF
    else
        success "All resources and data removed"
    fi

    cat <<EOF

To verify cleanup:
  kubectl get namespaces | grep -E "$NAMESPACE|$KAFKA_NAMESPACE"
  kubectl get pvc --all-namespaces | grep -E "$NAMESPACE|$KAFKA_NAMESPACE"

To redeploy:
  ./deploy.sh

EOF
}

################################################################################
# Main Execution
################################################################################

main() {
    parse_args "$@"

    log "Phase 5 Kubernetes Teardown Script"

    check_prerequisites
    resource_summary
    confirm_teardown
    stop_workloads
    delete_namespaces
    delete_persistent_volumes
    cleanup_resources
    verify_deletion
    print_summary

    success "Teardown complete!"
}

main "$@"
