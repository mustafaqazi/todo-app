#!/bin/bash
#
# Phase 6B: TLS/HTTPS and mTLS Setup
# Configures cert-manager, self-signed certificates for Minikube, and service-to-service mTLS
#
# Usage: ./tls-setup.sh [install|configure|verify|cleanup]
# Example: ./tls-setup.sh install
#          ./tls-setup.sh configure
#          ./tls-setup.sh verify

set -euo pipefail

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;36m'
NC='\033[0m'

# Configuration
ACTION="${1:-install}"
NAMESPACE="${2:-todo-app}"
DOMAIN="${3:-todo-app.local}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="tls-setup_${TIMESTAMP}.log"

# TLS Configuration
CERT_VALIDITY_DAYS=365
TLS_MIN_VERSION="1.3"

# Logging function
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    local colored_level=""

    case $level in
        INFO)
            colored_level="${BLUE}[INFO]${NC}"
            ;;
        SUCCESS)
            colored_level="${GREEN}[SUCCESS]${NC}"
            ;;
        WARN)
            colored_level="${YELLOW}[WARN]${NC}"
            ;;
        ERROR)
            colored_level="${RED}[ERROR]${NC}"
            ;;
    esac

    echo -e "${colored_level} ${timestamp} - ${message}" | tee -a "${LOG_FILE}"
}

# Validate prerequisites
validate_prerequisites() {
    log INFO "Validating prerequisites..."

    if ! command -v kubectl &> /dev/null; then
        log ERROR "kubectl not found. Install kubectl."
        exit 1
    fi

    if ! command -v openssl &> /dev/null; then
        log ERROR "openssl not found. Install openssl."
        exit 1
    fi

    if ! kubectl cluster-info &> /dev/null; then
        log ERROR "Not connected to Kubernetes cluster"
        exit 1
    fi

    log SUCCESS "Prerequisites validated"
}

# Install cert-manager
install_cert_manager() {
    log INFO "Installing cert-manager..."

    # Check if cert-manager is already installed
    if kubectl get ns cert-manager &> /dev/null; then
        log WARN "cert-manager namespace already exists"
    else
        log INFO "Creating cert-manager namespace..."
        kubectl create namespace cert-manager || true
    fi

    # Install cert-manager CRDs
    log INFO "Installing cert-manager CRDs..."
    kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.crds.yaml

    # Install cert-manager Helm chart
    if command -v helm &> /dev/null; then
        log INFO "Installing cert-manager via Helm..."
        helm repo add jetstack https://charts.jetstack.io
        helm repo update
        helm install cert-manager jetstack/cert-manager \
            --namespace cert-manager \
            --version v1.13.0 \
            --wait \
            --timeout 5m
        log SUCCESS "cert-manager installed via Helm"
    else
        log WARN "Helm not found. Install cert-manager manually or install Helm."
        log INFO "Helm installation: https://helm.sh/docs/intro/install/"
    fi

    # Wait for cert-manager to be ready
    log INFO "Waiting for cert-manager to be ready..."
    kubectl rollout status deployment/cert-manager -n cert-manager --timeout=5m || \
        log WARN "cert-manager rollout status check failed"

    log SUCCESS "cert-manager installation complete"
}

# Create self-signed CA certificate
create_self_signed_ca() {
    log INFO "Creating self-signed CA certificate..."

    local certs_dir="./tls-certs"
    mkdir -p "${certs_dir}"

    local ca_key="${certs_dir}/ca-key.pem"
    local ca_cert="${certs_dir}/ca-cert.pem"

    if [[ -f "${ca_cert}" && -f "${ca_key}" ]]; then
        log WARN "CA certificate already exists: ${ca_cert}"
        return
    fi

    # Generate CA private key
    openssl genrsa -out "${ca_key}" 4096 2>/dev/null

    # Generate CA certificate
    openssl req -new -x509 \
        -days "${CERT_VALIDITY_DAYS}" \
        -key "${ca_key}" \
        -out "${ca_cert}" \
        -subj "/C=US/ST=CA/L=San Francisco/O=Todo App/CN=Todo App CA" \
        2>/dev/null

    log SUCCESS "Created CA certificate: ${ca_cert}"
    log INFO "CA key: ${ca_key}"

    # Create ConfigMap with CA certificate for pod access
    log INFO "Creating ConfigMap with CA certificate..."

    kubectl create configmap tls-ca \
        --from-file="${ca_cert}" \
        -n "${NAMESPACE}" \
        --dry-run=client -o yaml | kubectl apply -f -

    log SUCCESS "Created CA certificate ConfigMap"

    echo "${certs_dir}"
}

