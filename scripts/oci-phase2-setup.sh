#!/bin/bash

################################################################################
# Phase 2 OCI Storage and Registry Setup Script
#
# This script configures OCI Container Registry (OCIR) and creates
# Kubernetes Storage Classes and PersistentVolumeClaims for Phase 6 deployment.
#
# Tasks Covered:
#   T6-201: Set Up OCI Container Registry (OCIR)
#   T6-202: Create Storage Classes and PVCs
#
# Prerequisites:
#   - Phase 1 setup completed (.env.oci populated)
#   - OCI CLI v3.0+ installed
#   - kubectl v1.28+ installed
#   - OKE cluster ACTIVE
#
# Usage:
#   ./scripts/oci-phase2-setup.sh
#
################################################################################

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Utility functions
print_header() {
  echo ""
  echo -e "${BLUE}=== $1 ===${NC}"
  echo ""
}

print_success() {
  echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
  echo -e "${RED}✗ $1${NC}"
}

print_info() {
  echo -e "${YELLOW}→ $1${NC}"
}

# Check if .env.oci exists
if [ ! -f ".env.oci" ]; then
  print_error ".env.oci file not found"
  echo "Please run Phase 1 setup first: ./scripts/oci-phase1-setup.sh"
  exit 1
fi

# Source environment variables
source .env.oci

print_header "Phase 2: Storage and Registry Setup"
echo "Starting: $(date)"

# Verify OKE cluster is ACTIVE
print_header "Verifying OKE Cluster Status"

if [ -z "$OCI_CLUSTER_ID" ]; then
  print_error "OCI_CLUSTER_ID not set. Run Phase 1 setup first."
  exit 1
fi

CLUSTER_STATUS=$(oci ce cluster get \
  --cluster-id "$OCI_CLUSTER_ID" \
  --region "$OCI_REGION" 2>&1 | grep -o '"lifecycle-state": "[^"]*"' | cut -d'"' -f4)

print_info "Cluster status: $CLUSTER_STATUS"

if [ "$CLUSTER_STATUS" != "ACTIVE" ]; then
  print_error "Cluster is not ACTIVE yet (Status: $CLUSTER_STATUS)"
  echo "Please wait for cluster to become ACTIVE before proceeding."
  exit 1
fi

print_success "Cluster is ACTIVE"

# T6-201: Set Up OCI Container Registry (OCIR)
print_header "T6-201: Setting Up OCI Container Registry"

if [ -z "$OCI_REGISTRY_NAMESPACE" ] || [ "$OCI_REGISTRY_NAMESPACE" = "" ]; then
  print_info "Getting Container Registry Namespace..."

  REGISTRY_NAMESPACE=$(oci os ns get --region "$OCI_REGION" 2>&1 | grep -o '"data": "[^"]*"' | cut -d'"' -f4)

  if [ -n "$REGISTRY_NAMESPACE" ]; then
    sed -i "s|export OCI_REGISTRY_NAMESPACE=\"\"|export OCI_REGISTRY_NAMESPACE=\"$REGISTRY_NAMESPACE\"|" .env.oci
    print_success "Registry Namespace: $REGISTRY_NAMESPACE"
  else
    print_error "Failed to get registry namespace"
    exit 1
  fi

  # Create auth token
  print_info "Creating Container Registry Auth Token..."

  TOKEN_RESPONSE=$(oci iam auth-token create \
    --user-id "$OCI_USER_OCID" \
    --description "OKE Image Pull - todo-app-prod" \
    --region "$OCI_REGION" 2>&1)

  AUTH_TOKEN=$(echo "$TOKEN_RESPONSE" | grep -o '"token": "[^"]*"' | cut -d'"' -f4)

  if [ -n "$AUTH_TOKEN" ]; then
    sed -i "s|export OCI_REGISTRY_AUTH_TOKEN=\"\"|export OCI_REGISTRY_AUTH_TOKEN=\"$AUTH_TOKEN\"|" .env.oci
    print_success "Auth Token created"
  else
    print_error "Failed to create auth token"
    exit 1
  fi

  # Set registry username
  source .env.oci
  REGISTRY_USERNAME="${OCI_REGISTRY_NAMESPACE}/mustafamhq@gmail.com"
  sed -i "s|export OCI_REGISTRY_USERNAME=\"\"|export OCI_REGISTRY_USERNAME=\"$REGISTRY_USERNAME\"|" .env.oci
else
  print_success "OCIR already configured: $OCI_REGISTRY_NAMESPACE"
fi

# T6-202: Create Storage Classes and PVCs
print_header "T6-202: Creating Storage Classes and PVCs"

source .env.oci

# Download kubeconfig
print_info "Downloading kubeconfig for OKE cluster..."

mkdir -p ~/.kube

oci ce cluster create-kubeconfig \
  --cluster-id "$OCI_CLUSTER_ID" \
  --file ~/.kube/config-oci \
  --region "$OCI_REGION" > /dev/null 2>&1

export KUBECONFIG=~/.kube/config-oci

# Verify kubectl access
if ! kubectl cluster-info &> /dev/null; then
  print_error "Cannot access Kubernetes cluster with kubectl"
  echo "Verify kubeconfig: export KUBECONFIG=~/.kube/config-oci"
  exit 1
