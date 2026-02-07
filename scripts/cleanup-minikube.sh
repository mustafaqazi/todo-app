#!/bin/bash

################################################################################
# T050: Minikube Cleanup Script
# Purpose: Delete all deployed resources and optionally stop Minikube
# Usage: ./cleanup-minikube.sh [--full] [--keep-minikube]
# Default: Delete resources, keep Minikube running
# --full: Also delete Minikube cluster
# --keep-minikube: Keep cluster running (only delete resources)
################################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_section() {
    echo -e "${BLUE}========== $1 ==========${NC}"
}

################################################################################
# Cleanup Functions
################################################################################

cleanup_resources() {
    local namespace=$1

    log_info "Deleting resources in namespace: $namespace"

    # Delete deployments
    kubectl delete deployments --all -n "$namespace" --ignore-not-found=true

    # Delete services
    kubectl delete services --all -n "$namespace" --ignore-not-found=true

    # Delete configmaps
    kubectl delete configmaps --all -n "$namespace" --ignore-not-found=true

    # Delete secrets
    kubectl delete secrets --all -n "$namespace" --ignore-not-found=true

    # Delete statefulsets
    kubectl delete statefulsets --all -n "$namespace" --ignore-not-found=true

    # Delete pods (if any stuck)
    kubectl delete pods --all -n "$namespace" --ignore-not-found=true

    log_info "✓ Resources deleted from namespace: $namespace"
}

################################################################################
# Main Cleanup
################################################################################

main() {
    echo ""
    log_section "Minikube Cleanup"
    echo ""

    # Parse command line arguments
    CLEANUP_MINIKUBE=false
    KEEP_MINIKUBE=false

    for arg in "$@"; do
        case $arg in
            --full) CLEANUP_MINIKUBE=true ;;
            --keep-minikube) KEEP_MINIKUBE=true ;;
        esac
    done

    # Verify cluster is running
    log_info "Step 1: Checking cluster status..."
    if ! kubectl cluster-info &> /dev/null; then
        log_warn "Kubernetes cluster is not running or not accessible"
        log_info "Skipping cleanup of Kubernetes resources"

        if [ "$CLEANUP_MINIKUBE" = true ]; then
            log_info "Proceeding with Minikube deletion..."
            CLEANUP_MINIKUBE=true
        else
            log_info "Cleanup cancelled"
            exit 0
        fi
    else
        log_info "✓ Connected to Kubernetes cluster"
    fi
    echo ""

    # Step 2: Delete application namespace
    log_info "Step 2: Deleting application namespace (todo-app)..."
    kubectl delete namespace todo-app --ignore-not-found=true

    # Wait for namespace to be deleted
    log_info "Waiting for namespace deletion..."
    while kubectl get namespace todo-app &> /dev/null; do
        sleep 1
    done
    log_info "✓ Namespace deleted"
    echo ""

    # Step 3: Delete Kafka resources
    log_info "Step 3: Cleaning up Kafka resources..."
    kubectl delete kafkatopics --all -n kafka --ignore-not-found=true
    kubectl delete kafka --all -n kafka --ignore-not-found=true
    log_info "✓ Kafka topics and clusters deleted"
    echo ""

    # Step 4: Uninstall Dapr (optional)
    log_info "Step 4: Checking for Dapr installation..."
    if kubectl get namespace dapr-system &> /dev/null; then
        read -p "Uninstall Dapr? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            log_info "Uninstalling Dapr..."
            dapr uninstall -k || log_warn "Failed to uninstall Dapr via CLI (namespace may still exist)"
        else
            log_info "Keeping Dapr installed"
        fi
    fi
    echo ""

    # Step 5: Delete Minikube cluster (if requested)
    if [ "$CLEANUP_MINIKUBE" = true ]; then
        log_warn "Deleting Minikube cluster..."
        read -p "Are you sure you want to delete Minikube? This cannot be undone (yes/no): " confirm

        if [ "$confirm" = "yes" ]; then
            log_info "Deleting Minikube profile..."
            minikube delete -p minikube || log_error "Failed to delete Minikube"
            log_info "✓ Minikube cluster deleted"
        else
            log_info "Minikube deletion cancelled"
        fi
    elif [ "$KEEP_MINIKUBE" = false ]; then
        log_info "Minikube cluster kept running. Resources deleted."
    fi
    echo ""

    # Final Summary
    log_section "Cleanup Complete!"
    echo ""

    log_info "Deleted Resources:"
    log_info "  - todo-app namespace (and all contents)"
    log_info "  - Kafka topics and clusters"
    if [ "$CLEANUP_MINIKUBE" = true ]; then
        log_info "  - Minikube cluster"
    else
        log_info "  - Minikube cluster: NOT deleted (still running)"
    fi
    echo ""

    if [ "$CLEANUP_MINIKUBE" = false ]; then
        log_info "To restart deployment:"
        log_info "  ./scripts/deploy-minikube.sh"
        echo ""

        log_info "To delete Minikube cluster later:"
        log_info "  ./scripts/cleanup-minikube.sh --full"
        echo ""
    else
        log_info "To set up again:"
        log_info "  ./scripts/setup-minikube.sh"
        echo ""
    fi
}

################################################################################
# Entry Point
################################################################################

main "$@"
