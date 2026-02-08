#!/bin/bash

################################################################################
# T050: Phase 5 Kubernetes Deployment Script
# Purpose: Automated deployment of todo-app to Kubernetes cluster
# Usage: ./deploy.sh [options]
# Options: --minikube, --dry-run, --no-wait, --watch
################################################################################

set -e  # Exit on error

# Color output for clarity
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
MANIFEST_DIR="$PROJECT_DIR/k8s/manifests"
MINIKUBE_MODE=false
DRY_RUN=false
NO_WAIT=false
WATCH=false

# Kubernetes configuration
NAMESPACE="todo-app"
KAFKA_NAMESPACE="kafka"
KUBE_CONTEXT=""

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

# Parse command line arguments
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --minikube)
                MINIKUBE_MODE=true
                log "Minikube mode enabled"
                shift
                ;;
            --dry-run)
                DRY_RUN=true
                warn "DRY RUN MODE - No changes will be applied"
                shift
                ;;
            --no-wait)
                NO_WAIT=true
                log "Will not wait for pods to be ready"
                shift
                ;;
            --watch)
                WATCH=true
                log "Will watch pod status after deployment"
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
  --minikube    Configure for Minikube environment (1 replica, lower resources)
  --dry-run     Show what would be deployed without applying
  --no-wait     Skip waiting for pods to be ready
  --watch       Watch pod status after deployment

Example:
  $0 --minikube                 # Deploy to local Minikube
  $0 --dry-run                  # Show deployment plan
  $0 --watch                    # Deploy and watch pods
EOF
}

# Check prerequisites
check_prerequisites() {
    print_section "Checking Prerequisites"

    local missing_tools=false

    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        error "kubectl not found - please install kubectl"
        missing_tools=true
    else
        success "kubectl found ($(kubectl version --client --short 2>/dev/null || echo 'version unknown'))"
    fi

    # Check kubeconfig
    if ! kubectl cluster-info &> /dev/null; then
        error "Cannot connect to Kubernetes cluster - ensure kubeconfig is configured"
        missing_tools=true
    else
        local cluster=$(kubectl config current-context)
        success "Connected to cluster: $cluster"
        KUBE_CONTEXT=$cluster
    fi

    # Check if Minikube is running (if in Minikube mode)
    if [ "$MINIKUBE_MODE" = true ]; then
        if ! command -v minikube &> /dev/null; then
            error "Minikube not found but --minikube flag was used"
            missing_tools=true
        else
            if ! minikube status &> /dev/null; then
                error "Minikube is not running - start with: minikube start"
                missing_tools=true
            else
                success "Minikube is running"
            fi
        fi
    fi

    # Check Dapr CLI (optional but recommended)
    if ! command -v dapr &> /dev/null; then
        warn "Dapr CLI not found (optional) - install from https://dapr.io/docs/getting-started/install-dapr-cli/"
    else
        success "Dapr CLI found"
    fi

    if [ "$missing_tools" = true ]; then
        error "Missing required tools - please install and try again"
        exit 1
    fi
}

# Check cluster resources
check_cluster_resources() {
    print_section "Checking Cluster Resources"

    local nodes=$(kubectl get nodes --no-headers 2>/dev/null | wc -l)
    log "Cluster nodes: $nodes"

    if [ "$MINIKUBE_MODE" = true ]; then
        local cpu=$(kubectl describe node minikube 2>/dev/null | grep -A 1 "Allocatable" | grep cpu | awk '{print $2}')
        local memory=$(kubectl describe node minikube 2>/dev/null | grep -A 1 "Allocatable" | grep memory | awk '{print $2}')
        log "Minikube resources - CPU: $cpu, Memory: $memory"

        if [ -z "$cpu" ] || [ -z "$memory" ]; then
            warn "Could not determine Minikube resources"
        fi
    fi
}

# Ensure namespaces exist
ensure_namespaces() {
    print_section "Ensuring Namespaces Exist"

    for ns in $NAMESPACE $KAFKA_NAMESPACE; do
        if kubectl get namespace "$ns" &> /dev/null; then
            success "Namespace '$ns' already exists"
        else
            log "Creating namespace '$ns'..."
            kubectl create namespace "$ns"
            success "Namespace '$ns' created"
        fi
    done
}

# Check Dapr installation
check_dapr_installation() {
    print_section "Checking Dapr Installation"

    if kubectl get namespace dapr-system &> /dev/null; then
        success "Dapr system namespace found"

        local dapr_operator=$(kubectl get deployment -n dapr-system dapr-operator -o jsonpath='{.status.readyReplicas}' 2>/dev/null)
        if [ "$dapr_operator" -ge 1 ]; then
            success "Dapr operator is running"
        else
            warn "Dapr operator not ready - may cause issues with Dapr components"
            warn "Install Dapr with: dapr init -k"
        fi
    else
        warn "Dapr system namespace not found"
        warn "Install Dapr with: dapr init -k"
        warn "Dapr components require Dapr to be installed in cluster"
    fi
}

