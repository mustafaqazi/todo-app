#!/bin/bash

################################################################################
# T050: Kubernetes Secrets Setup Script
# Purpose: Create or update Kubernetes secrets for Phase 5 deployment
# Usage: ./setup-secrets.sh [--interactive | --from-env | --from-file FILE]
################################################################################

set -e

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

NAMESPACE="todo-app"
MODE="interactive"
ENV_FILE=""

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

# Parse arguments
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --interactive)
                MODE="interactive"
                shift
                ;;
            --from-env)
                MODE="from-env"
                shift
                ;;
            --from-file)
                MODE="from-file"
                ENV_FILE="$2"
                shift 2
                ;;
            *)
                error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
}

print_usage() {
    cat <<EOF
Usage: $0 [options]

Options:
  --interactive    Prompt for each secret interactively (default)
  --from-env       Load secrets from environment variables
  --from-file FILE Load secrets from .env file

Environment Variables Expected:
  DATABASE_PASSWORD              PostgreSQL password
  DAPR_STATE_STORE_PASSWORD      Dapr state store password
  SENDGRID_API_KEY              SendGrid API key
  FIREBASE_SERVICE_ACCOUNT_JSON  Firebase service account JSON
  JWT_SECRET_KEY                JWT secret key
  COHERE_API_KEY                Cohere AI API key

Example:
  # Interactive mode
  $0 --interactive

  # From environment
  export DATABASE_PASSWORD="my-secure-password"
  $0 --from-env

  # From .env file
  $0 --from-file ../.env

EOF
}

# Check prerequisites
check_prerequisites() {
    if ! command -v kubectl &> /dev/null; then
        error "kubectl not found"
        exit 1
    fi

    if ! kubectl cluster-info &> /dev/null; then
        error "Cannot connect to Kubernetes cluster"
        exit 1
    fi

    if ! kubectl get namespace "$NAMESPACE" &> /dev/null; then
        error "Namespace $NAMESPACE does not exist"
        error "Create it first with: kubectl create namespace $NAMESPACE"
        exit 1
    fi
}

# Interactive mode: prompt for secrets
interactive_mode() {
    print_section "Interactive Secret Setup"

    echo ""
    echo "Enter secrets interactively. Press Ctrl+C to cancel."
    echo ""

    # Database password
    read -sp "DATABASE_PASSWORD (PostgreSQL): " DATABASE_PASSWORD
    echo ""
    if [ -z "$DATABASE_PASSWORD" ]; then
        error "DATABASE_PASSWORD cannot be empty"
        exit 1
    fi

    # Dapr state store password
    read -sp "DAPR_STATE_STORE_PASSWORD: " DAPR_STATE_STORE_PASSWORD
    echo ""
    if [ -z "$DAPR_STATE_STORE_PASSWORD" ]; then
        DAPR_STATE_STORE_PASSWORD="$DATABASE_PASSWORD"  # Default to DB password
    fi

    # SendGrid API key
    read -sp "SENDGRID_API_KEY (leave blank to skip): " SENDGRID_API_KEY
    echo ""
    if [ -z "$SENDGRID_API_KEY" ]; then
        SENDGRID_API_KEY="sk_test_placeholder"  # Placeholder
        warn "Using placeholder for SENDGRID_API_KEY"
    fi

    # Firebase service account
    echo ""
    read -p "Firebase service account JSON file path (leave blank to skip): " FIREBASE_FILE
    if [ -n "$FIREBASE_FILE" ] && [ -f "$FIREBASE_FILE" ]; then
        FIREBASE_SERVICE_ACCOUNT_JSON=$(cat "$FIREBASE_FILE")
    else
        warn "Firebase service account not provided - using placeholder"
        FIREBASE_SERVICE_ACCOUNT_JSON='{"type":"service_account","project_id":"placeholder"}'
    fi

    # JWT secret key
    read -sp "JWT_SECRET_KEY (min 32 chars, leave blank to generate): " JWT_SECRET_KEY
    echo ""
    if [ -z "$JWT_SECRET_KEY" ]; then
        JWT_SECRET_KEY=$(openssl rand -base64 32)
        success "Generated JWT_SECRET_KEY"
    fi

    # Cohere API key
    read -sp "COHERE_API_KEY (leave blank to skip): " COHERE_API_KEY
    echo ""
    if [ -z "$COHERE_API_KEY" ]; then
        COHERE_API_KEY="placeholder"
        warn "Using placeholder for COHERE_API_KEY"
    fi
}

