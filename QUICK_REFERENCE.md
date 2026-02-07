# Phase V Kubernetes Deployment - Quick Reference

**Print this page for quick access to deployment commands**

---

## Start Here

1. **Read**: [KUBERNETES_DEPLOYMENT_GUIDE.md](./KUBERNETES_DEPLOYMENT_GUIDE.md)
2. **Start**: Minikube Quick Start section below
3. **Check**: [KUBERNETES_MANIFESTS_INDEX.md](./KUBERNETES_MANIFESTS_INDEX.md) for file reference

---

## Minikube Deployment (45 minutes)

### Step 1: Validate Manifests (2 min)

```bash
cd /path/to/todo-app-Phase5
./scripts/validate-manifests.sh
# Output: ✓ All manifests passed validation!
```

### Step 2: Setup Cluster (30 min)

```bash
./scripts/setup-minikube.sh
# Outputs progress for:
# - Minikube startup
# - Dapr installation
# - Strimzi Kafka operator
# - Namespace creation
# - Kafka cluster deployment
```

### Step 3: Deploy Services (5 min)

```bash
./scripts/deploy-minikube.sh
# Builds images and deploys all services
# Wait for: ✓ All services deployed successfully!
```

### Step 4: Verify Deployment (2 min)

```bash
./scripts/verify-deployment.sh
# Or with details:
./scripts/verify-deployment.sh --detailed
# Output: ✓ All verification checks passed!
```

### Step 5: Test Integration (5 min)

```bash
./scripts/test-minikube.sh
# Runs pytest suite and connectivity tests
# Output: ✓ All tests passed!
```

---

## Access Services

### Port Forward to Minikube Services

```bash
# Terminal 1: Chat API
kubectl port-forward svc/chat-api 8000:8000 -n todo-app

# Terminal 2: Notification Service
kubectl port-forward svc/notification-service 8001:8001 -n todo-app

# Terminal 3: Database
kubectl port-forward svc/postgres 5432:5432 -n todo-app

# Terminal 4: Dapr Dashboard (optional)
kubectl port-forward svc/dapr-dashboard 8080:8080 -n dapr-system
```

### Test API Health

```bash
curl http://localhost:8000/health
# Response: {"status":"ok"}

curl http://localhost:8001/health
# Response: {"status":"ok"}

curl http://localhost:8002/health
# Response: {"status":"ok"}
```

---

## Check Service Status

### Pod Status

```bash
# All pods in todo-app namespace
kubectl get pods -n todo-app -o wide

# All pods with resource usage
kubectl top pods -n todo-app

# Detailed pod information
kubectl describe pod <POD_NAME> -n todo-app
```

### Deployment Status

```bash
# Deployment status
kubectl get deployments -n todo-app -o wide

# Rollout status
kubectl rollout status deployment/chat-api -n todo-app

# Deployment history
kubectl rollout history deployment/chat-api -n todo-app
```

### Service Status

```bash
# All services
kubectl get svc -n todo-app -o wide

# Service endpoints
kubectl get endpoints <SERVICE_NAME> -n todo-app
```

---

## View Logs

### Application Logs

```bash
# Chat API logs (all replicas)
kubectl logs -f deployment/chat-api -n todo-app -c chat-api

# Last 50 lines
kubectl logs deployment/chat-api -n todo-app -c chat-api --tail=50

# With timestamps
kubectl logs -f deployment/chat-api -n todo-app -c chat-api --timestamps=true
```

### Dapr Sidecar Logs

```bash
# Dapr sidecar logs
kubectl logs -f <POD_NAME> -n todo-app -c daprd

# Example:
kubectl logs -f pod/chat-api-xyz -n todo-app -c daprd
```

### Database Logs

```bash
kubectl logs -f deployment/postgres -n todo-app
```

### Kafka Logs

```bash
# Kafka broker logs
kubectl logs -f pod/kafka-0 -n kafka

# Zookeeper logs
kubectl logs -f pod/kafka-zookeeper-0 -n kafka
```

---

## Kubernetes Basics

### View Resources

```bash
# All resources in namespace
kubectl get all -n todo-app

# With more details
kubectl get all -n todo-app -o wide

# Specific resource type
kubectl get deployments -n todo-app
kubectl get pods -n todo-app
kubectl get services -n todo-app
kubectl get configmaps -n todo-app
kubectl get secrets -n todo-app
```

### Get Resource YAML

```bash
# Export deployment YAML
kubectl get deployment chat-api -n todo-app -o yaml

# Export pod YAML
kubectl get pod <POD_NAME> -n todo-app -o yaml

# Export all resources
kubectl get all -n todo-app -o yaml
```

### Edit Resources

```bash
# Edit deployment
kubectl edit deployment chat-api -n todo-app

# Edit configmap
kubectl edit configmap app-config -n todo-app

# Edit secret
kubectl edit secret app-secrets -n todo-app
```

---

## Troubleshooting

### Pod Won't Start?

```bash
# 1. Check pod status
kubectl get pod <POD_NAME> -n todo-app

# 2. Describe pod for events
kubectl describe pod <POD_NAME> -n todo-app

# 3. Check logs
kubectl logs <POD_NAME> -n todo-app
kubectl logs <POD_NAME> -n todo-app --previous  # If crashed
```

### Service Not Reachable?

