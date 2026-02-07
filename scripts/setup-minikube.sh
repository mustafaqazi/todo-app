#!/bin/bash

################################################################################
# T050: Minikube Setup Script
# Purpose: Initialize Minikube cluster with Dapr, Strimzi, Kafka, and prerequisites
# Usage: ./setup-minikube.sh [--cleanup]
# Time: ~30 minutes for initial setup
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'  # No Color

# Configuration
MINIKUBE_PROFILE="minikube"
MINIKUBE_MEMORY="6144"      # 6GB
MINIKUBE_CPUS="4"
MINIKUBE_DRIVER="docker"    # or "virtualbox", "kvm2"
DAPR_VERSION="1.12.0"
STRIMZI_VERSION="0.35.0"
KUBECTL_TIMEOUT="300s"

# Flags
CLEANUP_MODE=false

# Parse command line arguments
if [[ "$1" == "--cleanup" ]]; then
    CLEANUP_MODE=true
fi

################################################################################
# Helper Functions
################################################################################

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisite() {
    local cmd=$1
    local name=$2

    if ! command -v "$cmd" &> /dev/null; then
        log_error "Required tool '$name' not found. Please install it first."
        log_info "Installation guide: https://minikube.sigs.k8s.io/"
        exit 1
    fi
    log_info "✓ $name is installed"
}

wait_for_rollout() {
    local deployment=$1
    local namespace=$2
    local timeout=${3:-300}

    log_info "Waiting for $deployment deployment to be ready (timeout: ${timeout}s)..."
    kubectl rollout status deployment/"$deployment" \
        -n "$namespace" \
        --timeout="${timeout}s" || {
        log_error "Deployment $deployment failed to become ready"
        kubectl describe deployment "$deployment" -n "$namespace"
        exit 1
    }
}

wait_for_pod() {
    local label=$1
    local namespace=$2
    local timeout=${3:-300}

    log_info "Waiting for pods with label $label in namespace $namespace (timeout: ${timeout}s)..."
    kubectl wait --for=condition=Ready pod \
        -l "$label" \
        -n "$namespace" \
        --timeout="${timeout}s" || {
        log_error "Pods failed to become ready"
        kubectl get pods -n "$namespace" -l "$label"
        exit 1
    }
}

################################################################################
# Main Setup
################################################################################

