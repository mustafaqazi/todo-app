#!/bin/bash

################################################################################
# T050: Minikube Deployment Script
# Purpose: Deploy all microservices to Minikube cluster
# Usage: ./deploy-minikube.sh
# Prerequisites: setup-minikube.sh must have been run first
# Time: ~5 minutes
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
# Main Deployment
################################################################################

main() {
    echo ""
    log_section "Phase 5: Minikube Deployment"
    echo ""

    # Get script directory
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

    # Step 1: Verify kubectl connection
    log_info "Step 1: Verifying kubectl connection..."
    if ! kubectl cluster-info &> /dev/null; then
        log_error "kubectl cannot connect to cluster. Is Minikube running?"
        exit 1
    fi
    log_info "✓ Connected to Kubernetes cluster"
    echo ""

    # Step 2: Verify namespace exists
    log_info "Step 2: Verifying todo-app namespace..."
    kubectl get namespace todo-app || {
        log_error "Namespace todo-app not found. Run setup-minikube.sh first."
        exit 1
    }
    log_info "✓ Namespace exists"
    echo ""

    # Step 3: Build and load Docker images
    log_info "Step 3: Building Docker images..."
    cd "$SCRIPT_DIR"

    for dockerfile_info in \
        "backend/Dockerfile:todo-app-backend:latest" \
        "notification-service/Dockerfile:todo-app-notification-service:latest" \
        "recurring-task-service/Dockerfile:todo-app-recurring-task-service:latest"
    do
        IFS=':' read -r dockerfile image_name <<< "$dockerfile_info"

        if [ ! -f "$dockerfile" ]; then
            log_warn "Dockerfile not found: $dockerfile (skipping)"
            continue
        fi

        log_info "Building image: $image_name from $dockerfile"
        docker build -f "$dockerfile" -t "$image_name" . || {
            log_error "Failed to build image: $image_name"
            exit 1
        }

        log_info "Loading image into Minikube: $image_name"
        minikube image load "$image_name" -p minikube || {
            log_error "Failed to load image: $image_name"
            exit 1
        }
    done
    log_info "✓ All Docker images built and loaded"
    echo ""

    # Step 4: Deploy ConfigMap and Secrets
    log_info "Step 4: Deploying ConfigMap and Secrets..."
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/configmap.yaml"

    # Create secrets if they don't exist (using placeholders for Minikube)
    if ! kubectl get secret app-secrets -n todo-app &> /dev/null; then
        log_info "Creating secrets with placeholder values..."
        kubectl create secret generic app-secrets \
            -n todo-app \
            --from-literal=JWT_SECRET="minikube-dev-secret-change-in-production" \
            --from-literal=DATABASE_PASSWORD="todo_password" \
            --from-literal=SENDGRID_API_KEY="placeholder-sendgrid-key" \
            --from-literal=FIREBASE_SERVICE_ACCOUNT_JSON='{"type":"service_account"}' \
            --from-literal=FCM_API_KEY="placeholder-fcm-key" \
            --from-literal=BETTER_AUTH_SECRET="placeholder-better-auth" \
            --from-literal=COHERE_API_KEY="placeholder-cohere-key" \
            --from-literal=SENTRY_DSN="placeholder-sentry-dsn"
    fi
    log_info "✓ ConfigMap and Secrets deployed"
    echo ""

    # Step 5: Deploy Chat API
    log_info "Step 5: Deploying Chat API..."
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/chat-api-deployment.yaml"
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/chat-api-service.yaml"

    log_info "Waiting for Chat API to be ready..."
    kubectl rollout status deployment/chat-api -n todo-app --timeout=120s || {
        log_error "Chat API deployment failed"
        kubectl describe deployment chat-api -n todo-app
        exit 1
    }
    log_info "✓ Chat API deployed and ready"
    echo ""

    # Step 6: Deploy Notification Service
    log_info "Step 6: Deploying Notification Service..."
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/notification-service-deployment.yaml"
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/notification-service.yaml"

    log_info "Waiting for Notification Service to be ready..."
    kubectl rollout status deployment/notification-service -n todo-app --timeout=120s || {
        log_error "Notification Service deployment failed"
        kubectl describe deployment notification-service -n todo-app
        exit 1
    }
    log_info "✓ Notification Service deployed and ready"
    echo ""

    # Step 7: Deploy Recurring Task Service
    log_info "Step 7: Deploying Recurring Task Service..."
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/recurring-task-service-deployment.yaml"
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/recurring-task-service.yaml"

    log_info "Waiting for Recurring Task Service to be ready..."
    kubectl rollout status deployment/recurring-task-service -n todo-app --timeout=120s || {
        log_error "Recurring Task Service deployment failed"
        kubectl describe deployment recurring-task-service -n todo-app
        exit 1
    }
    log_info "✓ Recurring Task Service deployed and ready"
    echo ""

    # Step 8: Verify all deployments
    log_info "Step 8: Verifying all deployments..."
    echo ""
    log_info "Deployment status:"
    kubectl get deployments -n todo-app -o wide
    echo ""

    log_info "Pod status:"
    kubectl get pods -n todo-app -o wide
    echo ""

    # Step 9: Verify services
    log_info "Step 9: Verifying services..."
    kubectl get services -n todo-app -o wide
    echo ""

    # Step 10: Verify Dapr sidecars
    log_info "Step 10: Verifying Dapr sidecars..."
    for pod in $(kubectl get pods -n todo-app -o jsonpath='{.items[*].metadata.name}'); do
        sidecar_status=$(kubectl get pod "$pod" -n todo-app -o jsonpath='{.status.containerStatuses[?(@.name=="daprd")].ready}' 2>/dev/null || echo "false")
        if [ "$sidecar_status" == "true" ]; then
            log_info "✓ $pod has Dapr sidecar running"
        else
            log_warn "⚠️  $pod may not have Dapr sidecar running (check pod logs)"
        fi
    done
    echo ""

    # Final Summary
    log_section "Deployment Complete!"
    echo ""

    log_info "All services deployed successfully!"
    echo ""

    log_info "Service Endpoints:"
    log_info "  Chat API: http://localhost:8000 (port-forward required)"
    log_info "  Notification Service: http://localhost:8001 (port-forward required)"
    log_info "  Recurring Task Service: http://localhost:8002 (port-forward required)"
    echo ""

    log_info "Useful Commands:"
    log_info "  # Port forwarding for Chat API"
    log_info "  kubectl port-forward -n todo-app svc/chat-api 8000:8000"
    echo ""
    log_info "  # View logs for Chat API"
    log_info "  kubectl logs -n todo-app -l app=chat-api -f"
    echo ""
    log_info "  # Check Dapr sidecar logs"
    log_info "  kubectl logs -n todo-app <pod-name> -c daprd -f"
    echo ""
    log_info "  # View all resources in todo-app namespace"
    log_info "  kubectl get all -n todo-app"
    echo ""
    log_info "  # Describe pod (for troubleshooting)"
    log_info "  kubectl describe pod -n todo-app <pod-name>"
    echo ""

    log_info "Next Steps:"
    log_info "1. Run tests: ./scripts/test-minikube.sh"
    log_info "2. Clean up: ./scripts/cleanup-minikube.sh"
    echo ""
}

################################################################################
# Entry Point
################################################################################

main