```bash
# 1. Check service exists
kubectl get svc <SERVICE_NAME> -n todo-app

# 2. Check endpoints
kubectl get endpoints <SERVICE_NAME> -n todo-app

# 3. Test from pod
kubectl run -it --rm debug --image=busybox --restart=Never -- sh
nc -zv <SERVICE_NAME>.todo-app.svc.cluster.local 8000
```

### Database Connection Failed?

```bash
# 1. Check PostgreSQL pod
kubectl get pod -l app=postgres -n todo-app

# 2. Test connection from app pod
kubectl exec -it <APP_POD> -n todo-app -c chat-api -- sh
nc -zv postgres.todo-app.svc.cluster.local 5432

# 3. Check database logs
kubectl logs -f deployment/postgres -n todo-app
```

### Network Policy Blocking?

```bash
# 1. Check policies
kubectl get networkpolicy -n todo-app

# 2. View policy rules
kubectl describe networkpolicy <POLICY_NAME> -n todo-app

# 3. Test with nslookup/nc from pod
kubectl exec -it <POD> -n todo-app -- sh
nslookup notification-service.todo-app.svc.cluster.local
nc -zv notification-service.todo-app.svc.cluster.local 8001
```

---

## Common Commands Cheat Sheet

```bash
# Validate manifests
./scripts/validate-manifests.sh

# Deploy/update resources
kubectl apply -f k8s/manifests/

# Delete resources
kubectl delete -f k8s/manifests/

# Restart deployment
kubectl rollout restart deployment/chat-api -n todo-app

# Scale deployment
kubectl scale deployment chat-api --replicas=3 -n todo-app

# Create secret
kubectl create secret generic app-secrets -n todo-app \
  --from-literal=JWT_SECRET="value" \
  --from-literal=DATABASE_PASSWORD="password"

# Update secret
kubectl patch secret app-secrets -n todo-app -p \
  '{"data":{"JWT_SECRET":"'"$(echo -n "newvalue" | base64)"'"}}'

# Port forward
kubectl port-forward svc/chat-api 8000:8000 -n todo-app

# Execute command in pod
kubectl exec -it <POD> -n todo-app -- /bin/sh

# Get pod IP
kubectl get pod <POD> -n todo-app -o jsonpath='{.status.podIP}'

# Get service IP
kubectl get svc <SERVICE> -n todo-app -o jsonpath='{.spec.clusterIP}'

# Watch resources
kubectl get pods -n todo-app -w

# Get resource usage
kubectl top nodes
kubectl top pods -n todo-app

# Check events
kubectl get events -n todo-app --sort-by='.lastTimestamp'
```

---

## File Locations

| What | Where |
|------|-------|
| Manifests | `k8s/manifests/` |
| Dapr Components | `k8s/dapr/components.yaml` |
| Kafka Config | `k8s/kafka/` |
| Scripts | `scripts/` |
| Full Guide | `KUBERNETES_DEPLOYMENT_GUIDE.md` |
| Index | `KUBERNETES_MANIFESTS_INDEX.md` |
| Summary | `PHASE_V_K8S_DEPLOYMENT_SUMMARY.md` |
| OCI Guide | `k8s/OCI_DEPLOYMENT_GUIDE.md` |

---

## Namespace Overview

```
todo-app          - Application services, PostgreSQL, Dapr config
kafka             - Kafka cluster, topics, Strimzi operator
dapr-system       - Dapr runtime (sentry, placement, operator)
monitoring        - Optional: Prometheus, Grafana
kube-system       - Kubernetes system components
```

---

## Resource Requirements

**Minikube**:
- 4 CPU (minimum)
- 6GB RAM (minimum)
- 50GB disk

**Production (OCI)**:
- 3+ nodes (4 CPU each)
- Managed PostgreSQL (Neon)
- Load balancer (optional)

---

## Important Files

| File | Purpose | Path |
|------|---------|------|
| configmap.yaml | Environment variables | `k8s/manifests/` |
| secrets.yaml | API keys & passwords (template) | `k8s/manifests/` |
| *-deployment.yaml | Service deployments | `k8s/manifests/` |
| *-service.yaml | Service exposure | `k8s/manifests/` |
| components.yaml | Dapr configuration | `k8s/dapr/` |
| kafka-cluster.yaml | Kafka broker setup | `k8s/kafka/` |
| kafka-topics.yaml | Topic definitions | `k8s/kafka/` |

---

## Cleanup

### Delete All Resources (Keep Cluster)

```bash
./scripts/cleanup-minikube.sh
# Or manually:
kubectl delete ns todo-app kafka
```

### Stop Minikube

```bash
minikube stop
# Or delete completely:
minikube delete
```

---

## Support Resources

- **Guide**: KUBERNETES_DEPLOYMENT_GUIDE.md (15 pages)
- **Index**: KUBERNETES_MANIFESTS_INDEX.md
- **Summary**: PHASE_V_K8S_DEPLOYMENT_SUMMARY.md
- **OCI**: k8s/OCI_DEPLOYMENT_GUIDE.md

---

## Quick Status Check

```bash
# Everything
./scripts/verify-deployment.sh

# Detailed
./scripts/verify-deployment.sh --detailed

# Manual checks
kubectl get pods -n todo-app
kubectl get svc -n todo-app
kubectl get pods -n kafka
kubectl get pods -n dapr-system
```

---

**Last Updated**: 2026-02-06
**Version**: 1.0.0 (Phase V)
**Kubernetes**: 1.28+
