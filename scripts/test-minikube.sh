#!/bin/bash

################################################################################
# T050: Minikube Testing Script
# Purpose: Run comprehensive test suite against deployed Minikube services
# Usage: ./test-minikube.sh [--unit] [--integration] [--e2e] [--load] [--all]
# Default: All tests
# Time: ~30 minutes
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
# Test Execution
################################################################################

main() {
    echo ""
    log_section "Phase 5: Minikube Testing"
    echo ""

    # Get script directory
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    cd "$SCRIPT_DIR"

    # Parse command line arguments
    RUN_UNIT=false
    RUN_INTEGRATION=false
    RUN_E2E=false
    RUN_LOAD=false
    RUN_ALL=false

    if [ $# -eq 0 ]; then
        RUN_ALL=true
    else
        for arg in "$@"; do
            case $arg in
                --unit) RUN_UNIT=true ;;
                --integration) RUN_INTEGRATION=true ;;
                --e2e) RUN_E2E=true ;;
                --load) RUN_LOAD=true ;;
                --all) RUN_ALL=true ;;
            esac
        done
    fi

    if [ "$RUN_ALL" = true ]; then
        RUN_UNIT=true
        RUN_INTEGRATION=true
        RUN_E2E=true
        RUN_LOAD=true
    fi

    # Step 1: Verify cluster health
    log_info "Step 1: Verifying cluster health..."
    if ! kubectl cluster-info &> /dev/null; then
        log_error "kubectl cannot connect to cluster"
        exit 1
    fi

    # Check if all pods are running
    READY_PODS=$(kubectl get pods -n todo-app --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)
    TOTAL_PODS=$(kubectl get pods -n todo-app --no-headers 2>/dev/null | wc -l)

    log_info "Pod status: $READY_PODS/$TOTAL_PODS running"
    kubectl get pods -n todo-app

    if [ "$READY_PODS" -lt 3 ]; then
        log_warn "⚠️  Not all pods are running. Some tests may fail."
    fi
    echo ""

    # Step 2: Set up test environment
    log_info "Step 2: Setting up test environment..."
    export DATABASE_URL="sqlite+aiosqlite:///./test.db"
    export DAPR_HOST="localhost"
    export DAPR_PORT="3500"
    export KAFKA_BROKERS="localhost:29092"  # Minikube forwarded Kafka port

    log_info "✓ Test environment configured"
    echo ""

    # Step 3: Unit Tests
    if [ "$RUN_UNIT" = true ]; then
        log_section "Running Unit Tests"

        if [ ! -d "tests/unit" ]; then
            log_warn "Unit tests directory not found: tests/unit"
        else
            log_info "Running unit tests..."
            pytest tests/unit/ -v --tb=short --cov=backend --cov-report=term-missing:skip-covered || {
                log_error "Unit tests failed"
                # Don't exit, continue with other tests
            }
        fi
        echo ""
    fi

    # Step 4: Integration Tests
    if [ "$RUN_INTEGRATION" = true ]; then
        log_section "Running Integration Tests"

        if [ ! -d "tests/integration" ]; then
            log_warn "Integration tests directory not found: tests/integration"
        else
            log_info "Running integration tests..."

            # Set up port forwarding for API in background
            log_info "Setting up port forwarding for API..."
            kubectl port-forward -n todo-app svc/chat-api 8000:8000 > /dev/null 2>&1 &
            PORTFWD_PID=$!
            sleep 2

            pytest tests/integration/ -v --tb=short || {
                log_error "Integration tests failed"
                kill $PORTFWD_PID 2>/dev/null || true
                # Don't exit, continue with other tests
            }

            # Clean up port forwarding
            kill $PORTFWD_PID 2>/dev/null || true
        fi
        echo ""
    fi

    # Step 5: End-to-End Tests
    if [ "$RUN_E2E" = true ]; then
        log_section "Running End-to-End Tests"

        if [ ! -d "tests/e2e" ]; then
            log_warn "E2E tests directory not found: tests/e2e"
        else
            log_info "Running E2E tests..."

            # Set up port forwarding for API in background
            log_info "Setting up port forwarding for API..."
            kubectl port-forward -n todo-app svc/chat-api 8000:8000 > /dev/null 2>&1 &
            PORTFWD_PID=$!
            sleep 2

            pytest tests/e2e/ -v --tb=short || {
                log_error "E2E tests failed"
                kill $PORTFWD_PID 2>/dev/null || true
                # Don't exit, continue with load tests
            }

            # Clean up port forwarding
            kill $PORTFWD_PID 2>/dev/null || true
        fi
        echo ""
    fi

    # Step 6: Load/Performance Tests
    if [ "$RUN_LOAD" = true ]; then
        log_section "Running Load Tests"

        if [ ! -f "tests/load/test_load.k6.js" ] && [ ! -f "tests/load/test_load.py" ]; then
            log_warn "Load test files not found"
        else
            log_info "Running load tests..."

            # Set up port forwarding for API in background
            log_info "Setting up port forwarding for API..."
            kubectl port-forward -n todo-app svc/chat-api 8000:8000 > /dev/null 2>&1 &
            PORTFWD_PID=$!
            sleep 2

            # Check if k6 is installed
            if command -v k6 &> /dev/null; then
                if [ -f "tests/load/test_load.k6.js" ]; then
                    log_info "Running k6 load test..."
                    k6 run tests/load/test_load.k6.js --duration 60s --vus 10 || true
                fi
            else
                log_warn "k6 not installed. To install: npm install -g k6"
            fi

            # Clean up port forwarding
            kill $PORTFWD_PID 2>/dev/null || true
        fi
        echo ""
    fi

    # Final Summary
    log_section "Testing Summary"
    echo ""

    log_info "Test execution complete!"
    echo ""

    # Generate coverage report
    if command -v pytest &> /dev/null; then
        if [ -f ".coverage" ]; then
            log_info "Code coverage report:"
            coverage report --skip-covered || true
            echo ""
        fi
    fi

    log_info "Logs and Artifacts:"
    log_info "  - pytest: .pytest_cache/"
    log_info "  - coverage: .coverage"
    log_info "  - k6 results: stdout (search for 'summary' in output)"
    echo ""

    log_info "Useful debugging commands:"
    log_info "  # Tail service logs"
    log_info "  kubectl logs -n todo-app -l app=chat-api -f"
    echo ""
    log_info "  # Check resource usage"
    log_info "  kubectl top pods -n todo-app"
    echo ""
    log_info "  # Describe pod for errors"
    log_info "  kubectl describe pod -n todo-app <pod-name>"
    echo ""

    log_info "Next Steps:"
    log_info "1. Review test results above"
    log_info "2. Check logs for failures: kubectl logs -n todo-app <pod-name>"
    log_info "3. Run specific test suite: ./test-minikube.sh --unit"
    log_info "4. Clean up: ./scripts/cleanup-minikube.sh"
    echo ""
}

################################################################################
# Entry Point
################################################################################

main "$@"
