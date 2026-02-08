#!/bin/bash

################################################################################
# PART A: Create Virtual Cloud Network (VCN)
# Description: Creates VCN, Internet Gateway, and public/private subnets
# Duration: 5-10 minutes
# Prerequisites: OCI CLI configured, compartment ID available
################################################################################

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions for colored output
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
# CONFIGURATION
################################################################################

# Check if environment file exists
if [ ! -f "$HOME/oci-env.sh" ]; then
  log_error "Environment file not found: $HOME/oci-env.sh"
  log_info "Please create $HOME/oci-env.sh with OCI configuration"
  exit 1
fi

# Source environment variables
source "$HOME/oci-env.sh"

# Verify required variables
if [ -z "$OCI_COMPARTMENT_ID" ] || [ -z "$OCI_REGION" ]; then
  log_error "Missing required environment variables"
  exit 1
fi

log_info "Starting VCN creation..."
log_info "Compartment: $OCI_COMPARTMENT_ID"
log_info "Region: $OCI_REGION"

################################################################################
# CREATE VCN
################################################################################

log_info "Step 1: Creating VCN (${VCN_NAME})..."

VCN_RESPONSE=$(oci network vcn create \
  --cidr-block "$VCN_CIDR" \
  --display-name "$VCN_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create VCN"
  echo "$VCN_RESPONSE"
  exit 1
fi

VCN_ID="$VCN_RESPONSE"
log_success "VCN Created: $VCN_ID"

################################################################################
# CREATE INTERNET GATEWAY
################################################################################

log_info "Step 2: Creating Internet Gateway..."

IGW_RESPONSE=$(oci network internet-gateway create \
  --vcn-id "$VCN_ID" \
  --is-enabled true \
  --display-name "todo-app-igw" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create Internet Gateway"
  echo "$IGW_RESPONSE"
  exit 1
fi

IGW_ID="$IGW_RESPONSE"
log_success "Internet Gateway Created: $IGW_ID"

################################################################################
# UPDATE DEFAULT ROUTE TABLE
################################################################################

log_info "Step 3: Configuring route table..."

# Get default route table
ROUTE_TABLE=$(oci network route-table list \
  --vcn-id "$VCN_ID" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --query 'data[0].id' \
  --raw-output)

if [ -z "$ROUTE_TABLE" ]; then
  log_error "Failed to find route table"
  exit 1
fi

log_info "Route Table: $ROUTE_TABLE"

# Update route table to add IGW route
oci network route-table update \
  --rt-id "$ROUTE_TABLE" \
  --route-rules "[{\"cidrBlock\":\"0.0.0.0/0\",\"networkEntityId\":\"$IGW_ID\"}]" \
  --force > /dev/null 2>&1

if [ $? -ne 0 ]; then
  log_error "Failed to update route table"
  exit 1
fi

log_success "Route table updated with IGW route"

################################################################################
# CREATE PUBLIC SUBNET
################################################################################

log_info "Step 4: Creating public subnet (${PUBLIC_SUBNET_CIDR})..."

PUBLIC_SUBNET_RESPONSE=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PUBLIC_SUBNET_CIDR" \
  --display-name "$PUBLIC_SUBNET_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create public subnet"
  echo "$PUBLIC_SUBNET_RESPONSE"
  exit 1
fi

PUBLIC_SUBNET_ID="$PUBLIC_SUBNET_RESPONSE"
log_success "Public Subnet Created: $PUBLIC_SUBNET_ID"

################################################################################
# CREATE PRIVATE SUBNET
################################################################################

log_info "Step 5: Creating private subnet (${PRIVATE_SUBNET_CIDR})..."

PRIVATE_SUBNET_RESPONSE=$(oci network subnet create \
  --vcn-id "$VCN_ID" \
  --cidr-block "$PRIVATE_SUBNET_CIDR" \
  --display-name "$PRIVATE_SUBNET_NAME" \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --prohibit-public-ip-on-instance true \
  --wait-for-state AVAILABLE \
  --query 'data.id' \
  --raw-output 2>&1)

if [ $? -ne 0 ]; then
  log_error "Failed to create private subnet"
  echo "$PRIVATE_SUBNET_RESPONSE"
  exit 1
fi

PRIVATE_SUBNET_ID="$PRIVATE_SUBNET_RESPONSE"
log_success "Private Subnet Created: $PRIVATE_SUBNET_ID"

################################################################################
# SAVE CONFIGURATION
################################################################################

log_info "Step 6: Saving configuration..."

cat >> "$HOME/oke-config.env" << EOF

# Network Resources (created $(date '+%Y-%m-%d %H:%M:%S'))
OCI_VCN_ID="$VCN_ID"
OCI_IGW_ID="$IGW_ID"
OCI_PUBLIC_SUBNET="$PUBLIC_SUBNET_ID"
OCI_PRIVATE_SUBNET="$PRIVATE_SUBNET_ID"
OCI_ROUTE_TABLE="$ROUTE_TABLE"
EOF

log_success "Configuration saved to ~/oke-config.env"

################################################################################
# VALIDATION
################################################################################

log_info "Step 7: Validating network setup..."

# Verify VCN
VCN_STATE=$(oci network vcn get --vcn-id "$VCN_ID" --query 'data.lifecycle_state' --raw-output)
if [ "$VCN_STATE" != "AVAILABLE" ]; then
  log_error "VCN is not in AVAILABLE state: $VCN_STATE"
  exit 1
fi
log_success "VCN is AVAILABLE"

# Verify IGW
IGW_STATE=$(oci network internet-gateway get --ig-id "$IGW_ID" --query 'data.lifecycle_state' --raw-output)
if [ "$IGW_STATE" != "AVAILABLE" ]; then
  log_error "IGW is not in AVAILABLE state: $IGW_STATE"
  exit 1
fi
log_success "IGW is AVAILABLE"

# Verify subnets
PUBLIC_STATE=$(oci network subnet get --subnet-id "$PUBLIC_SUBNET_ID" --query 'data.lifecycle_state' --raw-output)
if [ "$PUBLIC_STATE" != "AVAILABLE" ]; then
  log_error "Public subnet is not in AVAILABLE state: $PUBLIC_STATE"
  exit 1
fi
log_success "Public subnet is AVAILABLE"

PRIVATE_STATE=$(oci network subnet get --subnet-id "$PRIVATE_SUBNET_ID" --query 'data.lifecycle_state' --raw-output)
if [ "$PRIVATE_STATE" != "AVAILABLE" ]; then
  log_error "Private subnet is not in AVAILABLE state: $PRIVATE_STATE"
  exit 1
fi
log_success "Private subnet is AVAILABLE"

################################################################################
# SUMMARY
################################################################################

echo ""
log_success "VCN SETUP COMPLETE"
echo ""
echo "=== Network Summary ==="
echo "VCN ID:            $VCN_ID"
echo "VCN CIDR:          $VCN_CIDR"
echo "IGW ID:            $IGW_ID"
echo "Public Subnet:     $PUBLIC_SUBNET_ID"
echo "  - CIDR:          $PUBLIC_SUBNET_CIDR"
echo "Private Subnet:    $PRIVATE_SUBNET_ID"
echo "  - CIDR:          $PRIVATE_SUBNET_CIDR"
echo ""
log_info "All resources created successfully and in AVAILABLE state"
log_info "Next step: Run 02-create-oke-cluster.sh"
echo ""