# Check Strimzi Kafka Operator installation
check_strimzi_installation() {
    print_section "Checking Strimzi Kafka Operator Installation"

    if kubectl get crd kafkas.kafka.strimzi.io &> /dev/null; then
        success "Strimzi Kafka CRDs found"

        local strimzi_operator=$(kubectl get deployment -A -l app.kubernetes.io/name=strimzi-cluster-operator -o jsonpath='{.items[*].status.readyReplicas}' 2>/dev/null)
        if [ -n "$strimzi_operator" ] && [ "$strimzi_operator" -ge 1 ]; then
            success "Strimzi operator is running"
        else
            warn "Strimzi operator not ready"
            warn "Install with: helm repo add strimzi https://strimzi.io/charts && helm install strimzi-operator strimzi/strimzi-kafka-operator -n kafka --create-namespace"
        fi
    else
        warn "Strimzi Kafka CRDs not found"
        warn "Install Strimzi with: helm repo add strimzi https://strimzi.io/charts && helm install strimzi-operator strimzi/strimzi-kafka-operator -n kafka --create-namespace"
        warn "Kafka resources cannot be deployed without Strimzi"
    fi
}

# Create/update secrets
setup_secrets() {
    print_section "Setting Up Secrets"

    if kubectl get secret app-secrets -n "$NAMESPACE" &> /dev/null; then
        warn "Secret 'app-secrets' already exists - skipping secret creation"
        warn "To update secrets, run: kubectl delete secret app-secrets -n $NAMESPACE && $SCRIPT_DIR/setup-secrets.sh"
    else
        if [ -f "$SCRIPT_DIR/setup-secrets.sh" ]; then
            log "Running setup-secrets.sh..."
            bash "$SCRIPT_DIR/setup-secrets.sh" || warn "Secret setup script returned non-zero exit code"
        else
            error "setup-secrets.sh not found at $SCRIPT_DIR/setup-secrets.sh"
            warn "Skipping secret creation - you must set secrets manually"
            warn "Run: kubectl create secret generic app-secrets -n $NAMESPACE --from-literal=DATABASE_PASSWORD=<password> ..."
        fi
    fi
}

# Build/load Docker images
prepare_images() {
    print_section "Preparing Docker Images"

    if [ "$MINIKUBE_MODE" = true ]; then
        log "Building images for Minikube (eval \$(minikube docker-env) not used)"
        log "Assuming images are available locally via Minikube's image pull cache"

        # List images available in Minikube
        local images=$(minikube ssh docker images 2>/dev/null | grep -E "todo-app|<none>" || echo "")
        if [ -n "$images" ]; then
            success "Found local images in Minikube:"
            echo "$images" | awk '{print "  - " $1 ":" $2}'
        else
            warn "No todo-app images found in Minikube docker registry"
            warn "Build images first with:"
            warn "  eval \$(minikube docker-env)"
            warn "  docker build -f backend/Dockerfile -t todo-app-backend:latest ."
            warn "  docker build -f notification-service/Dockerfile -t todo-app-notification:latest ."
            warn "  docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-tasks:latest ."
        fi
    else
        log "Assuming images are available in container registry"
        log "Ensure images are built and available:"
        log "  - todo-app-backend:latest"
        log "  - todo-app-notification:latest"
        log "  - todo-app-recurring-tasks:latest"
    fi
}

# Apply Kubernetes manifests
apply_manifests() {
    print_section "Applying Kubernetes Manifests"

    local kubectl_cmd="kubectl apply"
    if [ "$DRY_RUN" = true ]; then
        kubectl_cmd="$kubectl_cmd --dry-run=client"
    fi

    log "Applying manifests from $MANIFEST_DIR..."
    log "Using: $kubectl_cmd -k $MANIFEST_DIR"

    if $kubectl_cmd -k "$MANIFEST_DIR"; then
        success "Manifests applied successfully"
    else
        error "Failed to apply manifests"
        return 1
    fi

    if [ "$DRY_RUN" = true ]; then
        warn "DRY RUN COMPLETE - No actual changes were applied"
    fi
}

# Wait for deployments to be ready
wait_for_deployments() {
    print_section "Waiting for Deployments to Be Ready"

    if [ "$NO_WAIT" = true ] || [ "$DRY_RUN" = true ]; then
        warn "Skipping wait for deployments (--no-wait or --dry-run mode)"
        return 0
    fi

    local deployments=(
        "postgres:$NAMESPACE"
        "chat-api:$NAMESPACE"
        "notification-service:$NAMESPACE"
        "recurring-task-service:$NAMESPACE"
    )

    local timeout=600  # 10 minutes
    local start_time=$(date +%s)

    for deployment in "${deployments[@]}"; do
        local name="${deployment%:*}"
        local ns="${deployment#*:}"

        log "Waiting for deployment '$name' in namespace '$ns'..."

        if kubectl wait --for=condition=available --timeout=${timeout}s deployment "$name" -n "$ns" 2>/dev/null; then
            success "Deployment '$name' is ready"
        else
            warn "Deployment '$name' did not become ready within $timeout seconds"
            warn "Check logs with: kubectl logs -n $ns deployment/$name"
        fi

        local elapsed=$(($(date +%s) - start_time))
        timeout=$((timeout - elapsed))
        if [ $timeout -le 0 ]; then
            warn "Overall timeout reached - some deployments may still be starting"
            break
        fi
    done
}

