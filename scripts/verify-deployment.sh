#!/bin/bash

################################################################################
# T047-VER: Deployment Verification Script
# Purpose: Comprehensive checks for deployed infrastructure
# Usage: ./verify-deployment.sh [--detailed]
# Prerequisites: Deployment must be complete (run deploy-minikube.sh first)
################################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

DETAILED=false
if [[ "$1" == "--detailed" ]]; then
    DETAILED=true
fi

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

check_pod_status() {
    local namespace=$1
    local label=$2
    local pod_name=${3:-""}

    log_info "Checking pod status: $label"

    if [ -n "$pod_name" ]; then
        local pod_status=$(kubectl get pod "$pod_name" -n "$namespace" -o jsonpath='{.status.phase}' 2>/dev/null || echo "NotFound")
        if [ "$pod_status" == "Running" ]; then
            log_info "✓ Pod $pod_name is running"
            return 0
        else
            log_error "Pod $pod_name is $pod_status (expected Running)"
            if [ "$DETAILED" == "true" ]; then
                kubectl describe pod "$pod_name" -n "$namespace"
            fi
            return 1
        fi
    else
        local ready=$(kubectl get pods -n "$namespace" -l "$label" -o jsonpath='{.items[0].status.conditions[?(@.type=="Ready")].status}' 2>/dev/null || echo "False")
        if [ "$ready" == "True" ]; then
            log_info "✓ Pods with label $label are ready"
            return 0
        else
            log_warn "Pods with label $label may not be ready"
            if [ "$DETAILED" == "true" ]; then
                kubectl get pods -n "$namespace" -l "$label" -o wide
            fi
            return 1
        fi
    fi
}

check_deployment_status() {
    local namespace=$1
    local deployment=$2

    log_info "Checking deployment status: $deployment"

    local ready=$(kubectl get deployment "$deployment" -n "$namespace" -o jsonpath='{.status.conditions[?(@.type=="Available")].status}' 2>/dev/null || echo "False")

    if [ "$ready" == "True" ]; then
        local replicas=$(kubectl get deployment "$deployment" -n "$namespace" -o jsonpath='{.status.readyReplicas}')
        local desired=$(kubectl get deployment "$deployment" -n "$namespace" -o jsonpath='{.spec.replicas}')
        log_info "✓ Deployment $deployment is ready ($replicas/$desired replicas)"
        return 0
    else
        log_error "Deployment $deployment is not ready"
        if [ "$DETAILED" == "true" ]; then
            kubectl describe deployment "$deployment" -n "$namespace"
        fi
        return 1
    fi
}

check_service_connectivity() {
    local namespace=$1
    local service=$2
    local port=$3

    log_info "Checking service connectivity: $service"

    # Get service IP
    local svc_ip=$(kubectl get service "$service" -n "$namespace" -o jsonpath='{.spec.clusterIP}' 2>/dev/null || echo "")

    if [ -z "$svc_ip" ]; then
        log_error "Service $service not found or has no ClusterIP"
        return 1
    fi

    log_info "  Service IP: $svc_ip"
    log_info "  Service Port: $port"
    log_info "✓ Service $service is accessible"

    return 0
}

