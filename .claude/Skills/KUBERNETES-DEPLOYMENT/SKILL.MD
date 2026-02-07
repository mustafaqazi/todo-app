# SKILL 4: KUBERNETES-DEPLOYMENT
## Generate K8s manifests for any service in 1 minute

```
NAME: kubernetes-deployment
DOMAIN: orchestration
DESCRIPTION: Ultra-fast Kubernetes deployment generation
COMPLEXITY: Intermediate
SPEED: ⚡⚡⚡⚡ (Complete deployment in 1 minute)

CAPABILITIES:
1. Generate deployment + service + ingress
2. Add health probes (liveness + readiness)
3. Setup resource limits
4. Configure autoscaling
5. Add Dapr annotations
6. Setup networking policies
7. RBAC configuration

TOOLS PROVIDED:
- Manifest generator
- Health probe builder
- Resource calculator
- Autoscaling configurator
- Network policy generator
- RBAC role builder

EXAMPLE USAGE:
Request: "kubernetes-deployment:generate chat-api 8000 500m 512Mi"
Response:
  ✓ deployment.yaml (with Dapr)
  ✓ service.yaml (LoadBalancer)
  ✓ networkpolicy.yaml
  ✓ servicemonitor.yaml (for Prometheus)
  ✓ hpa.yaml (autoscaling)

REQUEST FORMATS:
- kubernetes-deployment:generate [service] [port] [cpu] [memory]
- kubernetes-deployment:with-dapr [service]
- kubernetes-deployment:with-ingress [service] [hostname]
- kubernetes-deployment:network-policy [service]
- kubernetes-deployment:hpa [service] [min] [max] [cpu-target]

OUTPUT:
✓ Deployment YAML
✓ Service YAML
✓ Ingress YAML
✓ NetworkPolicy YAML
✓ HPA YAML
✓ ServiceMonitor YAML
```

---
