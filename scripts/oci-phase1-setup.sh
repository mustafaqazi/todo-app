#!/bin/bash

################################################################################
# Phase 1 OCI Foundation Setup Script
#
# This script automates the creation of OCI infrastructure for Phase 6
# deployment of the todo-app on Oracle Kubernetes Engine (OKE).
#
# Tasks Covered:
#   T6-101: Gather OCI credentials
#   T6-102: Install and configure OCI CLI
#   T6-103: Create compartment
#   T6-104: Create VCN and network infrastructure
#   T6-105: Configure security lists
#   T6-106: Provision OKE cluster
#
# Prerequisites:
#   - .env.oci file with OCI credentials populated
#   - OCI CLI v3.0+ installed
#   - kubectl v1.28+ installed
#   - Internet connectivity
#
# Usage:
#   ./scripts/oci-phase1-setup.sh
#
# This script is idempotent - safe to run multiple times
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
  echo "Please copy .env.oci.template to .env.oci and fill in your OCI credentials"
  exit 1
fi

# Source environment variables
source .env.oci

print_header "Phase 1: OCI Foundation Setup"
echo "Starting: $(date)"
echo "Region: $OCI_REGION"
echo "Tenancy: $OCI_TENANCY_OCID"

# T6-102: Verify OCI CLI
print_header "T6-102: Verifying OCI CLI Installation"

if ! command -v oci &> /dev/null; then
  print_error "OCI CLI is not installed"
  echo "Visit: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm"
  exit 1
fi

OCI_VERSION=$(oci --version 2>&1)
print_success "OCI CLI installed: $OCI_VERSION"

# Verify OCI configuration
if ! oci iam user get --user-id "$OCI_USER_OCID" --region "$OCI_REGION" &> /dev/null; then
  print_error "OCI CLI authentication failed"
  echo "Check your credentials in .env.oci"
  exit 1
fi

print_success "OCI CLI authentication verified"

# T6-103: Create Compartment
print_header "T6-103: Creating OCI Compartment"