# Load from environment variables
from_env_mode() {
    print_section "Loading Secrets from Environment"

    log "Reading from environment variables..."

    DATABASE_PASSWORD="${DATABASE_PASSWORD:=}"
    DAPR_STATE_STORE_PASSWORD="${DAPR_STATE_STORE_PASSWORD:=$DATABASE_PASSWORD}"
    SENDGRID_API_KEY="${SENDGRID_API_KEY:=sk_test_placeholder}"
    FIREBASE_SERVICE_ACCOUNT_JSON="${FIREBASE_SERVICE_ACCOUNT_JSON:={}}"
    JWT_SECRET_KEY="${JWT_SECRET_KEY:=$(openssl rand -base64 32)}"
    COHERE_API_KEY="${COHERE_API_KEY:=placeholder}"

    if [ -z "$DATABASE_PASSWORD" ]; then
        error "DATABASE_PASSWORD environment variable not set"
        exit 1
    fi

    success "Loaded secrets from environment"
}

# Load from .env file
from_file_mode() {
    print_section "Loading Secrets from File"

    if [ ! -f "$ENV_FILE" ]; then
        error "File not found: $ENV_FILE"
        exit 1
    fi

    log "Reading from file: $ENV_FILE"

    # Source the .env file
    set -a
    source "$ENV_FILE"
    set +a

    DATABASE_PASSWORD="${DATABASE_PASSWORD:=}"
    DAPR_STATE_STORE_PASSWORD="${DAPR_STATE_STORE_PASSWORD:=$DATABASE_PASSWORD}"
    SENDGRID_API_KEY="${SENDGRID_API_KEY:=sk_test_placeholder}"
    FIREBASE_SERVICE_ACCOUNT_JSON="${FIREBASE_SERVICE_ACCOUNT_JSON:={}}"
    JWT_SECRET_KEY="${JWT_SECRET_KEY:=$(openssl rand -base64 32)}"
    COHERE_API_KEY="${COHERE_API_KEY:=placeholder}"

    if [ -z "$DATABASE_PASSWORD" ]; then
        error "DATABASE_PASSWORD not found in file"
        exit 1
    fi

    success "Loaded secrets from file"
}

# Create Kubernetes secret
create_secret() {
    print_section "Creating Kubernetes Secret"

    # Check if secret already exists
    if kubectl get secret app-secrets -n "$NAMESPACE" &> /dev/null; then
        read -p "Secret 'app-secrets' already exists. Replace? (yes/no): " response
        if [ "$response" != "yes" ]; then
            warn "Skipping secret creation"
            return 0
        fi
        log "Deleting existing secret..."
        kubectl delete secret app-secrets -n "$NAMESPACE"
    fi

    log "Creating secret in namespace: $NAMESPACE"

    # Create secret with all key-value pairs
    kubectl create secret generic app-secrets \
        -n "$NAMESPACE" \
        --from-literal=DATABASE_PASSWORD="$DATABASE_PASSWORD" \
        --from-literal=DAPR_STATE_STORE_PASSWORD="$DAPR_STATE_STORE_PASSWORD" \
        --from-literal=SENDGRID_API_KEY="$SENDGRID_API_KEY" \
        --from-literal=FIREBASE_SERVICE_ACCOUNT_JSON="$FIREBASE_SERVICE_ACCOUNT_JSON" \
        --from-literal=JWT_SECRET_KEY="$JWT_SECRET_KEY" \
        --from-literal=COHERE_API_KEY="$COHERE_API_KEY"

    if [ $? -eq 0 ]; then
        success "Secret 'app-secrets' created successfully"
    else
        error "Failed to create secret"
        exit 1
    fi
}

# Verify secret creation
verify_secret() {
    print_section "Verifying Secret"

    if kubectl get secret app-secrets -n "$NAMESPACE" &> /dev/null; then
        success "Secret 'app-secrets' exists"

        log "Secret keys:"
        kubectl get secret app-secrets -n "$NAMESPACE" -o jsonpath='{.data}' | jq 'keys[]' 2>/dev/null || \
            kubectl get secret app-secrets -n "$NAMESPACE" -o jsonpath='{.data}' | grep -o '"[^"]*":' || true

        success "Verify secret content with: kubectl get secret app-secrets -n $NAMESPACE -o yaml"
    else
        error "Secret was not created successfully"
        exit 1
    fi
}

# Print next steps
print_next_steps() {
    print_section "Next Steps"

    cat <<EOF

1. Verify secret creation:
   kubectl get secret app-secrets -n $NAMESPACE -o yaml

2. Update Dapr components with actual database password:
   # Edit 08-dapr-components.yaml and update connectionString

3. Deploy manifests:
   kubectl apply -k k8s/manifests/

4. Check pod status:
   kubectl get pods -n $NAMESPACE

5. View logs:
   kubectl logs -n $NAMESPACE -l app=chat-api

EOF
}

################################################################################
# Main Execution
################################################################################

main() {
    print_usage
    parse_args "$@"

    log "Kubernetes Secrets Setup"
    log "Mode: $MODE"
    log "Namespace: $NAMESPACE"

    check_prerequisites

    case "$MODE" in
        interactive)
            interactive_mode
            ;;
        from-env)
            from_env_mode
            ;;
        from-file)
            from_file_mode
            ;;
    esac

    create_secret
    verify_secret
    print_next_steps

    success "Secret setup complete!"
}

main "$@"
