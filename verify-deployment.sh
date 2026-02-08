#!/bin/bash

CLUSTER_ID="ocid1.cluster.oc1.ap-mumbai-1.aaaaaaaafsnwpqblwh7jgjt7x3ziouuhv45o6aqzgdfxmeeksciav3zyboxa"
REGION="ap-mumbai-1"

echo "=== REGENERATING KUBECONFIG ==="
oci ce cluster create-kubeconfig --cluster-id "$CLUSTER_ID" --file ~/.kube/config-oci --region "$REGION" 2>&1 | grep -v "Warning" | grep -v "recommendation"

echo ""
echo "✅ Kubeconfig regenerated"
echo ""

export KUBECONFIG=~/.kube/config-oci

echo "=== CLUSTER CONNECTIVITY CHECK ==="
kubectl cluster-info 2>&1 | head -5

echo ""
echo "=== NODES STATUS ==="
kubectl get nodes -o wide

echo ""
echo "=== NAMESPACES ==="
kubectl get ns

echo ""
echo "=== DEPLOYMENTS ==="
kubectl get deploy -A 2>/dev/null | head -30

echo ""
echo "=== POD STATUS SUMMARY ==="
echo "Running pods:"
kubectl get pods -A 2>/dev/null | grep "Running" | wc -l
echo ""
echo "Pending pods:"
kubectl get pods -A 2>/dev/null | grep "Pending" | wc -l
echo ""
echo "Failed pods:"
kubectl get pods -A 2>/dev/null | grep "Error\|Failed" | wc -l

echo ""
echo "=== SERVICES ==="
kubectl get svc -A 2>/dev/null | head -30

echo ""
echo "✅ Deployment verification complete"