if [ -z "$OCI_COMPARTMENT_ID" ] || [ "$OCI_COMPARTMENT_ID" = "" ]; then
  print_info "Creating compartment 'todo-app-prod'..."

  COMPARTMENT_RESPONSE=$(oci iam compartment create \
    --compartment-id "$OCI_TENANCY_OCID" \
    --name "todo-app-prod" \
    --description "Compartment for todo-app Phase 6 deployment" \
    --region "$OCI_REGION" 2>&1)

  COMPARTMENT_ID=$(echo "$COMPARTMENT_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)

  if [ -n "$COMPARTMENT_ID" ]; then
    sed -i "s|export OCI_COMPARTMENT_ID=\"\"|export OCI_COMPARTMENT_ID=\"$COMPARTMENT_ID\"|" .env.oci
    print_success "Compartment created: $COMPARTMENT_ID"
  else
    print_error "Failed to create compartment"
    exit 1
  fi
else
  print_success "Compartment already exists: $OCI_COMPARTMENT_ID"
fi

# Reload environment
source .env.oci

# T6-104: Create VCN and Network Infrastructure
print_header "T6-104: Creating VCN and Network Infrastructure"

if [ -z "$OCI_VCN_ID" ] || [ "$OCI_VCN_ID" = "" ]; then
  print_info "Creating VCN (10.0.0.0/16)..."

  VCN_RESPONSE=$(oci network vcn create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --cidr-block "10.0.0.0/16" \
    --display-name "todo-app-vcn" \
    --region "$OCI_REGION" 2>&1)

  VCN_ID=$(echo "$VCN_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_VCN_ID=\"\"|export OCI_VCN_ID=\"$VCN_ID\"|" .env.oci
  print_success "VCN created: $VCN_ID"

  sleep 2

  # Create Internet Gateway
  print_info "Creating Internet Gateway..."
  IGW_RESPONSE=$(oci network internet-gateway create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --is-enabled true \
    --display-name "todo-app-igw" \
    --region "$OCI_REGION" 2>&1)

  IGW_ID=$(echo "$IGW_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_IGW_ID=\"\"|export OCI_IGW_ID=\"$IGW_ID\"|" .env.oci
  print_success "Internet Gateway created: $IGW_ID"

  # Create NAT Gateway
  print_info "Creating NAT Gateway..."
  NAT_RESPONSE=$(oci network nat-gateway create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --display-name "todo-app-nat" \
    --region "$OCI_REGION" 2>&1)

  NAT_ID=$(echo "$NAT_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_NAT_ID=\"\"|export OCI_NAT_ID=\"$NAT_ID\"|" .env.oci
  print_success "NAT Gateway created: $NAT_ID"

  # Create Route Tables
  print_info "Creating route tables..."
  PUB_RT_RESPONSE=$(oci network route-table create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --display-name "todo-app-public-rt" \
    --route-rules '[{"cidrBlock":"0.0.0.0/0","networkEntityId":"'"$IGW_ID"'"}]' \
    --region "$OCI_REGION" 2>&1)

  PUBLIC_RT_ID=$(echo "$PUB_RT_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_PUBLIC_ROUTE_TABLE_ID=\"\"|export OCI_PUBLIC_ROUTE_TABLE_ID=\"$PUBLIC_RT_ID\"|" .env.oci
  print_success "Public route table created"

  PRIV_RT_RESPONSE=$(oci network route-table create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --display-name "todo-app-private-rt" \
    --route-rules '[{"cidrBlock":"0.0.0.0/0","networkEntityId":"'"$NAT_ID"'"}]' \
    --region "$OCI_REGION" 2>&1)

  PRIVATE_RT_ID=$(echo "$PRIV_RT_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_PRIVATE_ROUTE_TABLE_ID=\"\"|export OCI_PRIVATE_ROUTE_TABLE_ID=\"$PRIVATE_RT_ID\"|" .env.oci
  print_success "Private route table created"

  # Create Subnets
  print_info "Creating subnets..."
  PUB_SUBNET_RESPONSE=$(oci network subnet create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --cidr-block "10.0.1.0/24" \
    --display-name "todo-app-public-subnet" \
    --route-table-id "$PUBLIC_RT_ID" \
    --region "$OCI_REGION" 2>&1)

  PUBLIC_SUBNET_ID=$(echo "$PUB_SUBNET_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_PUBLIC_SUBNET_ID=\"\"|export OCI_PUBLIC_SUBNET_ID=\"$PUBLIC_SUBNET_ID\"|" .env.oci
  print_success "Public subnet created (10.0.1.0/24)"

  PRIV_SUBNET_RESPONSE=$(oci network subnet create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" \
    --cidr-block "10.0.2.0/24" \
    --display-name "todo-app-private-subnet" \
    --route-table-id "$PRIVATE_RT_ID" \
    --prohibit-internet-ingress true \
    --prohibit-public-ip-on-vnic true \
    --region "$OCI_REGION" 2>&1)

  PRIVATE_SUBNET_ID=$(echo "$PRIV_SUBNET_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
  sed -i "s|export OCI_PRIVATE_SUBNET_ID=\"\"|export OCI_PRIVATE_SUBNET_ID=\"$PRIVATE_SUBNET_ID\"|" .env.oci
  print_success "Private subnet created (10.0.2.0/24)"
else
  print_success "VCN already exists: $OCI_VCN_ID"
fi

# T6-105: Configure Security Lists
print_header "T6-105: Configuring Security Lists"

source .env.oci

DEFAULT_SL=$(oci network security-list list \
  --compartment-id "$OCI_COMPARTMENT_ID" \
  --vcn-id "$OCI_VCN_ID" \
  --region "$OCI_REGION" 2>&1 | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)

if [ -n "$DEFAULT_SL" ]; then
  print_info "Updating security list rules..."

  oci network security-list update \
    --security-list-id "$DEFAULT_SL" \
    --force \
    --ingress-security-rules '[
      {"protocol":"6","source":"0.0.0.0/0","tcpOptions":{"destinationPortRange":{"min":80,"max":80}},"description":"Allow HTTP"},
      {"protocol":"6","source":"0.0.0.0/0","tcpOptions":{"destinationPortRange":{"min":443,"max":443}},"description":"Allow HTTPS"},
      {"protocol":"6","source":"10.0.0.0/16","description":"Allow TCP from VCN"},
      {"protocol":"17","source":"10.0.0.0/16","description":"Allow UDP from VCN"},
      {"protocol":"1","source":"10.0.0.0/16","icmpOptions":{"type":3,"code":4},"description":"Allow ICMP"}
    ]' \
    --egress-security-rules '[
      {"protocol":"all","destination":"0.0.0.0/0","description":"Allow all outbound"}
    ]' \
    --region "$OCI_REGION" > /dev/null 2>&1

  print_success "Security list configured"
fi

# T6-106: Provision OKE Cluster
print_header "T6-106: Provisioning OKE Cluster"

if [ -z "$OCI_CLUSTER_ID" ] || [ "$OCI_CLUSTER_ID" = "" ]; then
  print_info "Creating OKE cluster 'todo-app-prod'..."
  print_info "Note: This may take 45-60 minutes. Monitoring will begin shortly."

  CLUSTER_RESPONSE=$(oci ce cluster create \
    --compartment-id "$OCI_COMPARTMENT_ID" \
    --name "todo-app-prod" \
    --vcn-id "$OCI_VCN_ID" \
    --kubernetes-version "v1.34.2" \
    --region "$OCI_REGION" 2>&1)

  CLUSTER_ID=$(echo "$CLUSTER_RESPONSE" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)

  if [ -n "$CLUSTER_ID" ]; then
    sed -i "s|export OCI_CLUSTER_ID=\"\"|export OCI_CLUSTER_ID=\"$CLUSTER_ID\"|" .env.oci
    print_success "Cluster creation initiated: $CLUSTER_ID"

    # Wait for cluster to be ACTIVE
    print_info "Waiting for cluster to become ACTIVE (this may take 45-60 minutes)..."

    WAIT_TIME=0
    MAX_WAIT=3600  # 60 minutes
    CHECK_INTERVAL=60  # Check every 60 seconds

    while [ $WAIT_TIME -lt $MAX_WAIT ]; do
      CLUSTER_STATUS=$(oci ce cluster get \
        --cluster-id "$CLUSTER_ID" \
        --region "$OCI_REGION" 2>&1 | grep -o '"lifecycle-state": "[^"]*"' | cut -d'"' -f4)

      ELAPSED=$((WAIT_TIME / 60))

      if [ "$CLUSTER_STATUS" = "ACTIVE" ]; then
        print_success "Cluster ACTIVE (after ${ELAPSED} minutes)"
        break
      elif [ "$CLUSTER_STATUS" = "CREATING" ]; then
        printf "  [%02d:%02d] Status: %s\n" $((ELAPSED / 60)) $((ELAPSED % 60)) "$CLUSTER_STATUS"
      else
        printf "  [%02d:%02d] Status: %s\n" $((ELAPSED / 60)) $((ELAPSED % 60)) "$CLUSTER_STATUS"
      fi

      WAIT_TIME=$((WAIT_TIME + CHECK_INTERVAL))
      sleep $CHECK_INTERVAL
    done

    if [ $WAIT_TIME -ge $MAX_WAIT ]; then
      print_error "Cluster creation is taking longer than expected"
      echo "Check status: oci ce cluster get --cluster-id $CLUSTER_ID --region $OCI_REGION"
    fi
  else
    print_error "Failed to create cluster"
    exit 1
  fi
else
  CLUSTER_STATUS=$(oci ce cluster get \
    --cluster-id "$OCI_CLUSTER_ID" \
    --region "$OCI_REGION" 2>&1 | grep -o '"lifecycle-state": "[^"]*"' | cut -d'"' -f4)

  print_success "Cluster already exists (Status: $CLUSTER_STATUS)"
fi

print_header "Phase 1 Setup Complete"
echo "Status: $(date)"
echo ""
echo "Summary:"
echo "  Compartment: $OCI_COMPARTMENT_ID"
echo "  VCN: $OCI_VCN_ID"
echo "  Public Subnet: $OCI_PUBLIC_SUBNET_ID"
echo "  Private Subnet: $OCI_PRIVATE_SUBNET_ID"
echo "  OKE Cluster: $OCI_CLUSTER_ID"
echo ""
echo "Next: Run ./scripts/oci-phase2-setup.sh"
echo ""