fi

print_success "kubectl configured and verified"

# Create namespaces
print_info "Creating Kubernetes namespaces..."

kubectl create namespace kafka --dry-run=client -o yaml | kubectl apply -f - > /dev/null 2>&1
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f - > /dev/null 2>&1

print_success "Namespaces created (kafka, monitoring)"

# Apply storage class manifest
print_info "Creating storage classes and PVCs..."

if [ -f "k8s/oci/storage-class.yaml" ]; then
  kubectl apply -f k8s/oci/storage-class.yaml > /dev/null 2>&1
  print_success "Storage classes applied"

  # Wait for storage classes to be ready
  sleep 3

  # Check storage classes
  SC_COUNT=$(kubectl get storageclass | grep oci-bv | wc -l)
  if [ $SC_COUNT -ge 2 ]; then
    print_success "Storage classes verified"
  else
    print_error "Storage classes not found. Check manifest."
  fi

  # Wait for PVCs to be bound
  print_info "Waiting for PVCs to be BOUND (may take 2-5 minutes)..."

  WAIT_TIME=0
  MAX_WAIT=300  # 5 minutes
  CHECK_INTERVAL=10

  while [ $WAIT_TIME -lt $MAX_WAIT ]; do
    KAFKA_PVC_COUNT=$(kubectl get pvc -n kafka -o jsonpath='{.items[*].status.phase}' 2>/dev/null | grep -o "Bound" | wc -l)
    PROMETHEUS_PVC=$(kubectl get pvc -n monitoring -o jsonpath='{.items[0].status.phase}' 2>/dev/null)

    if [ "$KAFKA_PVC_COUNT" -ge 3 ] && [ "$PROMETHEUS_PVC" = "Bound" ]; then
      print_success "All PVCs are BOUND"
      break
    fi

    ELAPSED=$((WAIT_TIME / 10))
    printf "  [%02d sec] Kafka PVCs: %d/3 Bound, Prometheus: %s\n" $((ELAPSED * 10)) "$KAFKA_PVC_COUNT" "$PROMETHEUS_PVC"

    WAIT_TIME=$((WAIT_TIME + CHECK_INTERVAL))
    sleep $CHECK_INTERVAL
  done

  if [ $WAIT_TIME -ge $MAX_WAIT ]; then
    print_error "PVCs still pending. Check with: kubectl get pvc -A"
  fi
else
  print_error "Storage class manifest not found at k8s/oci/storage-class.yaml"
  exit 1
fi

# Create OCIR secrets
print_header "Creating OCIR Image Pull Secrets"

source .env.oci

# Create Docker config for secret
DOCKER_CONFIG=$(cat <<EOF
{
  "auths": {
    "bom.ocir.io": {
      "username": "$OCI_REGISTRY_USERNAME",
      "password": "$OCI_REGISTRY_AUTH_TOKEN",
      "auth": "$(echo -n $OCI_REGISTRY_USERNAME:$OCI_REGISTRY_AUTH_TOKEN | base64 | tr -d '\n')"
    }
  }
}
EOF
)

# Encode docker config
DOCKERCFG=$(echo -n "$DOCKER_CONFIG" | base64 | tr -d '\n')

# Create secrets in each namespace
for NS in default kafka monitoring; do
  print_info "Creating OCIR secret in namespace '$NS'..."

  kubectl create secret generic ocir-secret \
    --from-literal=.dockercfg="$DOCKERCFG" \
    --type=kubernetes.io/dockercfg \
    -n "$NS" \
    --dry-run=client -o yaml | kubectl apply -f - > /dev/null 2>&1

  # Patch service accounts to use image pull secret
  kubectl patch serviceaccount default \
    -n "$NS" \
    -p '{"imagePullSecrets": [{"name": "ocir-secret"}]}' > /dev/null 2>&1

  print_success "OCIR secret created in '$NS'"
done

# Verify secrets
print_info "Verifying OCIR secrets..."

SECRETS_COUNT=$(kubectl get secrets -A | grep ocir-secret | wc -l)
if [ $SECRETS_COUNT -eq 3 ]; then
  print_success "All OCIR secrets created and verified"
else
  print_error "Expected 3 OCIR secrets, found: $SECRETS_COUNT"
fi

# Final verification
print_header "Phase 2 Setup Complete"
echo "Status: $(date)"
echo ""
echo "Summary:"
echo "  OCIR Namespace: $OCI_REGISTRY_NAMESPACE"
echo "  OCIR Host: bom.ocir.io"
echo "  Storage Classes: 2 (oci-bv-standard, oci-bv-high-perf)"
echo "  Namespaces: 3 (default, kafka, monitoring)"
echo "  OCIR Secrets: 3 (one in each namespace)"
echo ""
echo "Verification Commands:"
echo "  kubectl get storageclass"
echo "  kubectl get pvc -A"
echo "  kubectl get secret -A | grep ocir-secret"
echo ""
echo "Next Steps:"
echo "  1. Update .env.oci with any additional values"
echo "  2. Deploy application workloads"
echo "  3. Monitor with: kubectl get pods -A"
echo ""
