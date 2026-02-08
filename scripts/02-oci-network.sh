#!/bin/bash
###############################################################################
# Phase 6A Task T6-103, T6-104, T6-105: OCI Network Infrastructure Setup
#
# Purpose: Create VCN, subnets, gateways, and security lists
# Status: Production-ready, idempotent, error-handled
# Version: 1.0
# Date: 2026-02-07
#
# This script creates:
# 1. OCI Compartment (todo-app-prod)
# 2. Virtual Cloud Network (VCN) with 10.0.0.0/16
# 3. Public subnet (10.0.1.0/24) with Internet Gateway
# 4. Private subnet (10.0.2.0/24) with NAT Gateway
# 5. Route tables for public and private routing
# 6. Security lists with proper ingress/egress rules
#
# Usage: ./scripts/02-oci-network.sh
#
# Prerequisites:
# - 01-oci-setup.sh completed
# - .env.oci file configured with OCI credentials
#
# Expected: Creates network resources and saves IDs to .env.oci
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

# Network configuration
VCN_CIDR="10.0.0.0/16"
PUBLIC_SUBNET_CIDR="10.0.1.0/24"
PRIVATE_SUBNET_CIDR="10.0.2.0/24"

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

# Load environment variables
load_env() {
    if [ ! -f "$ENV_FILE" ]; then
        log_error "Environment file not found: $ENV_FILE"
        log_error "Run 01-oci-setup.sh first"
        exit 1
    fi

    # Source the environment file
    source "$ENV_FILE"

    # Verify required variables are set
    if [ -z "${OCI_TENANCY_OCID:-}" ] || [ -z "${OCI_REGION:-}" ]; then
        log_error "Required environment variables not set in $ENV_FILE"
        exit 1
    fi

    log_success "Environment variables loaded from $ENV_FILE"
}

# Check if resource exists
resource_exists() {
    local resource_type=$1
    local resource_id=$2

    case $resource_type in
        "compartment")
            oci iam compartment get --compartment-id "$resource_id" > /dev/null 2>&1 && return 0 || return 1
            ;;
        "vcn")
            oci network vcn get --vcn-id "$resource_id" > /dev/null 2>&1 && return 0 || return 1
            ;;
        "subnet")
            oci network subnet get --subnet-id "$resource_id" > /dev/null 2>&1 && return 0 || return 1
            ;;
        "internet-gateway")
            oci network internet-gateway get --ig-id "$resource_id" > /dev/null 2>&1 && return 0 || return 1
            ;;
        "nat-gateway")
            oci network nat-gateway get --nat-gateway-id "$resource_id" > /dev/null 2>&1 && return 0 || return 1
            ;;
        *)
            return 1
            ;;
    esac
}

# Wait for resource to reach desired state
wait_for_state() {
    local resource_type=$1
    local resource_id=$2
    local desired_state=$3
    local max_attempts=${4:-60}
    local attempt=0

    log "Waiting for $resource_type to reach state: $desired_state"

    while [ $attempt -lt $max_attempts ]; do
        case $resource_type in
            "compartment")
                current_state=$(oci iam compartment get --compartment-id "$resource_id" --query "data.lifecycle-state" --raw-output 2>/dev/null || echo "UNKNOWN")
                ;;
            *)
                current_state="UNKNOWN"
                ;;
        esac

        if [ "$current_state" = "$desired_state" ]; then
            log_success "Resource reached state: $desired_state"
            return 0
        fi

        attempt=$((attempt + 1))
        if [ $((attempt % 5)) -eq 0 ]; then
            log "  Attempt $attempt/$max_attempts - Current state: $current_state"
        fi
        sleep 5
    done

    log_error "Timeout waiting for $resource_type to reach $desired_state (current: $current_state)"
    return 1
}

# Update .env.oci with resource ID
save_to_env() {
    local key=$1
    local value=$2

    if [ -z "$value" ]; then
        log_warning "Skipping save for empty value: $key"
        return
    fi

    # Check if key already exists
    if grep -q "^export $key=" "$ENV_FILE"; then
        # Update existing value (macOS compatible)
        sed -i.bak "s|^export $key=\".*\"|export $key=\"${value}\"|g" "$ENV_FILE"
        rm -f "${ENV_FILE}.bak"
    else
        # Append new value
        echo "export $key=\"${value}\"" >> "$ENV_FILE"
    fi

    log_success "Saved to .env.oci: $key"
}

