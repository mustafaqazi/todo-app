#!/bin/bash

CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
COMPARTMENT_ID="ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"
SUBNET_ID="ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"
REGION="ap-mumbai-1"

echo "════════════════════════════════════════════════════════════"
echo "  CREATING WORKER NODE POOL - CORRECTED"
echo "════════════════════════════════════════════════════════════"
echo ""

# Create node pool with proper parameters
oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --compartment-id "$COMPARTMENT_ID" \
  --name "worker-pool-1" \
  --kubernetes-version "v1.28.0" \
  --node-shape "VM.Standard.E4.Flex" \
  --node-shape-config '{"ocpus":"2","memoryInGBs":"16"}' \
  --subnet-ids "[\"$SUBNET_ID\"]" \
  --initial-node-label-keys "type" \
  --initial-node-label-values "worker" \
  --quantity-per-subnet 3 \
  --region "$REGION" \
  --node-metadata-details '{"user_data":""}' \
  --node-eviction-node-pool-settings '{"eviction_type":"REPLACE_UNHEALTHY"}' \
  --wait 2>&1 | tail -50

echo ""
echo "✅ Node pool creation submitted!"
echo ""
echo "Check status with:"
echo "  oci ce node-pool list --cluster-id $CLUSTER_ID --compartment-id $COMPARTMENT_ID --region $REGION"
echo ""
echo "Once nodes are ACTIVE (10-15 min), pods will automatically start."
