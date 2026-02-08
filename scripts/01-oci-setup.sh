#!/bin/bash
###############################################################################
# Phase 6A Task T6-101 & T6-102: OCI Setup and CLI Configuration
#
# Purpose: Configure OCI CLI authentication and credentials management
# Status: Production-ready, idempotent, error-handled
# Version: 1.0
# Date: 2026-02-07
#
# This script:
# 1. Validates OCI CLI installation (v3.0+)
# 2. Configures OCI CLI with API credentials
# 3. Verifies authentication
# 4. Saves credentials to .env.oci environment file
#
# Usage: ./scripts/01-oci-setup.sh
#
# Prerequisites:
# - OCI CLI installed (brew install oci-cli or from oracle.com)
# - OCI account with tenancy and user created
# - API signing key downloaded and fingerprint noted
# - Auth token created in OCI Console
###############################################################################

set -euo pipefail

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_DIR="${PROJECT_ROOT}/logs"
LOG_FILE="${LOG_DIR}/phase6-setup.log"
ENV_FILE="${PROJECT_ROOT}/.env.oci"

# Create logs directory
mkdir -p "$LOG_DIR"

# Functions
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[${timestamp}] [${level}] ${message}" >> "$LOG_FILE"
    echo -e "${BLUE}[${level}]${NC} ${message}"
}

log_success() {
    local message="$@"
    echo -e "${GREEN}✓${NC} $message" | tee -a "$LOG_FILE"
}

log_error() {
    local message="$@"
    echo -e "${RED}✗${NC} $message" | tee -a "$LOG_FILE"
}

log_warning() {
    local message="$@"
    echo -e "${YELLOW}⚠${NC} $message" | tee -a "$LOG_FILE"
}

log_section() {
    local title="$@"
    echo -e "\n${BLUE}=== ${title} ===${NC}\n" | tee -a "$LOG_FILE"
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "Command '$1' not found. Please install it and try again."
        return 1
    fi
    return 0
}

validate_ocid_format() {
    local ocid=$1
    local expected_prefix=$2

    if [[ $ocid == ${expected_prefix}* ]]; then
        return 0
    else
        log_error "Invalid OCID format. Expected to start with '$expected_prefix', got: $ocid"
        return 1
    fi
}

