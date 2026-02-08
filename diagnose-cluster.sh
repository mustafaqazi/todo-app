#!/bin/bash

CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
REGION="ap-mumbai-1"
COMPARTMENT_ID="ocid1.compartment.oc1..aaaaaaaartdzoe3jc7bjk5f52oz7yjf5cqzcrxgnwmelga372lnxpclg36jq"

export KUBECONFIG=~/.kube/config-oci

echo "=== OCI CLUSTER STATUS ==="
oci ce cluster get --cluster-id "$CLUSTER_ID" --region "$REGION" 2>&1 | grep -E "\"lifecycle-state\"|\"display-name\"" | head -3

echo ""
echo "=== NODE POOLS ==="
oci ce node-pool list --cluster-id "$CLUSTER_ID" --region "$REGION" --compartment-id "$COMPARTMENT_ID" 2>&1 | grep -E "\"display-name\"|\"lifecycle-state\"|\"node-shape\"" | head -10

echo ""
echo "=== KUBERNETES NODES (via kubectl) ==="
kubectl get nodes -o wide 2>&1

echo ""
echo "=== POD STATUS ==="
kubectl get pods -A --no-headers 2>&1 | tail -20

echo ""
echo "=== POD EVENTS (First Pending Pod) ==="
kubectl describe pod -A 2>&1 | grep -A 10 "Events:" | head -15

echo ""
echo "=== STORAGE CHECK ==="
kubectl get pvc -A 2>&1 | head -20

echo ""
echo "✅ Diagnostic check complete"
