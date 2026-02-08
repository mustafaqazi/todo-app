#!/bin/bash

set -e

CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
COMPARTMENT_ID="ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"
SUBNET_ID="ocid1.subnet.oc1.ap-mumbai-1.aaaaaaaaepfuzlutu6pqyerosul4nji5xmuz4lteubataegwsevb6wp6kvjq"
REGION="ap-mumbai-1"

echo "════════════════════════════════════════════════════════════"
echo "  FINAL STEP: CREATE WORKER NODE POOL"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "Configuration:"
echo "  Cluster:      todo-app-prod"
echo "  Region:       $REGION"
echo "  Nodes:        3 x VM.Standard.E4.Flex (2 OCPU, 16GB each)"
echo "  Kubernetes:   v1.28.0"
echo ""

echo "Submitting node pool creation request..."
echo ""

NODEPOOL_RESULT=$(oci ce node-pool create \
  --cluster-id "$CLUSTER_ID" \
  --compartment-id "$COMPARTMENT_ID" \
  --name "worker-pool-1" \
  --kubernetes-version "v1.28.0" \
  --node-shape "VM.Standard.E4.Flex" \
  --node-shape-config '{"ocpus": "2", "memoryInGBs": "16"}' \
  --subnet-ids "[\"$SUBNET_ID\"]" \
  --quantity-per-subnet 3 \
  --region "$REGION" 2>&1)

if echo "$NODEPOOL_RESULT" | grep -q "\"id\""; then
  echo "✅ SUCCESS: Node pool creation request accepted!"
  echo ""
  echo "$NODEPOOL_RESULT" | grep -E "\"id\"|\"display-name\"|\"lifecycle-state\"" | head -5
  echo ""
  echo "════════════════════════════════════════════════════════════"
  echo "  PROVISIONING TIMELINE"
  echo "════════════════════════════════════════════════════════════"
  echo ""
  echo "⏱️  0-5 min:   Nodes provisioning"
  echo "⏱️  5-10 min:  Nodes joining cluster"
  echo "⏱️  10-15 min: Pods starting automatically"
  echo "✅ 15 min:    System fully operational"
  echo ""
  echo "════════════════════════════════════════════════════════════"
  echo "  MONITORING COMMANDS"
  echo "════════════════════════════════════════════════════════════"
  echo ""
  echo "Check node pool status:"
  echo "  oci ce node-pool list --cluster-id $CLUSTER_ID --compartment-id $COMPARTMENT_ID --region $REGION"
  echo ""
  echo "Check node status in Kubernetes:"
  echo "  export KUBECONFIG=~/.kube/config-oci"
  echo "  kubectl get nodes -o wide"
  echo ""
  echo "Check pod status:"
  echo "  kubectl get pods -A"
  echo ""
  echo "✅ PHASE 6 DEPLOYMENT COMPLETE"
  echo "🚀 TODO APP COMING ONLINE IN ~15 MINUTES"
  echo ""
else
  echo "❌ ERROR: Node pool creation failed"
  echo ""
  echo "$NODEPOOL_RESULT"
  exit 1
fi
