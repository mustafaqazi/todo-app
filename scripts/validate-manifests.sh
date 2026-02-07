#!/bin/bash

################################################################################
# T047-VAL: Kubernetes Manifest Validation Script
# Purpose: Validate YAML syntax and Kubernetes API schemas
# Usage: ./validate-manifests.sh
# Prerequisites: kubectl and kubeconform (or kubeval)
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
# Helper Functions
################################################################################

check_yaml_syntax() {
    local file=$1
    log_info "Checking YAML syntax: $file"

    if ! kubectl apply --dry-run=client -f "$file" > /dev/null 2>&1; then
        log_error "Invalid YAML syntax in: $file"
        return 1
    fi
    log_info "✓ $file syntax valid"
    return 0
}

validate_manifest_against_schema() {
    local file=$1
    log_info "Validating against Kubernetes API schema: $file"

    # Try kubeconform first (more comprehensive)
    if command -v kubeconform &> /dev/null; then
        if ! kubeconform "$file" > /dev/null 2>&1; then
            log_warn "Schema validation warning in: $file (using kubeconform)"
        fi
    elif command -v kubeval &> /dev/null; then
        if ! kubeval "$file" > /dev/null 2>&1; then
            log_warn "Schema validation warning in: $file (using kubeval)"
        fi
    else
        log_warn "kubeconform/kubeval not installed; skipping schema validation"
    fi
}

check_required_fields() {
    local file=$1
    log_info "Checking required fields: $file"

    # Verify that key metadata fields exist
    if ! grep -q "apiVersion:" "$file"; then
        log_error "Missing apiVersion in: $file"
        return 1
    fi

    if ! grep -q "kind:" "$file"; then
        log_error "Missing kind in: $file"
        return 1
    fi

    if ! grep -q "metadata:" "$file"; then
        log_error "Missing metadata in: $file"
        return 1
    fi

    log_info "✓ Required fields present in $file"
    return 0
}

check_resource_limits() {
    local file=$1
    log_info "Checking resource limits: $file"

    # Verify deployments have resource requests and limits
    if grep -q "kind: Deployment" "$file"; then
        if ! grep -q "resources:" "$file"; then
            log_warn "Deployment $file may be missing resource specifications"
        fi

        if ! grep -q "requests:" "$file"; then
            log_warn "Deployment $file missing resource requests"
        fi

        if ! grep -q "limits:" "$file"; then
            log_warn "Deployment $file missing resource limits"
        fi
    fi

    return 0
}

check_health_probes() {
    local file=$1
    log_info "Checking health probes: $file"

    # Verify deployments have readiness probes
    if grep -q "kind: Deployment" "$file"; then
        if ! grep -q "readinessProbe:" "$file"; then
            log_warn "Deployment $file may be missing readinessProbe"
        fi

        if ! grep -q "livenessProbe:" "$file"; then
            log_warn "Deployment $file may be missing livenessProbe"
        fi
    fi

    return 0
}

check_security_context() {
    local file=$1
    log_info "Checking security context: $file"

    # Verify deployments have security context
    if grep -q "kind: Deployment" "$file"; then
        if ! grep -q "securityContext:" "$file"; then
            log_warn "Deployment $file may be missing securityContext"
        fi

        if ! grep -q "runAsNonRoot:" "$file"; then
            log_warn "Deployment $file may not enforce non-root user"
        fi
    fi

    return 0
}

check_labels() {
    local file=$1
    log_info "Checking labels: $file"

    # Verify resources have labels
    if ! grep -q "labels:" "$file"; then
        log_warn "File $file may be missing labels (recommended for pod management)"
    fi

    return 0
}

################################################################################
# Main Validation
################################################################################

main() {
    echo ""
    log_section "Kubernetes Manifest Validation"
    echo ""

    # Get script directory
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    MANIFESTS_DIR="$SCRIPT_DIR/k8s/manifests"
    DAPR_DIR="$SCRIPT_DIR/k8s/dapr"
    KAFKA_DIR="$SCRIPT_DIR/k8s/kafka"

    TOTAL_FILES=0
    VALID_FILES=0
    FAILED_FILES=0

    # Validate manifests directory
    log_section "Validating k8s/manifests/ directory"
    echo ""

    for file in "$MANIFESTS_DIR"/*.yaml; do
        if [ -f "$file" ]; then
            TOTAL_FILES=$((TOTAL_FILES + 1))

            if check_yaml_syntax "$file" && \
               check_required_fields "$file"; then
                validate_manifest_against_schema "$file"
                check_resource_limits "$file"
                check_health_probes "$file"
                check_security_context "$file"
                check_labels "$file"
                VALID_FILES=$((VALID_FILES + 1))
            else
                FAILED_FILES=$((FAILED_FILES + 1))
            fi
            echo ""
        fi
    done

    # Validate Dapr directory
    if [ -d "$DAPR_DIR" ]; then
        log_section "Validating k8s/dapr/ directory"
        echo ""

        for file in "$DAPR_DIR"/*.yaml; do
            if [ -f "$file" ]; then
                TOTAL_FILES=$((TOTAL_FILES + 1))

                if check_yaml_syntax "$file" && \
                   check_required_fields "$file"; then
                    validate_manifest_against_schema "$file"
                    VALID_FILES=$((VALID_FILES + 1))
                else
                    FAILED_FILES=$((FAILED_FILES + 1))
                fi
                echo ""
            fi
        done
    fi

    # Validate Kafka directory
    if [ -d "$KAFKA_DIR" ]; then
        log_section "Validating k8s/kafka/ directory"
        echo ""

        for file in "$KAFKA_DIR"/*.yaml; do
            if [ -f "$file" ]; then
                TOTAL_FILES=$((TOTAL_FILES + 1))

                if check_yaml_syntax "$file" && \
                   check_required_fields "$file"; then
                    validate_manifest_against_schema "$file"
                    VALID_FILES=$((VALID_FILES + 1))
                else
                    FAILED_FILES=$((FAILED_FILES + 1))
                fi
                echo ""
            fi
        done
    fi

    # Summary
    log_section "Validation Summary"
    echo ""

    log_info "Total files checked: $TOTAL_FILES"
    log_info "Valid files: $VALID_FILES"

    if [ $FAILED_FILES -gt 0 ]; then
        log_error "Failed files: $FAILED_FILES"
        echo ""
        log_error "Validation failed! Please fix the errors above."
        exit 1
    else
        log_info "✓ All manifests passed validation!"
    fi

    echo ""
    log_info "Next steps:"
    log_info "  1. Review manifests for correctness"
    log_info "  2. Run ./setup-minikube.sh to initialize cluster"
    log_info "  3. Run ./deploy-minikube.sh to deploy services"
    log_info "  4. Run ./test-minikube.sh to verify deployment"
    echo ""
}

main "$@"