main() {
    echo ""
    log_info "=========================================="
    log_info "Phase 5: Minikube Cluster Setup"
    log_info "=========================================="
    echo ""

    # Step 1: Check Prerequisites
    log_info "Step 1: Checking prerequisites..."
    check_prerequisite "minikube" "Minikube"
    check_prerequisite "kubectl" "kubectl"
    check_prerequisite "docker" "Docker"
    echo ""

    # Step 2: Start Minikube Cluster
    log_info "Step 2: Starting Minikube cluster..."
    if minikube status -p "$MINIKUBE_PROFILE" &> /dev/null; then
        log_warn "Minikube cluster already running. Skipping start..."
    else
        log_info "Starting Minikube with $MINIKUBE_CPUS CPUs and ${MINIKUBE_MEMORY}MB memory..."
        minikube start \
            -p "$MINIKUBE_PROFILE" \
            --driver="$MINIKUBE_DRIVER" \
            --cpus="$MINIKUBE_CPUS" \
            --memory="$MINIKUBE_MEMORY" \
            --disk-size="50g" \
            --kubernetes-version="latest"
        log_info "✓ Minikube cluster started"
    fi

    # Set kubectl context
    kubectl config use-context "$MINIKUBE_PROFILE"
    echo ""

    # Step 3: Enable Addons
    log_info "Step 3: Enabling Minikube addons..."
    for addon in ingress dashboard metrics-server; do
        log_info "Enabling addon: $addon"
        minikube addons enable "$addon" -p "$MINIKUBE_PROFILE" || \
            log_warn "Failed to enable addon: $addon (might already be enabled)"
    done
    log_info "✓ Addons enabled"
    echo ""

    # Step 4: Verify Cluster Health
    log_info "Step 4: Verifying cluster health..."
    log_info "Cluster info:"
    kubectl cluster-info
    log_info "Nodes:"
    kubectl get nodes -o wide
    echo ""

    # Step 5: Install Dapr
    log_info "Step 5: Installing Dapr runtime..."
    if kubectl get namespace dapr-system &> /dev/null; then
        log_warn "Dapr already installed. Skipping installation..."
    else
        log_info "Installing Dapr CLI (if not already installed)..."
        if ! command -v dapr &> /dev/null; then
            log_info "Downloading and installing Dapr CLI..."
            curl -s https://raw.githubusercontent.com/dapr/cli/master/install/install.sh | bash
            log_info "✓ Dapr CLI installed"
        else
            log_info "✓ Dapr CLI already installed"
        fi

        log_info "Installing Dapr to Kubernetes..."
        dapr init -k --runtime-version="$DAPR_VERSION" || {
            log_error "Failed to install Dapr"
            exit 1
        }
        log_info "✓ Dapr installed"
    fi

    # Wait for Dapr to be ready
    log_info "Waiting for Dapr to be ready..."
    wait_for_pod "app=dapr-sentry" "dapr-system" "120"
    wait_for_pod "app=dapr-dashboard" "dapr-system" "120"
    wait_for_pod "app=dapr-operator" "dapr-system" "120"
    log_info "✓ Dapr is ready"
    echo ""

    # Step 6: Install Strimzi Operator (Kafka)
    log_info "Step 6: Installing Strimzi Kafka operator..."
    kubectl create namespace kafka || log_warn "Kafka namespace already exists"

    # Install Strimzi operator
    log_info "Installing Strimzi operator (version $STRIMZI_VERSION)..."
    kubectl apply -f \
        "https://github.com/strimzi/strimzi-kafka-operator/releases/download/$STRIMZI_VERSION/strimzi-cluster-operator-$STRIMZI_VERSION.yaml" \
        -n kafka || {
        log_error "Failed to install Strimzi operator"
        exit 1
    }

    # Wait for Strimzi operator to be ready
    log_info "Waiting for Strimzi operator to be ready..."
    wait_for_pod "name=strimzi-cluster-operator" "kafka" "120"
    log_info "✓ Strimzi operator is ready"
    echo ""

    # Step 7: Deploy Kafka Cluster
    log_info "Step 7: Deploying Kafka cluster..."
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

    if [ ! -f "$SCRIPT_DIR/k8s/kafka/kafka-cluster.yaml" ]; then
        log_error "Kafka cluster manifest not found: $SCRIPT_DIR/k8s/kafka/kafka-cluster.yaml"
        exit 1
    fi

    kubectl apply -f "$SCRIPT_DIR/k8s/kafka/kafka-cluster.yaml"
    log_info "✓ Kafka cluster manifest applied"

    # Wait for Kafka broker to be ready
    log_info "Waiting for Kafka broker to be ready (this may take 2-3 minutes)..."
    sleep 10
    wait_for_pod "strimzi.io/kind=Kafka" "kafka" "300"
    log_info "✓ Kafka broker is ready"
    echo ""

    # Step 8: Deploy Kafka Topics
    log_info "Step 8: Creating Kafka topics..."
    kubectl apply -f "$SCRIPT_DIR/k8s/kafka/kafka-topics.yaml"
    log_info "✓ Kafka topics created"

    # Verify topics
    log_info "Waiting for topics to be ready..."
    sleep 5
    kubectl get kafkatopics -n kafka
    echo ""

    # Step 9: Create Application Namespace and RBAC
    log_info "Step 9: Creating application namespace and RBAC..."
    kubectl create namespace todo-app || log_warn "todo-app namespace already exists"

    # Create service accounts (already defined in deployments, but explicit creation helps)
    kubectl create serviceaccount chat-api -n todo-app || log_warn "chat-api service account already exists"
    kubectl create serviceaccount notification-service -n todo-app || log_warn "notification-service service account already exists"
    kubectl create serviceaccount recurring-task-service -n todo-app || log_warn "recurring-task-service service account already exists"
    log_info "✓ Service accounts created"
    echo ""

    # Step 10: Create ConfigMap and Secrets
    log_info "Step 10: Creating ConfigMaps and Secrets..."
    kubectl apply -f "$SCRIPT_DIR/k8s/manifests/configmap.yaml"
    log_info "✓ ConfigMap created"

    # For secrets, use placeholder values for Minikube
    log_info "Creating secrets with placeholder values (IMPORTANT: Update with real values before production)..."
    kubectl create secret generic app-secrets \
        -n todo-app \
        --from-literal=JWT_SECRET="minikube-dev-secret-change-in-production" \
        --from-literal=DATABASE_PASSWORD="todo_password" \
        --from-literal=SENDGRID_API_KEY="placeholder-sendgrid-key" \
        --from-literal=FIREBASE_SERVICE_ACCOUNT_JSON='{"type":"service_account"}' \
        --from-literal=FCM_API_KEY="placeholder-fcm-key" \
        --from-literal=BETTER_AUTH_SECRET="placeholder-better-auth" \
        --from-literal=COHERE_API_KEY="placeholder-cohere-key" \
        --from-literal=SENTRY_DSN="placeholder-sentry-dsn" \
        --dry-run=client -o yaml | kubectl apply -f - || true

    log_info "✓ Secrets created (⚠️  update with real values for production)"
    echo ""

    # Step 11: Deploy Dapr Components
    log_info "Step 11: Deploying Dapr components..."
    kubectl apply -f "$SCRIPT_DIR/k8s/dapr/components.yaml"
    log_info "✓ Dapr components deployed"
    echo ""

    # Step 12: Enable Dapr sidecar injection
    log_info "Step 12: Enabling Dapr sidecar injection for todo-app namespace..."
    kubectl label namespace todo-app dapr.io/enabled=true || log_warn "Namespace label already exists"
    kubectl annotate namespace todo-app dapr.io/sidecar-injection=enabled --overwrite=true
    log_info "✓ Dapr sidecar injection enabled"
    echo ""

    # Step 13: Deploy PostgreSQL (optional, for local development)
    log_info "Step 13: Deploying PostgreSQL database..."
    if ! kubectl get deployment postgres -n todo-app &> /dev/null; then
        log_info "PostgreSQL not found. Installing..."
        kubectl create configmap postgres-init-script \
            -n todo-app \
            --from-literal=init.sql="CREATE USER todo_user WITH PASSWORD 'todo_password'; CREATE DATABASE todo_db OWNER todo_user;" \
            --dry-run=client -o yaml | kubectl apply -f - || true

        # Apply PostgreSQL deployment (you should have this manifest)
        if [ -f "$SCRIPT_DIR/k8s/manifests/postgres-deployment.yaml" ]; then
            kubectl apply -f "$SCRIPT_DIR/k8s/manifests/postgres-deployment.yaml"
        else
            log_warn "PostgreSQL deployment manifest not found. Skipping..."
        fi
    else
        log_info "✓ PostgreSQL already running"
    fi
    echo ""

    # Final Summary
    echo ""
    log_info "=========================================="
    log_info "✓ Minikube Cluster Setup Complete!"
    log_info "=========================================="
    echo ""

    log_info "Cluster Information:"
    log_info "  Profile: $MINIKUBE_PROFILE"
    log_info "  Driver: $MINIKUBE_DRIVER"
    log_info "  CPUs: $MINIKUBE_CPUS"
    log_info "  Memory: ${MINIKUBE_MEMORY}MB"
    echo ""

    log_info "Installed Components:"
    log_info "  - Kubernetes cluster"
    log_info "  - Dapr runtime (version $DAPR_VERSION)"
    log_info "  - Strimzi Kafka operator (version $STRIMZI_VERSION)"
    log_info "  - Kafka cluster (1 broker)"
    log_info "  - Kafka topics (task-events, reminders, task-updates)"
    log_info "  - ConfigMap and Secrets"
    log_info "  - Service accounts and namespaces"
    echo ""

    log_info "Next Steps:"
    log_info "1. Build Docker images:"
    log_info "   docker build -f backend/Dockerfile -t todo-app-backend:latest ."
    log_info "   docker build -f notification-service/Dockerfile -t todo-app-notification-service:latest ."
    log_info "   docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-task-service:latest ."
    echo ""
    log_info "2. Load images into Minikube:"
    log_info "   minikube image load todo-app-backend:latest -p $MINIKUBE_PROFILE"
    log_info "   minikube image load todo-app-notification-service:latest -p $MINIKUBE_PROFILE"
    log_info "   minikube image load todo-app-recurring-task-service:latest -p $MINIKUBE_PROFILE"
    echo ""
    log_info "3. Deploy services:"
    log_info "   ./scripts/deploy-minikube.sh"
    echo ""
    log_info "4. Verify deployment:"
    log_info "   kubectl get pods -n todo-app"
    log_info "   kubectl logs -n todo-app deployment/chat-api"
    echo ""
    log_info "5. Access services:"
    log_info "   kubectl port-forward -n todo-app svc/chat-api 8000:8000"
    echo ""

    log_info "Troubleshooting:"
    log_info "  - Check pod status: kubectl get pods -n todo-app"
    log_info "  - View logs: kubectl logs -n todo-app <pod-name>"
    log_info "  - Describe pod: kubectl describe pod -n todo-app <pod-name>"
    log_info "  - Check Dapr sidecars: kubectl logs -n todo-app <pod-name> -c daprd"
    log_info "  - Check Kafka: kubectl get kafka -n kafka"
    log_info "  - Check topics: kubectl get kafkatopics -n kafka"
    echo ""
}

################################################################################
# Cleanup Function
################################################################################

cleanup() {
    log_warn "Cleanup mode enabled. This will delete Minikube cluster."
    read -p "Are you sure? (yes/no): " confirm

    if [ "$confirm" != "yes" ]; then
        log_info "Cleanup cancelled."
        exit 0
    fi

    log_info "Deleting Minikube cluster..."
    minikube delete -p "$MINIKUBE_PROFILE"
    log_info "✓ Minikube cluster deleted"
}

################################################################################
# Entry Point
################################################################################

if [ "$CLEANUP_MODE" = true ]; then
    cleanup
else
    main
fi
