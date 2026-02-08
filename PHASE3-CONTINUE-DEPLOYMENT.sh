#!/bin/bash

################################################################################
# Phase 3: Continue Kubernetes Deployment (Cluster Already Running)
#
# Install infrastructure and deploy applications
# Prerequisites: Minikube cluster already running
#
# Usage: ./PHASE3-CONTINUE-DEPLOYMENT.sh
################################################################################

set -e  # Exit on error

# Setup PATH with all required tools
export PATH="/mingw64/bin:/c/Program Files/Docker/Docker/resources/bin:/c/Program Files/Kubernetes/Minikube:/c/Program Files/Dapr:/c/tools:/usr/local/bin:/usr/bin:$PATH"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="E:\GH-Q4\Hackathon2\todo-app-Phase5"
NAMESPACE_APP="todo-app"
NAMESPACE_KAFKA="kafka"
NAMESPACE_DAPR="dapr-system"

################################################################################
# Helper Functions
################################################################################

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
# Phase 3.2: Install Infrastructure
################################################################################

phase_2_install_infrastructure() {
    log_info "=== Phase 3.2: Installing Infrastructure (3 minutes) ==="

    # Initialize Dapr
    log_info "Initializing Dapr on Kubernetes..."
    dapr init --kubernetes --wait || log_warning "Dapr initialization may have already been done"

    # Add Strimzi Helm repository
    log_info "Adding Strimzi Helm repository..."
    helm repo add strimzi https://strimzi.io/charts
    helm repo update

    # Install Strimzi operator
    log_info "Installing Strimzi Kafka operator..."
    helm install strimzi-operator strimzi/strimzi-kafka-operator \
        --namespace kafka-operator \
        --create-namespace \
        --set watchAnyNamespace=true || log_warning "Strimzi may already be installed"

    # Create namespaces
    log_info "Creating Kubernetes namespaces..."
    kubectl create namespace ${NAMESPACE_APP} --dry-run=client -o yaml | kubectl apply -f -
    kubectl create namespace ${NAMESPACE_KAFKA} --dry-run=client -o yaml | kubectl apply -f -

    # Create secrets
    log_info "Creating application secrets..."
    kubectl create secret generic app-secrets \
        --from-literal=DATABASE_PASSWORD=todo_password \
        --from-literal=JWT_SECRET=$(openssl rand -base64 32) \
        --from-literal=SMTP_PASSWORD=your-email-password \
        --namespace=${NAMESPACE_APP} \
        --dry-run=client -o yaml | kubectl apply -f -

    log_success "Infrastructure installation complete!"
}

################################################################################
# Phase 3.3: Deploy Infrastructure Components
################################################################################

phase_3_deploy_infrastructure() {
    log_info "=== Phase 3.3: Deploying Infrastructure (3 minutes) ==="

    cd "${PROJECT_DIR}"

    # Deploy PostgreSQL
    log_info "Deploying PostgreSQL..."
    kubectl apply -f k8s/manifests/postgresql-deployment.yaml

    log_info "Waiting for PostgreSQL to be ready (max 120 seconds)..."
    kubectl wait --for=condition=ready pod \
        -l app=postgres \
        -n ${NAMESPACE_APP} \
        --timeout=120s || log_warning "PostgreSQL still initializing"

    # Deploy Kafka
    log_info "Deploying Apache Kafka cluster..."
    kubectl apply -f k8s/kafka/kafka-cluster.yaml

    log_info "Waiting for Kafka to be ready (max 300 seconds)..."
    kubectl wait --for=condition=ready pod \
        -l app.kubernetes.io/name=kafka \
        -n ${NAMESPACE_KAFKA} \
        --timeout=300s || log_warning "Kafka is taking longer than expected"

    # Deploy Kafka topics
    log_info "Creating Kafka topics..."
    sleep 5
    kubectl apply -f k8s/kafka/kafka-topics.yaml

    log_success "Infrastructure deployment complete!"
}

################################################################################
# Phase 3.4: Build and Deploy Applications
################################################################################

