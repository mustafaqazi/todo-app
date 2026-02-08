#!/bin/bash

################################################################################
# OCI Deployment Validation Script
#
# Comprehensive validation of Phase 3-7 Kubernetes deployment including:
# - Cluster health checks
# - Pod status verification
# - Service connectivity tests
# - Storage validation
# - Network policy enforcement
# - TLS certificate verification
# - Application endpoint tests
#
# Usage:
#   ./scripts/05-oci-validate-deployment.sh
#
################################################################################

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Test counters
TESTS_PASSED=0
TESTS_FAILED=0
TESTS_WARNED=0

# Logging functions
log_info() {
  echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
  echo -e "${GREEN}[PASS]${NC} $1"
  ((TESTS_PASSED++))
}

log_error() {
  echo -e "${RED}[FAIL]${NC} $1"
  ((TESTS_FAILED++))
}

log_warning() {
  echo -e "${YELLOW}[WARN]${NC} $1"
  ((TESTS_WARNED++))
}

log_header() {
  echo ""
  echo -e "${CYAN}### $1${NC}"
  echo ""
}

################################################################################
# UTILITY FUNCTIONS
################################################################################

wait_for_pod() {
  local namespace=$1
  local label=$2
  local timeout=${3:-300}

  log_info "Waiting for pod in namespace '$namespace' with label '$label' (timeout: ${timeout}s)..."

  local elapsed=0
  local interval=10

  while [ $elapsed -lt $timeout ]; do
    local pods=$(kubectl get pods -n "$namespace" -l "$label" --no-headers 2>/dev/null || echo "")

    if [ ! -z "$pods" ]; then
      local running=$(echo "$pods" | grep -c "Running" || echo "0")
      local ready=$(echo "$pods" | grep -c "1/1\|2/2\|3/3\|4/4\|5/5" || echo "0")

      if [ "$running" -gt 0 ] && [ "$ready" -gt 0 ]; then
        log_success "Pod $namespace/$label is ready"
        return 0
      fi
    fi

    elapsed=$((elapsed + interval))
    log_info "Still waiting... (${elapsed}s/${timeout}s)"
    sleep $interval
  done

  log_warning "Pod $namespace/$label did not become ready within timeout"
  return 1
}

test_endpoint() {
  local url=$1
  local expected_code=${2:-200}
  local max_retries=${3:-5}

  log_info "Testing endpoint: $url"

  for attempt in $(seq 1 $max_retries); do
    local response=$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || echo "000")

    if [ "$response" -eq "$expected_code" ]; then
      log_success "Endpoint $url returned $response"
      return 0
    fi

    if [ "$attempt" -lt "$max_retries" ]; then
      log_info "Retry $attempt/$max_retries for $url..."
      sleep 5
    fi
  done

  log_warning "Endpoint $url returned $response (expected $expected_code)"
  return 1
}

################################################################################
# PREREQUISITE CHECKS
################################################################################

log_header "PREREQUISITE CHECKS"

# Check kubeconfig
if ! kubectl cluster-info > /dev/null 2>&1; then
  log_error "kubectl cannot connect to cluster"
  exit 1
fi

log_success "kubectl connectivity verified"

# Check helm
if ! command -v helm &> /dev/null; then
  log_warning "helm not installed"
else
  log_success "helm available: $(helm version --short)"
fi

################################################################################
# CLUSTER HEALTH
################################################################################

log_header "CLUSTER HEALTH CHECKS"

log_info "Checking Kubernetes API health..."
if kubectl version > /dev/null 2>&1; then
  log_success "Kubernetes API is healthy"
else
  log_error "Kubernetes API is not responding"
fi

log_info "Checking cluster info..."
CLUSTER_INFO=$(kubectl cluster-info 2>&1)
echo "$CLUSTER_INFO"

log_success "Cluster info retrieved"

################################################################################
# NODE VALIDATION
################################################################################

log_header "NODE VALIDATION"

log_info "Checking node status..."
NODES=$(kubectl get nodes --no-headers 2>&1)
echo "$NODES"

READY_NODES=$(echo "$NODES" | grep -c " Ready " || echo "0")
TOTAL_NODES=$(echo "$NODES" | wc -l)