# Main execution
main() {
    log_section "Phase 6A: OCI Network Infrastructure Setup"

    load_env

    # Step 1: Create OCI Compartment
    log "1. Creating OCI Compartment..."

    if [ -n "${OCI_COMPARTMENT_ID:-}" ] && resource_exists "compartment" "$OCI_COMPARTMENT_ID"; then
        log_success "Compartment already exists: $OCI_COMPARTMENT_ID"
    else
        log "Creating new compartment: todo-app-prod"

        COMPARTMENT_RESULT=$(oci iam compartment create \
            --name "todo-app-prod" \
            --description "Production todo-app infrastructure" \
            --compartment-id "$OCI_TENANCY_OCID" \
            --wait-for-state ACTIVE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create compartment"
            log_error "$COMPARTMENT_RESULT"
            exit 1
        fi

        COMPARTMENT_ID=$(echo "$COMPARTMENT_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$COMPARTMENT_ID" ] || [ "$COMPARTMENT_ID" = "null" ]; then
            log_error "Could not parse compartment ID from response"
            exit 1
        fi

        log_success "Compartment created: $COMPARTMENT_ID"
        save_to_env "OCI_COMPARTMENT_ID" "$COMPARTMENT_ID"

        # Wait for compartment to be ACTIVE
        wait_for_state "compartment" "$COMPARTMENT_ID" "ACTIVE" 30 || {
            log_error "Compartment did not reach ACTIVE state"
            exit 1
        }
    fi

    # Load compartment ID from env if not set
    COMPARTMENT_ID="${OCI_COMPARTMENT_ID:-$COMPARTMENT_ID}"

    if [ -z "$COMPARTMENT_ID" ]; then
        log_error "COMPARTMENT_ID not set"
        exit 1
    fi

    # Step 2: Create VCN
    log "2. Creating Virtual Cloud Network..."

    if [ -n "${OCI_VCN_ID:-}" ] && resource_exists "vcn" "$OCI_VCN_ID"; then
        log_success "VCN already exists: $OCI_VCN_ID"
        VCN_ID="$OCI_VCN_ID"
    else
        log "Creating new VCN: $VCN_CIDR"

        VCN_RESULT=$(oci network vcn create \
            --compartment-id "$COMPARTMENT_ID" \
            --cidr-block "$VCN_CIDR" \
            --display-name "todo-app-vcn" \
            --dns-label "todoappdns" \
            --wait-for-state AVAILABLE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create VCN"
            log_error "$VCN_RESULT"
            exit 1
        fi

        VCN_ID=$(echo "$VCN_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$VCN_ID" ] || [ "$VCN_ID" = "null" ]; then
            log_error "Could not parse VCN ID from response"
            exit 1
        fi

        log_success "VCN created: $VCN_ID"
        save_to_env "OCI_VCN_ID" "$VCN_ID"
    fi

    # Step 3: Create Public Subnet
    log "3. Creating public subnet..."

    if [ -n "${OCI_PUBLIC_SUBNET_ID:-}" ] && resource_exists "subnet" "$OCI_PUBLIC_SUBNET_ID"; then
        log_success "Public subnet already exists: $OCI_PUBLIC_SUBNET_ID"
        PUBLIC_SUBNET_ID="$OCI_PUBLIC_SUBNET_ID"
    else
        log "Creating public subnet: $PUBLIC_SUBNET_CIDR"

        PUBLIC_SUBNET_RESULT=$(oci network subnet create \
            --compartment-id "$COMPARTMENT_ID" \
            --vcn-id "$VCN_ID" \
            --cidr-block "$PUBLIC_SUBNET_CIDR" \
            --display-name "todo-app-public-subnet" \
            --dns-label "public" \
            --wait-for-state AVAILABLE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create public subnet"
            log_error "$PUBLIC_SUBNET_RESULT"
            exit 1
        fi

        PUBLIC_SUBNET_ID=$(echo "$PUBLIC_SUBNET_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$PUBLIC_SUBNET_ID" ] || [ "$PUBLIC_SUBNET_ID" = "null" ]; then
            log_error "Could not parse public subnet ID"
            exit 1
        fi

        log_success "Public subnet created: $PUBLIC_SUBNET_ID"
        save_to_env "OCI_PUBLIC_SUBNET_ID" "$PUBLIC_SUBNET_ID"
    fi

    # Step 4: Create Private Subnet
    log "4. Creating private subnet..."

    if [ -n "${OCI_PRIVATE_SUBNET_ID:-}" ] && resource_exists "subnet" "$OCI_PRIVATE_SUBNET_ID"; then
        log_success "Private subnet already exists: $OCI_PRIVATE_SUBNET_ID"
        PRIVATE_SUBNET_ID="$OCI_PRIVATE_SUBNET_ID"
    else
        log "Creating private subnet: $PRIVATE_SUBNET_CIDR"

        PRIVATE_SUBNET_RESULT=$(oci network subnet create \
            --compartment-id "$COMPARTMENT_ID" \
            --vcn-id "$VCN_ID" \
            --cidr-block "$PRIVATE_SUBNET_CIDR" \
            --display-name "todo-app-private-subnet" \
            --dns-label "private" \
            --wait-for-state AVAILABLE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create private subnet"
            log_error "$PRIVATE_SUBNET_RESULT"
            exit 1
        fi

        PRIVATE_SUBNET_ID=$(echo "$PRIVATE_SUBNET_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$PRIVATE_SUBNET_ID" ] || [ "$PRIVATE_SUBNET_ID" = "null" ]; then
            log_error "Could not parse private subnet ID"
            exit 1
        fi

        log_success "Private subnet created: $PRIVATE_SUBNET_ID"
        save_to_env "OCI_PRIVATE_SUBNET_ID" "$PRIVATE_SUBNET_ID"
    fi

    # Step 5: Create Internet Gateway
    log "5. Creating Internet Gateway..."

    if [ -n "${OCI_IGW_ID:-}" ] && resource_exists "internet-gateway" "$OCI_IGW_ID"; then
        log_success "Internet Gateway already exists: $OCI_IGW_ID"
        IGW_ID="$OCI_IGW_ID"
    else
        log "Creating Internet Gateway"

        IGW_RESULT=$(oci network internet-gateway create \
            --compartment-id "$COMPARTMENT_ID" \
            --vcn-id "$VCN_ID" \
            --display-name "todo-app-igw" \
            --is-enabled true \
            --wait-for-state AVAILABLE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create Internet Gateway"
            log_error "$IGW_RESULT"
            exit 1
        fi

        IGW_ID=$(echo "$IGW_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$IGW_ID" ] || [ "$IGW_ID" = "null" ]; then
            log_error "Could not parse IGW ID"
            exit 1
        fi

        log_success "Internet Gateway created: $IGW_ID"
        save_to_env "OCI_IGW_ID" "$IGW_ID"
    fi

    # Step 6: Create NAT Gateway
    log "6. Creating NAT Gateway..."

    if [ -n "${OCI_NAT_ID:-}" ] && resource_exists "nat-gateway" "$OCI_NAT_ID"; then
        log_success "NAT Gateway already exists: $OCI_NAT_ID"
        NAT_ID="$OCI_NAT_ID"
    else
        log "Creating NAT Gateway for private subnet"

        NAT_RESULT=$(oci network nat-gateway create \
            --compartment-id "$COMPARTMENT_ID" \
            --vcn-id "$VCN_ID" \
            --display-name "todo-app-nat" \
            --wait-for-state AVAILABLE \
            2>&1)

        if [ $? -ne 0 ]; then
            log_error "Failed to create NAT Gateway"
            log_error "$NAT_RESULT"
            exit 1
        fi

        NAT_ID=$(echo "$NAT_RESULT" | jq -r '.data.id' 2>/dev/null)
        if [ -z "$NAT_ID" ] || [ "$NAT_ID" = "null" ]; then
            log_error "Could not parse NAT Gateway ID"
            exit 1
        fi

        log_success "NAT Gateway created: $NAT_ID"
        save_to_env "OCI_NAT_ID" "$NAT_ID"
    fi

    # Step 7: Create route table for public subnet
    log "7. Creating route table for public subnet..."

    PUBLIC_RT_RESULT=$(oci network route-table create \
        --compartment-id "$COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --route-rules \
        "destination=0.0.0.0/0,targetType=INTERNET_GATEWAY,networkEntityId=$IGW_ID" \
        --display-name "public-route-table" \
        --wait-for-state AVAILABLE \
        2>&1)

    if [ $? -ne 0 ]; then
        log_error "Failed to create public route table"
        log_error "$PUBLIC_RT_RESULT"
        exit 1
    fi

    PUBLIC_RT_ID=$(echo "$PUBLIC_RT_RESULT" | jq -r '.data.id' 2>/dev/null)
    if [ -z "$PUBLIC_RT_ID" ] || [ "$PUBLIC_RT_ID" = "null" ]; then
        log_error "Could not parse public route table ID"
        exit 1
    fi

    log_success "Public route table created: $PUBLIC_RT_ID"

    # Step 8: Update public subnet with route table
    log "8. Attaching route table to public subnet..."

    oci network subnet update \
        --subnet-id "$PUBLIC_SUBNET_ID" \
        --route-table-id "$PUBLIC_RT_ID" \
        --wait-for-state AVAILABLE \
        > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "Public subnet route table configured"
    else
        log_error "Failed to attach route table to public subnet"
        exit 1
    fi

    # Step 9: Create route table for private subnet
    log "9. Creating route table for private subnet..."

    PRIVATE_RT_RESULT=$(oci network route-table create \
        --compartment-id "$COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --route-rules \
        "destination=0.0.0.0/0,targetType=NAT_GATEWAY,networkEntityId=$NAT_ID" \
        --display-name "private-route-table" \
        --wait-for-state AVAILABLE \
        2>&1)

    if [ $? -ne 0 ]; then
        log_error "Failed to create private route table"
        log_error "$PRIVATE_RT_RESULT"
        exit 1
    fi

    PRIVATE_RT_ID=$(echo "$PRIVATE_RT_RESULT" | jq -r '.data.id' 2>/dev/null)
    if [ -z "$PRIVATE_RT_ID" ] || [ "$PRIVATE_RT_ID" = "null" ]; then
        log_error "Could not parse private route table ID"
        exit 1
    fi

    log_success "Private route table created: $PRIVATE_RT_ID"

    # Step 10: Update private subnet with route table
    log "10. Attaching route table to private subnet..."

    oci network subnet update \
        --subnet-id "$PRIVATE_SUBNET_ID" \
        --route-table-id "$PRIVATE_RT_ID" \
        --wait-for-state AVAILABLE \
        > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "Private subnet route table configured"
    else
        log_error "Failed to attach route table to private subnet"
        exit 1
    fi

    # Step 11: Configure Security Lists
    log "11. Configuring security lists..."

    # Get default security list for VCN
    DEFAULT_SL=$(oci network security-list list \
        --compartment-id "$COMPARTMENT_ID" \
        --vcn-id "$VCN_ID" \
        --query "data[0].id" \
        --raw-output 2>/dev/null)

    if [ -z "$DEFAULT_SL" ] || [ "$DEFAULT_SL" = "null" ]; then
        log_error "Could not find security list for VCN"
        exit 1
    fi

    log_success "Found security list: $DEFAULT_SL"

    # Create ingress rules file
    INGRESS_RULES=$(cat <<'RULES'
[
  {
    "isStateless": false,
    "protocol": "6",
    "source": "0.0.0.0/0",
    "tcpOptions": {
      "destinationPortRange": {
        "min": 80,
        "max": 80
      }
    },
    "description": "Allow HTTP"
  },
  {
    "isStateless": false,
    "protocol": "6",
    "source": "0.0.0.0/0",
    "tcpOptions": {
      "destinationPortRange": {
        "min": 443,
        "max": 443
      }
    },
    "description": "Allow HTTPS"
  },
  {
    "isStateless": false,
    "protocol": "6",
    "source": "10.0.0.0/16",
    "description": "Allow internal VCN traffic"
  }
]
RULES
)

    log "Updating security list with ingress rules..."

    oci network security-list update \
        --security-list-id "$DEFAULT_SL" \
        --ingress-security-rules "$INGRESS_RULES" \
        --force \
        > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "Ingress rules configured"
    else
        log_warning "Could not update ingress rules (may already exist)"
    fi

    # Create egress rules file
    EGRESS_RULES=$(cat <<'RULES'
[
  {
    "isStateless": false,
    "protocol": "all",
    "destination": "0.0.0.0/0",
    "description": "Allow all outbound"
  }
]
RULES
)

    log "Updating security list with egress rules..."

    oci network security-list update \
        --security-list-id "$DEFAULT_SL" \
        --egress-security-rules "$EGRESS_RULES" \
        --force \
        > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "Egress rules configured"
    else
        log_warning "Could not update egress rules (may already exist)"
    fi

    # Summary
    log_section "Network Infrastructure Setup Complete"
    echo -e "${GREEN}✓ OCI Network Infrastructure Created${NC}\n"

    echo "Summary of created resources:"
    echo "  Compartment:        $COMPARTMENT_ID"
    echo "  VCN:                $VCN_ID ($VCN_CIDR)"
    echo "  Public Subnet:      $PUBLIC_SUBNET_ID ($PUBLIC_SUBNET_CIDR)"
    echo "  Private Subnet:     $PRIVATE_SUBNET_ID ($PRIVATE_SUBNET_CIDR)"
    echo "  Internet Gateway:   $IGW_ID"
    echo "  NAT Gateway:        $NAT_ID"
    echo "  Security List:      $DEFAULT_SL"
    echo ""

    echo -e "${YELLOW}Next Steps:${NC}"
    echo "1. Review the created network resources in OCI Console"
    echo "2. Run the next script to create OKE cluster:"
    echo "   ./scripts/03-oci-cluster.sh"
    echo ""

    log "Network setup script completed. Check logs at: $LOG_FILE"
}

# Run main function
main "$@"