# Wait for StatefulSets to be ready
wait_for_statefulsets() {
    print_section "Waiting for StatefulSets to Be Ready"

    if [ "$NO_WAIT" = true ] || [ "$DRY_RUN" = true ]; then
        return 0
    fi

    # PostgreSQL StatefulSet
    log "Waiting for PostgreSQL StatefulSet..."
    if kubectl wait --for=condition=ready pod -l app=postgres -n "$NAMESPACE" --timeout=300s 2>/dev/null; then
        success "PostgreSQL is ready"
    else
        warn "PostgreSQL did not become ready within 300 seconds"
    fi

    # Kafka StatefulSet (if Strimzi is installed)
    if kubectl get crd kafkas.kafka.strimzi.io &> /dev/null; then
        log "Waiting for Kafka cluster..."
        # Kafka can take longer to start
        if kubectl wait --for=jsonpath='{.status.conditions[?(@.type=="Ready")].status}'=True kafka kafka -n "$KAFKA_NAMESPACE" --timeout=600s 2>/dev/null; then
            success "Kafka cluster is ready"
        else
            warn "Kafka cluster did not become ready - may still be starting"
        fi
    fi
}

# Verify deployment
verify_deployment() {
    print_section "Verifying Deployment"

    # Check pods
    log "Pod Status:"
    kubectl get pods -n "$NAMESPACE" -o wide || true

    # Check services
    log "Services:"
    kubectl get services -n "$NAMESPACE" -o wide || true

    # Check if Chat API service has external IP (LoadBalancer)
    local chat_api_ip=$(kubectl get service chat-api -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)
    local chat_api_hostname=$(kubectl get service chat-api -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null)

    if [ -n "$chat_api_ip" ]; then
        success "Chat API LoadBalancer IP: $chat_api_ip"
    elif [ -n "$chat_api_hostname" ]; then
        success "Chat API LoadBalancer Hostname: $chat_api_hostname"
    else
        warn "Chat API LoadBalancer IP/Hostname not yet assigned (may take time)"
    fi

    # For Minikube, show service access command
    if [ "$MINIKUBE_MODE" = true ]; then
        log "To access Chat API on Minikube, run:"
        log "  minikube service chat-api -n $NAMESPACE"
    fi

    # Check persistent volumes
    log "Persistent Volumes:"
    kubectl get pvc -n "$NAMESPACE" -o wide || true
}

# Watch pods (optional)
watch_pods() {
    if [ "$WATCH" = true ] && [ "$DRY_RUN" = false ]; then
        print_section "Watching Pod Status (Press Ctrl+C to stop)"
        watch -n 2 "kubectl get pods -n $NAMESPACE -o wide"
    fi
}

# Print next steps
print_next_steps() {
    print_section "Next Steps"

    cat <<EOF

1. Verify all pods are running:
   kubectl get pods -n $NAMESPACE

2. View logs:
   kubectl logs -n $NAMESPACE -l app=chat-api
   kubectl logs -n $NAMESPACE -l app=postgres
   kubectl logs -n kafka -l app.kubernetes.io/name=kafka

3. Access Chat API:
EOF

    if [ "$MINIKUBE_MODE" = true ]; then
        echo "   minikube service chat-api -n $NAMESPACE"
    else
        echo "   kubectl port-forward -n $NAMESPACE svc/chat-api 8000:80"
        echo "   # or use LoadBalancer IP (check: kubectl get svc -n $NAMESPACE)"
    fi

    cat <<EOF

4. Test API health:
   curl http://localhost:8000/health

5. Check Kafka topics:
   kubectl exec -n kafka kafka-0 -- kafka-topics.sh --list --bootstrap-server localhost:9092

6. Monitor deployment:
   kubectl describe deployment chat-api -n $NAMESPACE
   kubectl describe pod <pod-name> -n $NAMESPACE

7. Cleanup (remove all resources):
   kubectl delete namespace $NAMESPACE $KAFKA_NAMESPACE

8. Troubleshooting:
   - Check pod logs: kubectl logs -n $NAMESPACE <pod-name>
   - Check events: kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp'
   - Describe pod: kubectl describe pod -n $NAMESPACE <pod-name>
   - Check resource requests: kubectl top nodes && kubectl top pods -n $NAMESPACE

EOF
}

################################################################################
# Main Execution
################################################################################

main() {
    parse_args "$@"

    log "Phase 5 Kubernetes Deployment Script"
    log "Namespace: $NAMESPACE"
    log "Manifest Directory: $MANIFEST_DIR"

    check_prerequisites
    check_cluster_resources
    ensure_namespaces
    check_dapr_installation
    check_strimzi_installation
    prepare_images
    setup_secrets
    apply_manifests
    wait_for_statefulsets
    wait_for_deployments
    verify_deployment
    print_next_steps
    watch_pods

    if [ "$DRY_RUN" = false ]; then
        success "Deployment complete!"
    fi
}

# Run main function
main "$@"