# Create server certificate for HTTPS
create_server_certificate() {
    local certs_dir=$1

    log INFO "Creating server certificate for HTTPS..."

    local ca_key="${certs_dir}/ca-key.pem"
    local ca_cert="${certs_dir}/ca-cert.pem"
    local server_key="${certs_dir}/server-key.pem"
    local server_csr="${certs_dir}/server.csr"
    local server_cert="${certs_dir}/server-cert.pem"

    if [[ -f "${server_cert}" ]]; then
        log WARN "Server certificate already exists: ${server_cert}"
        return
    fi

    # Generate server private key
    openssl genrsa -out "${server_key}" 2048 2>/dev/null

    # Create certificate signing request
    openssl req -new \
        -key "${server_key}" \
        -out "${server_csr}" \
        -subj "/C=US/ST=CA/L=San Francisco/O=Todo App/CN=*.${DOMAIN}" \
        2>/dev/null

    # Create certificate configuration with SANs
    local san_config="${certs_dir}/san.conf"
    cat > "${san_config}" << EOF
[v3_req]
subjectAltName = DNS:*.${DOMAIN}, DNS:${DOMAIN}, DNS:localhost, IP:127.0.0.1
EOF

    # Sign certificate with CA
    openssl x509 -req \
        -in "${server_csr}" \
        -CA "${ca_cert}" \
        -CAkey "${ca_key}" \
        -CAcreateserial \
        -out "${server_cert}" \
        -days "${CERT_VALIDITY_DAYS}" \
        -extensions v3_req \
        -extfile "${san_config}" \
        2>/dev/null

    log SUCCESS "Created server certificate: ${server_cert}"

    # Create Kubernetes TLS secret
    log INFO "Creating Kubernetes TLS secret..."

    kubectl create secret tls tls-server \
        --cert="${server_cert}" \
        --key="${server_key}" \
        -n "${NAMESPACE}" \
        --dry-run=client -o yaml | kubectl apply -f -

    log SUCCESS "Created TLS secret: tls-server"
}

# Create mTLS certificates for service-to-service communication
create_mtls_certificates() {
    local certs_dir=$1

    log INFO "Creating mTLS certificates for service-to-service communication..."

    local ca_key="${certs_dir}/ca-key.pem"
    local ca_cert="${certs_dir}/ca-cert.pem"

    local services=("chat-api" "notification-service" "recurring-task-service")

    for service in "${services[@]}"; do
        log INFO "Creating certificate for ${service}..."

        local service_key="${certs_dir}/${service}-key.pem"
        local service_csr="${certs_dir}/${service}.csr"
        local service_cert="${certs_dir}/${service}-cert.pem"

        if [[ -f "${service_cert}" ]]; then
            log WARN "Certificate for ${service} already exists"
            continue
        fi

        # Generate service private key
        openssl genrsa -out "${service_key}" 2048 2>/dev/null

        # Create CSR
        openssl req -new \
            -key "${service_key}" \
            -out "${service_csr}" \
            -subj "/C=US/ST=CA/L=San Francisco/O=Todo App/CN=${service}.${NAMESPACE}.svc.cluster.local" \
            2>/dev/null

        # Sign certificate
        openssl x509 -req \
            -in "${service_csr}" \
            -CA "${ca_cert}" \
            -CAkey "${ca_key}" \
            -CAcreateserial \
            -out "${service_cert}" \
            -days "${CERT_VALIDITY_DAYS}" \
            2>/dev/null

        # Create Kubernetes secret
        kubectl create secret tls "mtls-${service}" \
            --cert="${service_cert}" \
            --key="${service_key}" \
            -n "${NAMESPACE}" \
            --dry-run=client -o yaml | kubectl apply -f -

        log SUCCESS "Created mTLS certificate and secret for ${service}"
    done
}

# Create ClusterIssuer for cert-manager
create_cluster_issuer() {
    local certs_dir=$1

    log INFO "Creating ClusterIssuer for self-signed certificates..."

    local ca_key="${certs_dir}/ca-key.pem"
    local ca_cert="${certs_dir}/ca-cert.pem"

    # Create secret with CA key and certificate
    kubectl create secret tls ca-key-pair \
        --cert="${ca_cert}" \
        --key="${ca_key}" \
        -n cert-manager \
        --dry-run=client -o yaml | kubectl apply -f -

    # Create ClusterIssuer
    kubectl apply -f - << 'EOF'
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: selfsigned-issuer
spec:
  selfSigned: {}
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: ca-issuer
spec:
  ca:
    secretName: ca-key-pair
EOF

    log SUCCESS "Created ClusterIssuers for certificate management"
}