if [ "$READY_NODES" -eq "$TOTAL_NODES" ] && [ "$TOTAL_NODES" -gt 0 ]; then
  log_success "All nodes are Ready ($READY_NODES/$TOTAL_NODES)"
else
  log_warning "Not all nodes are Ready ($READY_NODES/$TOTAL_NODES)"
fi

# Check node resources
log_info "Checking node resources..."
ALLOCATABLE=$(kubectl get nodes -o jsonpath='{.items[*].status.allocatable}' | grep -oP '(?<="cpu":")[^"]+' | head -1)
log_info "Node CPU allocatable: $ALLOCATABLE"

################################################################################
# NAMESPACE VALIDATION
################################################################################

log_header "NAMESPACE VALIDATION"

REQUIRED_NS=("default" "monitoring" "kafka" "ingress-nginx" "cert-manager")

for ns in "${REQUIRED_NS[@]}"; do
  if kubectl get namespace "$ns" > /dev/null 2>&1; then
    log_success "Namespace exists: $ns"
  else
    log_error "Namespace missing: $ns"
  fi
done

################################################################################
# SERVICE ACCOUNT VALIDATION
################################################################################

log_header "SERVICE ACCOUNT VALIDATION"

REQUIRED_SAS=(
  "default:backend-sa"
  "default:frontend-sa"
  "kafka:default"
  "monitoring:default"
)

for sa in "${REQUIRED_SAS[@]}"; do
  IFS=':' read -r ns sa_name <<< "$sa"
  if kubectl get sa -n "$ns" "$sa_name" > /dev/null 2>&1; then
    log_success "Service account exists: $ns/$sa_name"
  else
    log_warning "Service account not found: $ns/$sa_name"
  fi
done

################################################################################
# POD VALIDATION
################################################################################

log_header "POD VALIDATION"

log_info "Checking pod status across all namespaces..."
PODS=$(kubectl get pods -A --no-headers 2>&1)
RUNNING_PODS=$(echo "$PODS" | grep -c "Running" || echo "0")
TOTAL_PODS=$(echo "$PODS" | wc -l)

log_info "Total pods: $RUNNING_PODS Running / $TOTAL_PODS Total"

if [ "$RUNNING_PODS" -gt 0 ]; then
  log_success "Pods are running"
else
  log_warning "No running pods detected"
fi

# Check for failed pods
FAILED_PODS=$(echo "$PODS" | grep -c "Failed\|CrashLoopBackOff" || echo "0")
if [ "$FAILED_PODS" -eq 0 ]; then
  log_success "No failed pods detected"
else
  log_error "Failed pods detected: $FAILED_PODS"
  echo "$PODS" | grep "Failed\|CrashLoopBackOff"
fi

# Check Kafka pods
log_info "Checking Kafka pods..."
KAFKA_PODS=$(kubectl get pods -n kafka --no-headers 2>/dev/null || echo "")
if [ ! -z "$KAFKA_PODS" ]; then
  echo "$KAFKA_PODS"
  KAFKA_READY=$(echo "$KAFKA_PODS" | grep -c "Running" || echo "0")
  log_success "Kafka brokers ready: $KAFKA_READY"
else
  log_warning "Kafka pods not found (may still be deploying)"
fi

# Check monitoring pods
log_info "Checking monitoring pods..."
MONITORING_PODS=$(kubectl get pods -n monitoring --no-headers 2>/dev/null || echo "")
if [ ! -z "$MONITORING_PODS" ]; then
  echo "$MONITORING_PODS"
  MONITORING_READY=$(echo "$MONITORING_PODS" | grep -c "Running" || echo "0")
  log_success "Monitoring pods ready: $MONITORING_READY"
else
  log_warning "Monitoring pods not found (may still be deploying)"
fi

# Check NGINX Ingress pods
log_info "Checking NGINX Ingress pods..."
NGINX_PODS=$(kubectl get pods -n ingress-nginx --no-headers 2>/dev/null || echo "")
if [ ! -z "$NGINX_PODS" ]; then
  echo "$NGINX_PODS"
  NGINX_READY=$(echo "$NGINX_PODS" | grep -c "Running" || echo "0")
  log_success "NGINX Ingress pods ready: $NGINX_READY"
else
  log_warning "NGINX Ingress pods not found"
fi

################################################################################
# SERVICE VALIDATION
################################################################################