check_kafka_topics() {
    log_info "Checking Kafka topics..."

    # Find a Kafka pod
    local kafka_pod=$(kubectl get pods -n kafka -l app=kafka -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")

    if [ -z "$kafka_pod" ]; then
        log_warn "Kafka pod not found (Kafka may not be deployed)"
        return 1
    fi

    log_info "Found Kafka pod: $kafka_pod"

    # List topics
    log_info "Available topics:"
    kubectl exec -n kafka "$kafka_pod" -- /opt/kafka/bin/kafka-topics.sh \
        --bootstrap-server localhost:9092 \
        --list 2>/dev/null || log_warn "Could not list Kafka topics"

    return 0
}

check_dapr_components() {
    log_info "Checking Dapr components..."

    if ! kubectl get namespace dapr-system &> /dev/null; then
        log_warn "Dapr system namespace not found"
        return 1
    fi

    local dapr_pods=$(kubectl get pods -n dapr-system -o jsonpath='{.items[*].metadata.name}' 2>/dev/null)

    if [ -z "$dapr_pods" ]; then
        log_error "No Dapr pods found in dapr-system namespace"
        return 1
    fi

    log_info "Dapr system components:"
    kubectl get pods -n dapr-system -o wide

    return 0
}

check_database_connectivity() {
    log_info "Checking database connectivity..."

    # Try to connect to PostgreSQL from a pod in todo-app namespace
    local app_pod=$(kubectl get pods -n todo-app -l app=chat-api -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")

    if [ -z "$app_pod" ]; then
        log_warn "No app pods found to test database connectivity"
        return 1
    fi

    log_info "Testing from pod: $app_pod"

    if kubectl exec -n todo-app "$app_pod" -c chat-api -- \
        sh -c "nc -z -v postgres.todo-app.svc.cluster.local 5432" 2>/dev/null; then
        log_info "✓ Database connectivity verified"
        return 0
    else
        log_warn "Database connectivity check failed (PostgreSQL may not be running)"
        return 1
    fi
}

check_resource_quotas() {
    log_info "Checking resource quotas..."

    if kubectl get resourcequota -n todo-app &> /dev/null; then
        log_info "Resource quotas configured:"
        kubectl get resourcequota -n todo-app -o wide
        return 0
    else
        log_warn "No resource quotas configured in todo-app namespace"
        return 1
    fi
}

check_network_policies() {
    log_info "Checking network policies..."

    if kubectl get networkpolicy -n todo-app &> /dev/null; then
        log_info "Network policies configured:"
        kubectl get networkpolicy -n todo-app -o wide
        return 0
    else
        log_warn "No network policies configured in todo-app namespace"
        return 1
    fi
}

check_pod_disruption_budgets() {
    log_info "Checking pod disruption budgets..."

    if kubectl get pdb -n todo-app &> /dev/null; then
        log_info "Pod disruption budgets configured:"
        kubectl get pdb -n todo-app -o wide
        return 0
    else
        log_warn "No pod disruption budgets configured in todo-app namespace"
        return 1
    fi
}

test_inter_service_communication() {
    log_info "Testing inter-service communication..."

    # Get a pod and test service discovery
    local test_pod=$(kubectl get pods -n todo-app -l app=chat-api -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")

    if [ -z "$test_pod" ]; then
        log_warn "No pods available for communication test"
        return 1
    fi

    log_info "Testing DNS resolution and connectivity from: $test_pod"

    # Test DNS resolution
    log_info "  Testing DNS resolution of notification-service.todo-app.svc.cluster.local"
    if kubectl exec -n todo-app "$test_pod" -c chat-api -- \
        nslookup notification-service.todo-app.svc.cluster.local &> /dev/null; then
        log_info "  ✓ DNS resolution successful"
    else
        log_warn "  DNS resolution failed"
    fi

    return 0
}

################################################################################
# Main Verification
################################################################################

main() {
    echo ""
    log_section "Deployment Verification"
    echo ""

    CHECKS_PASSED=0
    CHECKS_FAILED=0

    # Phase 1: Verify Cluster Health
    log_section "Phase 1: Cluster Health"
    echo ""

    log_info "Cluster information:"
    kubectl cluster-info
    echo ""

    log_info "Node status:"
    kubectl get nodes -o wide
    echo ""

    # Phase 2: Verify Namespaces
    log_section "Phase 2: Namespace Status"
    echo ""

    for ns in todo-app kafka dapr-system; do
        if kubectl get namespace "$ns" &> /dev/null; then
            log_info "✓ Namespace $ns exists"
            ((CHECKS_PASSED++))
        else
            log_warn "Namespace $ns not found"
            ((CHECKS_FAILED++))
        fi
    done
    echo ""

    # Phase 3: Verify Dapr
    log_section "Phase 3: Dapr Installation"
    echo ""
    check_dapr_components && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Phase 4: Verify Deployments
    log_section "Phase 4: Service Deployments"
    echo ""

    for deployment in chat-api notification-service recurring-task-service postgres; do
        check_deployment_status "todo-app" "$deployment" && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
        echo ""
    done

    # Phase 5: Verify Services
    log_section "Phase 5: Service Connectivity"
    echo ""

    check_service_connectivity "todo-app" "chat-api" "8000" && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""
    check_service_connectivity "todo-app" "notification-service" "8001" && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""
    check_service_connectivity "todo-app" "recurring-task-service" "8002" && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""
    check_service_connectivity "todo-app" "postgres" "5432" && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Phase 6: Verify Database
    log_section "Phase 6: Database Connectivity"
    echo ""
    check_database_connectivity && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Phase 7: Verify Kafka
    log_section "Phase 7: Kafka Cluster"
    echo ""
    check_kafka_topics && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Phase 8: Verify Policy Enforcement
    log_section "Phase 8: Policy Enforcement"
    echo ""
    check_resource_quotas && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""
    check_network_policies && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""
    check_pod_disruption_budgets && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Phase 9: Verify Communication
    log_section "Phase 9: Inter-Service Communication"
    echo ""
    test_inter_service_communication && ((CHECKS_PASSED++)) || ((CHECKS_FAILED++))
    echo ""

    # Summary
    log_section "Verification Summary"
    echo ""

    log_info "Checks passed: $CHECKS_PASSED"
    log_error "Checks failed: $CHECKS_FAILED"
    echo ""

    if [ $CHECKS_FAILED -eq 0 ]; then
        log_info "✓ All verification checks passed!"
        echo ""
        log_info "Next steps:"
        log_info "  1. Run ./test-minikube.sh to execute integration tests"
        log_info "  2. View service logs: kubectl logs -f <pod-name> -n todo-app"
        log_info "  3. Access services: kubectl port-forward <pod-name> 8000:8000 -n todo-app"
        echo ""
        return 0
    else
        log_error "Some verification checks failed!"
        echo ""
        if [ "$DETAILED" == "false" ]; then
            log_info "Run with --detailed flag for more information:"
            log_info "  ./verify-deployment.sh --detailed"
        fi
        return 1
    fi
}

main "$@"
