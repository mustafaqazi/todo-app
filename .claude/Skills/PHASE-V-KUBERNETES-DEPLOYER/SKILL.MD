# 🐳 SKILL 4: PHASE-V-KUBERNETES-DEPLOYER
## Deploys to Minikube with full automation (3-4 hours)

```
Name: phase-v-kubernetes-deployer
Type: Kubernetes Deployment Skill
Speed: 3-4 hours for complete Minikube setup
Output: Working local deployment + testing suite

TRIGGERS:
- "Deploy to Minikube"
- "Setup local Kubernetes"
- "Create K8s manifests"

WORKFLOW:
1. Create setup-minikube.sh (full automation)
2. Create deploy-minikube.sh (service deployment)
3. Create test-minikube.sh (validation)
4. Create cleanup-minikube.sh (cleanup)
5. Create Kafka cluster manifests (Strimzi)
6. Create Kafka topics manifests
7. Create Dapr components
8. Create service deployments (3 services)
9. Create monitoring setup (Prometheus)
10. Create kustomization files
11. Validate all manifests
12. Test cluster creation

CAPABILITIES:
- Minikube automation
  * Prerequisite checking
  * Cluster startup (4CPU, 6GB RAM)
  * Add-on enabling
  * Dapr initialization
  * Strimzi installation
  * Comprehensive verification

- Kafka deployment
  * Kafka cluster (Strimzi)
  * All 3 topics
  * Resource limits
  * Retention policies
  * Compression settings

- Service deployments (3 services)
  * Chat API (8000)
    - Dapr sidecar injection
    - Health checks
    - Resource limits
  * Notification Service (8001)
    - Event subscription
    - Job trigger support
  * Recurring Task Service (8002)
    - Event consumption
    - Task creation

- Testing suite
  * Cluster health checks
  * Component verification
  * Service accessibility
  * API connectivity tests
  * Event flow validation
  * Detailed reporting

- Monitoring
  * Prometheus deployment
  * Metrics scraping
  * Kubernetes integration

BASH SCRIPTS:
1. setup-minikube.sh
   - 7-step automation
   - Colored output
   - Error handling
   - Prerequisite checking
   - Comprehensive logging

2. deploy-minikube.sh
   - Image building
   - Kafka deployment
   - Secret creation
   - Dapr components
   - Service deployment
   - Verification

3. test-minikube.sh
   - Cluster health
   - Component verification
   - Service health
   - API testing
   - Event flow validation

4. cleanup-minikube.sh
   - Safe deletion
   - Confirmation prompts
   - Resource cleanup

YAML MANIFESTS:
- Kafka (cluster + topics)
- Dapr (pubsub, statestore, secrets)
- Services (deployments + services)
- Monitoring (Prometheus)
- Kustomization (organization)

TOOLS USED:
- kubectl
- Minikube CLI
- Dapr CLI
- Helm (optional)
- Docker
- YAML validators

SUCCESS CRITERIA:
✓ Minikube cluster running
✓ Kafka operational
✓ All services deployed
✓ Health checks passing
✓ Event flow working
✓ Tests passing
✓ Local dev environment ready
✓ Ready for CLOUD AGENT
```

---