# Main execution
main() {
    log_section "Phase 6A: OCI Setup and CLI Configuration"

    # Step 1: Verify OCI CLI installation
    log "1. Checking OCI CLI installation..."
    if ! check_command "oci"; then
        log_error "OCI CLI not installed. Install from: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm"
        exit 1
    fi

    OCI_VERSION=$(oci --version 2>&1 | cut -d' ' -f2)
    log_success "OCI CLI version: $OCI_VERSION"

    # Verify version is 3.0+
    MAJOR_VERSION=$(echo "$OCI_VERSION" | cut -d'.' -f1)
    if [ "$MAJOR_VERSION" -lt 3 ]; then
        log_error "OCI CLI version 3.0+ required. Current: $OCI_VERSION"
        exit 1
    fi

    # Step 2: Check for existing OCI configuration
    log "2. Checking for existing OCI configuration..."
    if [ -f ~/.oci/config ]; then
        log_warning "OCI config file already exists at ~/.oci/config"
        read -p "Do you want to reconfigure OCI CLI? (y/n): " -r RECONFIGURE
        if [[ $RECONFIGURE =~ ^[Yy]$ ]]; then
            log "Proceeding with OCI CLI reconfiguration..."
        else
            log_success "Using existing OCI configuration"
            SKIP_CONFIG=true
        fi
    fi

    # Step 3: Run OCI CLI setup if needed
    if [ "${SKIP_CONFIG:-false}" != "true" ]; then
        log "3. Configuring OCI CLI with interactive setup..."
        echo -e "\n${YELLOW}You will be prompted for the following information:${NC}"
        echo "  - Tenancy OCID: Found in OCI Console > Profile > Tenancy"
        echo "  - User OCID: Found in OCI Console > Profile > User"
        echo "  - API Key fingerprint: Shown when you generated the API key"
        echo "  - Private key file path: Path to the downloaded PEM file (~/.oci/oci_api_key.pem)"
        echo "  - Default region: us-phoenix-1 (or your preferred region)"
        echo ""

        # Run OCI setup
        oci setup config

        if [ $? -ne 0 ]; then
            log_error "OCI CLI setup failed. Check the credentials and try again."
            exit 1
        fi
    fi

    # Step 4: Verify OCI authentication
    log "4. Verifying OCI CLI authentication..."

    # Extract credentials from OCI config
    if [ ! -f ~/.oci/config ]; then
        log_error "OCI config file not found at ~/.oci/config"
        exit 1
    fi

    # Parse OCI config to extract credentials
    TENANCY_OCID=$(grep "^tenancy=" ~/.oci/config | cut -d'=' -f2 | head -1)
    USER_OCID=$(grep "^user=" ~/.oci/config | cut -d'=' -f2 | head -1)
    FINGERPRINT=$(grep "^fingerprint=" ~/.oci/config | cut -d'=' -f2 | head -1)
    KEY_FILE=$(grep "^key_file=" ~/.oci/config | cut -d'=' -f2 | head -1)
    REGION=$(grep "^region=" ~/.oci/config | cut -d'=' -f2 | head -1)

    if [ -z "$TENANCY_OCID" ] || [ -z "$USER_OCID" ]; then
        log_error "Could not extract credentials from OCI config"
        exit 1
    fi

    log_success "Credentials extracted from OCI config:"
    log "  Tenancy OCID: ${TENANCY_OCID:0:20}..."
    log "  User OCID: ${USER_OCID:0:20}..."
    log "  Region: $REGION"

    # Test authentication by calling OCI API
    log "5. Testing OCI CLI authentication..."
    if oci iam user get --user-id "$USER_OCID" > /dev/null 2>&1; then
        log_success "OCI CLI authentication successful!"
    else
        log_error "OCI CLI authentication failed. Check credentials and API key."
        exit 1
    fi

    # Step 5: Save credentials to .env.oci
    log "6. Saving credentials to .env.oci..."

    # Expand key file path
    KEY_FILE_EXPANDED=$(eval echo "$KEY_FILE")

    # Verify key file exists
    if [ ! -f "$KEY_FILE_EXPANDED" ]; then
        log_error "API key file not found at: $KEY_FILE_EXPANDED"
        exit 1
    fi
    log_success "API key file found: $KEY_FILE_EXPANDED"

    # Create .env.oci file
    cat > "$ENV_FILE" << 'EOF'
################################################################################
# OCI Configuration - Phase 6 Deployment
# Generated by: 01-oci-setup.sh
# Date: $(date -u +%Y-%m-%dT%H:%M:%SZ)
#
# DO NOT COMMIT THIS FILE TO GITHUB - Add to .gitignore
# Store securely and share only with authorized team members
################################################################################

# OCI Account Information
export OCI_TENANCY_OCID="__TENANCY_OCID__"
export OCI_USER_OCID="__USER_OCID__"
export OCI_FINGERPRINT="__FINGERPRINT__"
export OCI_KEY_FILE="__KEY_FILE__"
export OCI_REGION="__REGION__"

# OCI Resource IDs (populated after infrastructure creation)
export OCI_COMPARTMENT_ID=""
export OCI_VCN_ID=""
export OCI_PUBLIC_SUBNET_ID=""
export OCI_PRIVATE_SUBNET_ID=""
export OCI_IGW_ID=""
export OCI_NAT_ID=""
export OCI_CLUSTER_ID=""
export OCI_NODEPOOL_ID=""

# OCI Container Registry
export OCI_REGISTRY_HOST="phx.ocir.io"
export OCI_REGISTRY_NAMESPACE=""
export OCI_REGISTRY_AUTH_TOKEN=""

# Kubernetes Configuration
export KUBECONFIG="$HOME/.kube/config-oci"

# Application Configuration
export APP_DOMAIN="todo-app.example.com"
export DATABASE_URL=""
export KAFKA_BOOTSTRAP_SERVERS=""

# GitHub CI/CD Configuration
export GITHUB_OWNER=""
export GITHUB_REPO=""

# Optional: OCI Vault
export OCI_VAULT_ID=""

################################################################################
# Loading instructions:
# 1. Manually edit this file and fill in the exported variables
# 2. Source this file: source .env.oci
# 3. Run next deployment script: ./scripts/02-oci-network.sh
################################################################################
EOF

    # Replace placeholders in .env.oci
    sed -i.bak "s|__TENANCY_OCID__|${TENANCY_OCID}|g" "$ENV_FILE"
    sed -i.bak "s|__USER_OCID__|${USER_OCID}|g" "$ENV_FILE"
    sed -i.bak "s|__FINGERPRINT__|${FINGERPRINT}|g" "$ENV_FILE"
    sed -i.bak "s|__KEY_FILE__|${KEY_FILE}|g" "$ENV_FILE"
    sed -i.bak "s|__REGION__|${REGION}|g" "$ENV_FILE"
    rm -f "${ENV_FILE}.bak"

    log_success ".env.oci file created at: $ENV_FILE"

    # Step 6: Get auth token from OCI Console
    log "7. Auth token generation (manual step)..."
    echo -e "\n${YELLOW}IMPORTANT: Create an Auth Token in OCI Console:${NC}"
    echo "  1. Go to OCI Console > Profile > Auth Tokens"
    echo "  2. Click 'Generate Token'"
    echo "  3. Copy the token (displayed only once)"
    echo "  4. Add to .env.oci: export OCI_REGISTRY_AUTH_TOKEN='<token>'"
    echo ""

    # Step 7: Get registry namespace
    log "8. Retrieving OCI Container Registry namespace..."
    if REGISTRY_NAMESPACE=$(oci os ns get --query "data" --raw-output 2>/dev/null); then
        log_success "Registry namespace: $REGISTRY_NAMESPACE"

        # Update .env.oci with registry namespace
        sed -i.bak "s|export OCI_REGISTRY_NAMESPACE=\"\"|export OCI_REGISTRY_NAMESPACE=\"${REGISTRY_NAMESPACE}\"|g" "$ENV_FILE"
        rm -f "${ENV_FILE}.bak"

        log_success "Updated .env.oci with registry namespace"
    else
        log_warning "Could not auto-retrieve registry namespace. Manually add to .env.oci"
    fi

    # Step 8: Display summary
    log_section "OCI Setup Complete"
    echo -e "${GREEN}✓ OCI CLI configured successfully${NC}"
    echo -e "${GREEN}✓ Credentials saved to: $ENV_FILE${NC}\n"

    echo -e "${YELLOW}Next Steps:${NC}"
    echo "1. Review .env.oci and fill in remaining values:"
    echo "   - OCI_REGISTRY_AUTH_TOKEN (from OCI Console)"
    echo "   - GITHUB_OWNER and GITHUB_REPO (for CI/CD)"
    echo ""
    echo "2. Source the environment file:"
    echo "   source .env.oci"
    echo ""
    echo "3. Run the next script to create network infrastructure:"
    echo "   ./scripts/02-oci-network.sh"
    echo ""

    # Verify .env.oci is not in git
    if grep -q "\.env\.oci" "${PROJECT_ROOT}/.gitignore" 2>/dev/null; then
        log_success ".env.oci already in .gitignore"
    else
        log_warning "Adding .env.oci to .gitignore..."
        echo ".env.oci" >> "${PROJECT_ROOT}/.gitignore"
        log_success "Updated .gitignore"
    fi

    log "OCI setup script completed. Check logs at: $LOG_FILE"
}

# Run main function
main "$@"