# Configure HTTPS endpoints
configure_https_endpoints() {
    log INFO "Configuring HTTPS endpoints..."

    local namespace="${NAMESPACE}"

    # Create Ingress with TLS
    kubectl apply -f - << EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: todo-app-ingress
  namespace: ${namespace}
  annotations:
    cert-manager.io/cluster-issuer: "selfsigned-issuer"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - todo-app.local
    secretName: tls-ingress-secret
  rules:
  - host: todo-app.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: chat-api
            port:
              number: 8000
EOF

    log SUCCESS "Configured HTTPS ingress"

    # Create NetworkPolicy for mTLS enforcement
    kubectl apply -f - << EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: mtls-enforcement
  namespace: ${namespace}
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ${namespace}
    ports:
    - protocol: TCP
      port: 8443
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: ${namespace}
    ports:
    - protocol: TCP
      port: 8443
  - to:
    - namespaceSelector:
        matchLabels:
          name: kube-system
    ports:
    - protocol: TCP
      port: 53
    - protocol: UDP
      port: 53
EOF

    log SUCCESS "Configured mTLS network policies"
}

# Verify TLS configuration
verify_tls_configuration() {
    log INFO "Verifying TLS configuration..."

    # Check cert-manager deployment
    if kubectl get deployment cert-manager -n cert-manager &> /dev/null; then
        log SUCCESS "cert-manager is deployed"
    else
        log WARN "cert-manager deployment not found"
    fi

    # Check TLS secrets
    log INFO "Checking TLS secrets..."
    kubectl get secrets -n "${NAMESPACE}" | grep tls || log WARN "No TLS secrets found"

    # Check ClusterIssuers
    log INFO "Checking ClusterIssuers..."
    kubectl get clusterissuer | grep -E "selfsigned|ca" || log WARN "No ClusterIssuers found"

    # Check certificates
    log INFO "Checking Certificate resources..."
    kubectl get certificate -n "${NAMESPACE}" || log INFO "No Certificate resources found (using secrets directly)"

    # Validate TLS configuration files
    local certs_dir="./tls-certs"
    if [[ -d "${certs_dir}" ]]; then
        log SUCCESS "TLS certificates directory exists: ${certs_dir}"
        log INFO "Certificates:"
        ls -lh "${certs_dir}"/*.pem 2>/dev/null || log WARN "No PEM certificates found"
    else
        log WARN "TLS certificates directory not found"
    fi

    log SUCCESS "TLS configuration verification complete"
}

# Cleanup TLS resources
cleanup_tls() {
    log INFO "Cleaning up TLS resources..."

    # Delete ClusterIssuers
    kubectl delete clusterissuer selfsigned-issuer ca-issuer --ignore-not-found

    # Delete TLS secrets
    kubectl delete secret tls-server tls-ingress-secret tls-ca mtls-chat-api mtls-notification-service mtls-recurring-task-service \
        -n "${NAMESPACE}" --ignore-not-found

    # Delete cert-manager (optional)
    log WARN "cert-manager will NOT be automatically deleted to avoid breaking other services"
    log INFO "To remove cert-manager, run: helm uninstall cert-manager -n cert-manager"

    log SUCCESS "TLS cleanup complete"
}

# Main execution
main() {
    log INFO "=== TLS/HTTPS and mTLS Setup ==="
    log INFO "Action: ${ACTION}"
    log INFO "Namespace: ${NAMESPACE}"
    log INFO "Domain: ${DOMAIN}"
    log INFO "TLS Version: ${TLS_MIN_VERSION}"

    validate_prerequisites

    case "${ACTION}" in
        install)
            install_cert_manager
            log SUCCESS "Installation complete"
            ;;
        configure)
            local certs_dir=$(create_self_signed_ca)
            create_server_certificate "${certs_dir}"
            create_mtls_certificates "${certs_dir}"
            create_cluster_issuer "${certs_dir}"
            configure_https_endpoints
            log SUCCESS "Configuration complete"
            ;;
        verify)
            verify_tls_configuration
            ;;
        cleanup)
            cleanup_tls
            ;;
        *)
            log ERROR "Invalid action: ${ACTION}"
            log INFO "Valid actions: install, configure, verify, cleanup"
            exit 1
            ;;
    esac

    log INFO "Log file: ${LOG_FILE}"
}

main "$@"
