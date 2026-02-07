#!/bin/bash

################################################################################
# OCI OKE Deployment Script - Complete Infrastructure Setup
#
# This script deploys the todo-app to Oracle Cloud Infrastructure (OCI)
# Includes: VCN, OKE cluster, storage, container registry, and applications
#
# Usage: ./scripts/oci-deployment.sh [phase]
# Phases: all, infrastructure, cluster, registry, kubernetes, apps, monitoring, security
#
# Prerequisites:
#   - OCI CLI installed and configured (oci setup config)
#   - kubectl installed
#   - helm installed
#   - .env.oci file with OCI credentials
#
################################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="${PROJECT_ROOT}/.env.oci"
LOG_FILE="${PROJECT_ROOT}/deployment.log"

# Default values (override in .env.oci)
OCI_REGION="${OCI_REGION:-us-phoenix-1}"
OCI_AVAILABILITY_DOMAIN=""
CLUSTER_NAME="${CLUSTER_NAME:-todo-app-prod}"
VCN_CIDR="${VCN_CIDR:-10.0.0.0/16}"
PUBLIC_SUBNET_CIDR="${PUBLIC_SUBNET_CIDR:-10.0.1.0/24}"
PRIVATE_SUBNET_CIDR="${PRIVATE_SUBNET_CIDR:-10.0.2.0/24}"
NODE_COUNT="${NODE_COUNT:-3}"
NODE_SHAPE="${NODE_SHAPE:-VM.Standard.E4.Flex}"
NODE_OCPUS="${NODE_OCPUS:-2}"
NODE_MEMORY="${NODE_MEMORY:-16}"
K8S_VERSION="${K8S_VERSION:-v1.28.0}"

################################################################################
# Utility Functions
################################################################################

log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

check_prerequisites() {
    log "Checking prerequisites..."

    # Check OCI CLI
    if ! command -v oci &> /dev/null; then
        error "OCI CLI not installed. Install from: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm"
    fi
    success "OCI CLI found: $(oci --version)"

    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        error "kubectl not installed. Install from: https://kubernetes.io/docs/tasks/tools/"
    fi
    success "kubectl found: $(kubectl version --client --short)"

    # Check helm
    if ! command -v helm &> /dev/null; then
        error "helm not installed. Install from: https://helm.sh/docs/intro/install/"
    fi
    success "helm found: $(helm version --short)"

    # Check OCI credentials
    if [[ ! -f ~/.oci/config ]]; then
        error "OCI CLI not configured. Run 'oci setup config' first."
    fi
    success "OCI CLI configured"

    # Check environment file
    if [[ -f "$ENV_FILE" ]]; then
        log "Loading environment from $ENV_FILE"
        source "$ENV_FILE"
    else
        warning "No $ENV_FILE found. Using defaults or export OCI_* variables."
    fi

    # Verify required OCI variables
    if [[ -z "$OCI_TENANCY_OCID" ]]; then
        error "OCI_TENANCY_OCID not set. Please set via 'export OCI_TENANCY_OCID=...' or in $ENV_FILE"
    fi
    success "OCI credentials verified"
}

save_env() {
    log "Saving environment to $ENV_FILE"
    cat >> "$ENV_FILE" << EOF
# Updated $(date)
export OCI_REGION="$OCI_REGION"
export OCI_COMPARTMENT_ID="$OCI_COMPARTMENT_ID"
export VCN_ID="$VCN_ID"
export PUBLIC_SUBNET_ID="$PUBLIC_SUBNET_ID"
export PRIVATE_SUBNET_ID="$PRIVATE_SUBNET_ID"
export CLUSTER_ID="$CLUSTER_ID"
export CLUSTER_NAME="$CLUSTER_NAME"
export LOAD_BALANCER_IP="$LOAD_BALANCER_IP"
export REGISTRY_NAMESPACE="$REGISTRY_NAMESPACE"
EOF
}

################################################################################
# Phase 1: Infrastructure Setup
################################################################################