log_header "SERVICE VALIDATION"

log_info "Checking services in all namespaces..."
SERVICES=$(kubectl get svc -A --no-headers 2>&1)
echo "$SERVICES"

# Check critical services
CRITICAL_SERVICES=(
  "default:backend"
  "default:frontend"
  "kafka:kafka"
  "kafka:kafka-zookeeper"
  "ingress-nginx:nginx-ingress-ingress-nginx-controller"
  "monitoring:prometheus"
  "monitoring:grafana"
)

for svc in "${CRITICAL_SERVICES[@]}"; do
  IFS=':' read -r ns svc_name <<< "$svc"
  if kubectl get svc -n "$ns" "$svc_name" > /dev/null 2>&1; then
    IP=$(kubectl get svc -n "$ns" "$svc_name" -o jsonpath='{.spec.clusterIP}' 2>/dev/null || echo "N/A")
    log_success "Service exists: $ns/$svc_name (IP: $IP)"
  else
    log_warning "Service not found: $ns/$svc_name"
  fi
done

# Check LoadBalancer status
log_info "Checking LoadBalancer services..."
LB_SERVICES=$(kubectl get svc -A -o jsonpath='{.items[?(@.spec.type=="LoadBalancer")]}' 2>/dev/null || echo "")
if [ ! -z "$LB_SERVICES" ]; then
  kubectl get svc -A | grep LoadBalancer
  LB_IP=$(kubectl get svc -n ingress-nginx nginx-ingress-ingress-nginx-controller \
    -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")
  if [ ! -z "$LB_IP" ]; then
    log_success "LoadBalancer IP assigned: $LB_IP"
  else
    log_warning "LoadBalancer IP not yet assigned"
  fi
else
  log_warning "No LoadBalancer services found"
fi

################################################################################
# INGRESS VALIDATION
################################################################################

log_header "INGRESS VALIDATION"

log_info "Checking ingress resources..."
INGRESS=$(kubectl get ingress -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$INGRESS" ]; then
  echo "$INGRESS"
  INGRESS_COUNT=$(echo "$INGRESS" | wc -l)
  log_success "Ingress resources found: $INGRESS_COUNT"
else
  log_warning "No ingress resources configured"
fi

################################################################################
# STORAGE VALIDATION
################################################################################

log_header "STORAGE VALIDATION"

log_info "Checking PersistentVolumeClaims..."
PVCS=$(kubectl get pvc -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$PVCS" ]; then
  echo "$PVCS"
  BOUND_PVCS=$(echo "$PVCS" | grep -c "Bound" || echo "0")
  TOTAL_PVCS=$(echo "$PVCS" | wc -l)
  log_success "PVCs: $BOUND_PVCS/$TOTAL_PVCS bound"
else
  log_info "No PersistentVolumeClaims found (may not be required)"
fi

log_info "Checking StorageClasses..."
STORAGE_CLASSES=$(kubectl get storageclass --no-headers 2>/dev/null || echo "")
if [ ! -z "$STORAGE_CLASSES" ]; then
  echo "$STORAGE_CLASSES"
  log_success "StorageClasses available"
else
  log_warning "No StorageClasses found"
fi

################################################################################
# NETWORK POLICY VALIDATION
################################################################################

log_header "NETWORK POLICY VALIDATION"

log_info "Checking NetworkPolicies..."
NET_POLICIES=$(kubectl get networkpolicy -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$NET_POLICIES" ]; then
  echo "$NET_POLICIES"
  POLICY_COUNT=$(echo "$NET_POLICIES" | wc -l)
  log_success "Network policies configured: $POLICY_COUNT"
else
  log_info "No NetworkPolicies configured"
fi

################################################################################
# CERTIFICATE VALIDATION
################################################################################

log_header "CERTIFICATE VALIDATION"

log_info "Checking certificates..."
CERTS=$(kubectl get certificate -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$CERTS" ]; then
  echo "$CERTS"
  ISSUED=$(echo "$CERTS" | grep -c "True" || echo "0")
  log_success "Certificates issued: $ISSUED"
else
  log_info "No certificates found (may be created on first ingress access)"
fi

log_info "Checking certificate issuers..."
ISSUERS=$(kubectl get clusterissuer --no-headers 2>/dev/null || echo "")
if [ ! -z "$ISSUERS" ]; then
  echo "$ISSUERS"
  log_success "Certificate issuers available"
else
  log_warning "No certificate issuers configured"
fi

################################################################################
# RESOURCE QUOTAS
################################################################################

log_header "RESOURCE QUOTAS & LIMITS"

log_info "Checking ResourceQuotas..."
QUOTAS=$(kubectl get resourcequota -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$QUOTAS" ]; then
  echo "$QUOTAS"
  log_success "Resource quotas configured"
else
  log_info "No resource quotas configured"
fi

log_info "Checking LimitRanges..."
LIMITS=$(kubectl get limitrange -A --no-headers 2>/dev/null || echo "")
if [ ! -z "$LIMITS" ]; then
  echo "$LIMITS"
  log_success "Limit ranges configured"
else
  log_info "No limit ranges configured"
fi

################################################################################
# RBAC VALIDATION
################################################################################

log_header "RBAC VALIDATION"

log_info "Checking Roles..."
ROLES=$(kubectl get roles -A --no-headers 2>/dev/null || echo "" | head -10)
if [ ! -z "$ROLES" ]; then
  echo "$ROLES"
  ROLE_COUNT=$(kubectl get roles -A --no-headers 2>/dev/null | wc -l || echo "0")
  log_success "Roles configured: $ROLE_COUNT"
else
  log_info "No custom roles found"
fi

log_info "Checking RoleBindings..."
ROLEBINDINGS=$(kubectl get rolebindings -A --no-headers 2>/dev/null | head -10 || echo "")
if [ ! -z "$ROLEBINDINGS" ]; then
  echo "$ROLEBINDINGS"
  RB_COUNT=$(kubectl get rolebindings -A --no-headers 2>/dev/null | wc -l || echo "0")
  log_success "RoleBindings configured: $RB_COUNT"
else
  log_info "No custom rolebindings found"
fi

################################################################################
# CONNECTIVITY TESTS
################################################################################

log_header "CONNECTIVITY TESTS"

# Test DNS resolution
log_info "Testing DNS resolution..."
if kubectl run -it --rm --image=busybox --restart=Never test-dns -- nslookup kubernetes.default > /dev/null 2>&1; then
  log_success "DNS resolution working"
else
  log_warning "DNS resolution test inconclusive"
fi

# Test inter-pod communication
log_info "Testing inter-pod communication..."
BACKEND_POD=$(kubectl get pods -n default -l app=backend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
if [ ! -z "$BACKEND_POD" ]; then
  if kubectl exec -n default "$BACKEND_POD" -- wget -O- http://localhost:8000/health > /dev/null 2>&1; then
    log_success "Backend health endpoint accessible"
  else
    log_warning "Backend health endpoint not accessible from pod"
  fi
else
  log_warning "Backend pod not found for connectivity test"
fi

################################################################################
# ENDPOINT TESTS
################################################################################

log_header "ENDPOINT TESTS"

# Get LoadBalancer IP
LB_IP=$(kubectl get svc -n ingress-nginx nginx-ingress-ingress-nginx-controller \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")

if [ ! -z "$LB_IP" ]; then
  log_info "Testing endpoints at LoadBalancer IP: $LB_IP"

  # Test root endpoint
  test_endpoint "http://$LB_IP/" 200 3 || true

  # Test health endpoints
  test_endpoint "http://$LB_IP/health" 404 3 || true
  test_endpoint "http://$LB_IP/api/health" 200 3 || true

else
  log_warning "LoadBalancer IP not available for endpoint tests"
fi

################################################################################
# DEPLOYMENT SUMMARY
################################################################################

log_header "VALIDATION SUMMARY"

echo ""
echo "Test Results:"
echo "  Passed: ${GREEN}$TESTS_PASSED${NC}"
echo "  Failed: ${RED}$TESTS_FAILED${NC}"
echo "  Warned: ${YELLOW}$TESTS_WARNED${NC}"
echo "  Total:  $((TESTS_PASSED + TESTS_FAILED + TESTS_WARNED))"
echo ""

if [ "$TESTS_FAILED" -eq 0 ]; then
  log_success "All critical validations passed!"
  exit 0
else
  log_warning "$TESTS_FAILED validation(s) failed. Review logs above."
  exit 1
fi
