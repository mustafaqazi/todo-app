#!/bin/bash

CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
REGION="ap-mumbai-1"
COMPARTMENT_ID="ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"
SUBNET_ID="ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"

echo "=== CHECKING EXISTING NODE POOLS ==="
NODE_POOL_COUNT=$(oci ce node-pool list --cluster-id "$CLUSTER_ID" --compartment-id "$COMPARTMENT_ID" --region "$REGION" 2>&1 | grep -c "id" || echo 0)
echo "Existing node pools: $NODE_POOL_COUNT"

echo ""
echo "=== CREATING NODE POOL ==="
oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --compartment-id "$COMPARTMENT_ID" \
  --name "worker-pool-1" \
  --kubernetes-version "v1.28.0" \
  --node-shape "VM.Standard.E4.Flex" \
  --node-shape-config "{\"ocpus\": \"2\", \"memoryInGBs\": \"16\"}" \
  --subnet-ids "[\"$SUBNET_ID\"]" \
  --quantity-per-subnet 3 \
  --region "$REGION" \
  2>&1 | grep -E "\"id\"|\"lifecycle-state\"|\"display-name\"|error|Error"

echo ""
echo "✅ Node pool creation request submitted (may take 10-15 minutes to be ready)"