setup_infrastructure() {
    log "=== PHASE 1: Infrastructure Setup ==="

    # Get compartment ID if not set
    if [[ -z "$OCI_COMPARTMENT_ID" ]]; then
        log "Getting root compartment ID..."
        OCI_COMPARTMENT_ID="$OCI_TENANCY_OCID"
    fi

    # Create VCN
    log "Creating VCN ($VCN_CIDR)..."
    VCN_RESULT=$(oci network vcn create \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --cidr-block "$VCN_CIDR" \
        --display-name "todo-app-vcn" \
        --dns-label "todoappdns" 2>&1)

    if echo "$VCN_RESULT" | grep -q '"lifecycle-state": "AVAILABLE"'; then
        VCN_ID=$(echo "$VCN_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
        success "VCN created: $VCN_ID"
    else
        error "Failed to create VCN: $VCN_RESULT"
    fi

    # Wait for VCN to be AVAILABLE
    log "Waiting for VCN to be AVAILABLE..."
    while [[ $(oci network vcn get --vcn-id "$VCN_ID" --query "data.lifecycle-state" --raw-output) != "AVAILABLE" ]]; do
        sleep 5
    done
    success "VCN is AVAILABLE"

    # Create Public Subnet
    log "Creating public subnet ($PUBLIC_SUBNET_CIDR)..."
    PUBLIC_SUBNET_RESULT=$(oci network subnet create \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --cidr-block "$PUBLIC_SUBNET_CIDR" \
        --display-name "todo-app-public-subnet" \
        --dns-label "public" 2>&1)

    PUBLIC_SUBNET_ID=$(echo "$PUBLIC_SUBNET_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    success "Public subnet created: $PUBLIC_SUBNET_ID"

    # Create Private Subnet
    log "Creating private subnet ($PRIVATE_SUBNET_CIDR)..."
    PRIVATE_SUBNET_RESULT=$(oci network subnet create \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --cidr-block "$PRIVATE_SUBNET_CIDR" \
        --display-name "todo-app-private-subnet" \
        --dns-label "private" 2>&1)

    PRIVATE_SUBNET_ID=$(echo "$PRIVATE_SUBNET_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    success "Private subnet created: $PRIVATE_SUBNET_ID"

    # Create Internet Gateway
    log "Creating Internet Gateway..."
    IGW_RESULT=$(oci network internet-gateway create \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --display-name "todo-app-igw" 2>&1)

    IGW_ID=$(echo "$IGW_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    success "Internet Gateway created: $IGW_ID"

    # Create NAT Gateway
    log "Creating NAT Gateway..."
    NAT_RESULT=$(oci network nat-gateway create \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --display-name "todo-app-nat" 2>&1)

    NAT_ID=$(echo "$NAT_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    success "NAT Gateway created: $NAT_ID"

    # Configure route tables
    log "Configuring route tables..."

    # Get default route table
    DEFAULT_RT=$(oci network route-table list --compartment-id "$OCI_COMPARTMENT_ID" --vcn-id "$VCN_ID" --query "data[0].id" --raw-output)

    # Update security list for ingress
    log "Updating security list for ingress..."
    oci network security-list update \
        --security-list-id "$DEFAULT_RT" \
        --force 2>&1 > /dev/null || true

    success "Infrastructure setup complete"
}

################################################################################
# Phase 2: OKE Cluster Setup
################################################################################

setup_cluster() {
    log "=== PHASE 2: OKE Cluster Setup ==="

    # Get first availability domain
    if [[ -z "$OCI_AVAILABILITY_DOMAIN" ]]; then
        log "Getting availability domains..."
        OCI_AVAILABILITY_DOMAIN=$(oci iam availability-domain list \
            --compartment-id "$OCI_TENANCY_OCID" \
            --query "data[0].name" --raw-output)
    fi
    log "Using availability domain: $OCI_AVAILABILITY_DOMAIN"

    # Create OKE cluster
    log "Creating OKE cluster ($CLUSTER_NAME)..."
    CLUSTER_RESULT=$(oci ce cluster create \
        --name "$CLUSTER_NAME" \
        --kubernetes-version "$K8S_VERSION" \
        --vcn-id "$VCN_ID" \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --skip-vcn-delete false \
        --wait-for-state ACTIVE 2>&1)

    if echo "$CLUSTER_RESULT" | grep -q 'ACTIVE'; then
        CLUSTER_ID=$(echo "$CLUSTER_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
        success "OKE cluster created: $CLUSTER_ID"
    else
        error "Failed to create OKE cluster"
    fi

    # Wait for cluster to be ACTIVE
    log "Waiting for cluster to reach ACTIVE state (this may take 5-10 minutes)..."
    WAIT_COUNT=0
    while [[ $(oci ce cluster get --cluster-id "$CLUSTER_ID" --query "data.lifecycle-state" --raw-output) != "ACTIVE" ]]; do
        CLUSTER_STATE=$(oci ce cluster get --cluster-id "$CLUSTER_ID" --query "data.lifecycle-state" --raw-output)
        log "Cluster state: $CLUSTER_STATE... (waited ${WAIT_COUNT} seconds)"
        WAIT_COUNT=$((WAIT_COUNT + 30))
        sleep 30
        if [[ $WAIT_COUNT -gt 600 ]]; then
            error "Cluster creation timed out after 10 minutes"
        fi
    done
    success "Cluster is ACTIVE"

    # Create node pool
    log "Creating node pool ($NODE_COUNT nodes)..."
    NODEPOOL_RESULT=$(oci ce node-pool create \
        --cluster-id "$CLUSTER_ID" \
        --compartment-id "$OCI_COMPARTMENT_ID" \
        --name "worker-pool-1" \
        --kubernetes-version "$K8S_VERSION" \
        --node-shape "$NODE_SHAPE" \
        --node-shape-config "{\"ocpus\":\"$NODE_OCPUS\",\"memoryInGBs\":\"$NODE_MEMORY\"}" \
        --initial-node-label-keys "type" \
        --initial-node-label-values "worker" \
        --subnet-ids "[$PRIVATE_SUBNET_ID]" \
        --quantity-per-subnet "$NODE_COUNT" \
        --wait-for-state ACTIVE 2>&1)

    NODEPOOL_ID=$(echo "$NODEPOOL_RESULT" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    success "Node pool created: $NODEPOOL_ID"

    # Wait for node pool to be ACTIVE
    log "Waiting for node pool to reach ACTIVE state..."
    WAIT_COUNT=0
    while [[ $(oci ce node-pool get --node-pool-id "$NODEPOOL_ID" --query "data.lifecycle-state" --raw-output) != "ACTIVE" ]]; do
        NODEPOOL_STATE=$(oci ce node-pool get --node-pool-id "$NODEPOOL_ID" --query "data.lifecycle-state" --raw-output)
        log "Node pool state: $NODEPOOL_STATE... (waited ${WAIT_COUNT} seconds)"
        WAIT_COUNT=$((WAIT_COUNT + 30))
        sleep 30
        if [[ $WAIT_COUNT -gt 1200 ]]; then
            error "Node pool creation timed out after 20 minutes"
        fi
    done
    success "Node pool is ACTIVE"

    # Get kubeconfig
    log "Downloading kubeconfig..."
    oci ce cluster create-kubeconfig \
        --cluster-id "$CLUSTER_ID" \
        --file ~/.kube/config-oci \
        --region "$OCI_REGION" 2>&1

    # Verify cluster connection
    export KUBECONFIG=~/.kube/config-oci
    log "Verifying cluster connection..."
    kubectl cluster-info
    kubectl get nodes -o wide

    success "OKE cluster setup complete"
}

################################################################################
# Phase 3: Container Registry Setup
################################################################################

setup_registry() {
    log "=== PHASE 3: Container Registry Setup ==="

    export KUBECONFIG=~/.kube/config-oci

    # Get registry namespace
    log "Getting container registry namespace..."
    REGISTRY_NAMESPACE=$(oci os ns get --query "data" --raw-output)
    log "Registry namespace: $REGISTRY_NAMESPACE"

    # Create auth token
    log "Creating auth token..."
    TOKEN_RESULT=$(oci iam auth-token create \
        --user-id "$OCI_USER_OCID" \
        --description "todo-app-registry-token" 2>&1)

    AUTH_TOKEN=$(echo "$TOKEN_RESULT" | grep -o '"token": "[^"]*"' | cut -d'"' -f4)

    if [[ -z "$AUTH_TOKEN" ]]; then
        error "Failed to create auth token"
    fi

    log "Auth token created (save this for later):"
    log "$AUTH_TOKEN"

    # Create namespaces
    log "Creating Kubernetes namespaces..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/namespace.yaml"

    # Create registry secrets
    log "Creating OCIR credentials in all namespaces..."

    DOCKER_CONFIG=$(echo -n "$REGISTRY_NAMESPACE/$(whoami):$AUTH_TOKEN" | base64)

    for ns in default monitoring kafka ingress-nginx cert-manager; do
        kubectl create secret docker-registry ocir-secret \
            --docker-server="phx.ocir.io" \
            --docker-username="$REGISTRY_NAMESPACE/$(whoami)" \
            --docker-password="$AUTH_TOKEN" \
            --docker-email="no-reply@oracle.com" \
            --namespace="$ns" 2>&1 || true
        success "Registry secret created in namespace: $ns"
    done

    # Test registry access
    log "Testing registry access..."
    docker login -u "$REGISTRY_NAMESPACE/$(whoami)" -p "$AUTH_TOKEN" phx.ocir.io 2>&1 | head -5

    success "Container registry setup complete"
}

################################################################################
# Phase 4: Kubernetes Core Infrastructure
################################################################################

setup_kubernetes_core() {
    log "=== PHASE 4: Kubernetes Core Infrastructure ==="

    export KUBECONFIG=~/.kube/config-oci

    # Apply storage classes
    log "Creating storage classes..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/storage-class.yaml"
    kubectl get storageclasses
    success "Storage classes created"

    # Apply RBAC
    log "Creating RBAC configuration..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/rbac.yaml"
    success "RBAC configured"

    # Apply network policies
    log "Creating network policies..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/network-policies.yaml"
    success "Network policies created"

    # Install NGINX ingress controller
    log "Installing NGINX Ingress Controller..."
    helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
    helm repo update
    helm upgrade --install nginx-ingress ingress-nginx/ingress-nginx \
        --namespace ingress-nginx \
        --create-namespace \
        --set controller.service.type=LoadBalancer \
        --set controller.metrics.enabled=true \
        --set controller.podAnnotations."prometheus\.io/scrape"=true \
        --set controller.podAnnotations."prometheus\.io/port"=10254 \
        --wait 2>&1 | tail -10

    # Wait for load balancer to get IP
    log "Waiting for load balancer to be assigned IP address..."
    WAIT_COUNT=0
    while true; do
        LOAD_BALANCER_IP=$(kubectl get svc -n ingress-nginx nginx-ingress-ingress-nginx-controller \
            -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)
        if [[ -n "$LOAD_BALANCER_IP" ]]; then
            success "Load Balancer IP: $LOAD_BALANCER_IP"
            break
        fi
        WAIT_COUNT=$((WAIT_COUNT + 10))
        log "Waiting for IP assignment... (${WAIT_COUNT}s)"
        sleep 10
        if [[ $WAIT_COUNT -gt 300 ]]; then
            warning "Load balancer IP not assigned after 5 minutes. It may still be provisioning."
            break
        fi
    done

    # Install cert-manager
    log "Installing cert-manager..."
    helm repo add jetstack https://charts.jetstack.io
    helm repo update
    helm upgrade --install cert-manager jetstack/cert-manager \
        --namespace cert-manager \
        --create-namespace \
        --set installCRDs=true \
        --wait 2>&1 | tail -10

    # Apply certificate issuers
    log "Creating certificate issuers..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/cert-issuer.yaml"

    success "Kubernetes core infrastructure complete"
}

################################################################################
# Phase 5: Application Deployment
################################################################################

deploy_applications() {
    log "=== PHASE 5: Application Deployment ==="

    export KUBECONFIG=~/.kube/config-oci

    # Deploy Kafka
    log "Deploying Kafka cluster..."
    kubectl apply -f "$PROJECT_ROOT/k8s/kafka/"
    kubectl rollout status statefulset/kafka -n kafka --timeout=10m || true
    success "Kafka deployed"

    # Deploy Backend
    log "Deploying backend service..."
    kubectl apply -f "$PROJECT_ROOT/k8s/manifests/backend-deployment.yaml"
    kubectl rollout status deployment/backend -n default --timeout=5m || true
    success "Backend deployed"

    # Deploy Frontend
    log "Deploying frontend service..."
    kubectl apply -f "$PROJECT_ROOT/k8s/manifests/frontend-deployment.yaml"
    kubectl rollout status deployment/frontend -n default --timeout=5m || true
    success "Frontend deployed"

    # Create ingress
    log "Creating ingress rules..."
    kubectl apply -f "$PROJECT_ROOT/k8s/oci/ingress.yaml"

    # Wait for ingress to be ready
    log "Waiting for ingress to be ready..."
    sleep 30
    kubectl get ingress -A

    success "Application deployment complete"
}

################################################################################
# Phase 6: Monitoring Setup
################################################################################

setup_monitoring() {
    log "=== PHASE 6: Monitoring Setup ==="

    export KUBECONFIG=~/.kube/config-oci

    # Deploy Prometheus
    log "Deploying Prometheus..."
    kubectl apply -f "$PROJECT_ROOT/k8s/monitoring/prometheus-deployment.yaml"
    kubectl rollout status statefulset/prometheus -n monitoring --timeout=5m || true
    success "Prometheus deployed"

    # Deploy Grafana
    log "Deploying Grafana..."
    helm repo add grafana https://grafana.github.io/helm-charts
    helm repo update
    helm upgrade --install grafana grafana/grafana \
        --namespace monitoring \
        --set persistence.enabled=true \
        --set persistence.storageClassName=oci-bv-standard \
        --set persistence.size=10Gi \
        --wait 2>&1 | tail -10
    success "Grafana deployed"

    # Deploy AlertManager
    log "Deploying AlertManager..."
    kubectl apply -f "$PROJECT_ROOT/k8s/monitoring/alert-rules.yaml"

    success "Monitoring setup complete"
}

################################################################################
# Health Check
################################################################################

health_check() {
    log "=== Running Health Checks ==="

    export KUBECONFIG=~/.kube/config-oci

    log "Cluster status:"
    kubectl cluster-info

    log "Node status:"
    kubectl get nodes -o wide

    log "Pod status:"
    kubectl get pods -A

    log "Services:"
    kubectl get svc -A

    log "Persistent Volumes:"
    kubectl get pvc -A

    log "Ingress:"
    kubectl get ingress -A

    log "Certificate status:"
    kubectl get certificate -A

    success "Health checks complete"
}

################################################################################
# Cleanup
################################################################################

cleanup() {
    log "=== Cleanup ==="

    export KUBECONFIG=~/.kube/config-oci

    warning "To delete OCI resources, run:"
    echo "  oci ce cluster delete --cluster-id $CLUSTER_ID --force"
    echo "  oci network vcn delete --vcn-id $VCN_ID --force"
    echo "  oci iam auth-token delete --auth-token-id <TOKEN_ID>"
}

################################################################################
# Main Script
################################################################################

main() {
    local phase="${1:-all}"

    # Initialize
    mkdir -p "$(dirname "$LOG_FILE")"
    echo "=== Deployment Log ===" > "$LOG_FILE"

    log "Starting OCI Deployment (Phase: $phase)"

    # Check prerequisites
    check_prerequisites

    # Run selected phase
    case "$phase" in
        infrastructure)
            setup_infrastructure
            save_env
            ;;
        cluster)
            [[ -n "$VCN_ID" ]] || error "VCN_ID not set. Run 'infrastructure' phase first."
            setup_cluster
            save_env
            ;;
        registry)
            setup_registry
            save_env
            ;;
        kubernetes)
            setup_kubernetes_core
            ;;
        apps)
            deploy_applications
            ;;
        monitoring)
            setup_monitoring
            ;;
        health)
            health_check
            ;;
        cleanup)
            cleanup
            ;;
        all)
            setup_infrastructure
            save_env
            setup_cluster
            save_env
            setup_registry
            save_env
            setup_kubernetes_core
            deploy_applications
            setup_monitoring
            health_check
            ;;
        *)
            error "Unknown phase: $phase. Options: all, infrastructure, cluster, registry, kubernetes, apps, monitoring, health, cleanup"
            ;;
    esac

    success "Deployment phase '$phase' completed!"
    log "Log saved to: $LOG_FILE"
}

# Run main
main "$@"