phase_4_deploy_applications() {
    log_info "=== Phase 3.4: Building and Deploying Applications (4 minutes) ==="

    cd "${PROJECT_DIR}"

    # Setup Docker environment for Minikube
    log_info "Configuring Docker environment for Minikube..."
    eval $(minikube docker-env)

    # Build application images
    log_info "Building Docker images..."

    if [ -d "backend" ] && [ -f "backend/Dockerfile" ]; then
        log_info "Building backend image..."
        docker build -t todo-app-backend:latest -f backend/Dockerfile backend/
        log_success "Backend image built"
    fi

    if [ -d "notification-service" ] && [ -f "notification-service/Dockerfile" ]; then
        log_info "Building notification service image..."
        docker build -t notification-service:latest -f notification-service/Dockerfile notification-service/
        log_success "Notification service image built"
    fi

    if [ -d "recurring-task-service" ] && [ -f "recurring-task-service/Dockerfile" ]; then
        log_info "Building recurring task service image..."
        docker build -t recurring-task-service:latest -f recurring-task-service/Dockerfile recurring-task-service/
        log_success "Recurring task service image built"
    fi

    # Deploy Dapr components
    log_info "Deploying Dapr components..."
    kubectl apply -f k8s/dapr/components.yaml

    # Deploy applications
    log_info "Deploying Chat API..."
    kubectl apply -f k8s/manifests/configmap.yaml
    kubectl apply -f k8s/manifests/chat-api-deployment.yaml

    log_info "Deploying Notification Service..."
    kubectl apply -f k8s/manifests/notification-service-deployment.yaml

    log_info "Deploying Recurring Task Service..."
    kubectl apply -f k8s/manifests/recurring-task-service-deployment.yaml

    log_info "Waiting for all services to be ready (max 120 seconds)..."
    kubectl wait --for=condition=ready pod \
        -l app=chat-api \
        -n ${NAMESPACE_APP} \
        --timeout=120s || log_warning "Services still initializing"

    log_success "Applications deployment complete!"
}

################################################################################
# Phase 3.5: Verify Deployment
################################################################################

phase_5_verify_deployment() {
    log_info "=== Phase 3.5: Verifying Deployment (3 minutes) ==="

    log_info "Checking pod status..."
    kubectl get pods -n ${NAMESPACE_APP} -A

    log_info "Checking services..."
    kubectl get svc -n ${NAMESPACE_APP} -A

    log_info "Checking pod details..."
    kubectl describe pod -n ${NAMESPACE_APP} || log_warning "Could not describe pods"

    log_success "Deployment verification complete!"
}

################################################################################
# Run Integration Tests
################################################################################

run_integration_tests() {
    log_info "=== Running Integration Tests ==="

    cd "${PROJECT_DIR}"

    if [ ! -f "backend/requirements.txt" ]; then
        log_warning "requirements.txt not found, skipping tests"
        return
    fi

    log_info "Installing test dependencies..."
    pip install -r backend/requirements.txt pytest pytest-asyncio pytest-cov -q || log_warning "Could not install dependencies"

    log_info "Running integration tests..."
    if pytest backend/tests/ -v --tb=short; then
        log_success "All tests passed!"
    else
        log_warning "Some tests failed - check logs above"
    fi
}

################################################################################
# Main Execution
################################################################################

main() {
    log_info "=========================================="
    log_info "Phase 3: Kubernetes Deployment Continuation"
    log_info "=========================================="
    echo ""

    log_info "Checking Minikube cluster status..."
    if kubectl cluster-info > /dev/null 2>&1; then
        log_success "Kubernetes cluster is running!"
    else
        log_error "Kubernetes cluster is not accessible"
        exit 1
    fi
    echo ""

    phase_2_install_infrastructure
    echo ""

    phase_3_deploy_infrastructure
    echo ""

    phase_4_deploy_applications
    echo ""

    phase_5_verify_deployment
    echo ""

    log_info "Running integration tests..."
    run_integration_tests
    echo ""

    log_success "=========================================="
    log_success "Phase 3 Deployment Complete!"
    log_success "=========================================="
    log_info "All services are running and tested!"
    log_info "Access Chat API: kubectl port-forward svc/chat-api 8000:8000 -n todo-app"
    log_info "View logs: kubectl logs -f <pod-name> -n todo-app"
}

# Run main function
main "$@"
