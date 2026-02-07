# ☁️ SKILL 5: PHASE-V-CLOUD-DEPLOYER
## Deploys to Oracle Cloud OCI (3-4 hours)

```
Name: phase-v-cloud-deployer
Type: Oracle Cloud Deployment Skill
Speed: 3-4 hours for production deployment
Output: Production system on OCI + CI/CD

TRIGGERS:
- "Deploy to Oracle Cloud"
- "Setup OCI infrastructure"
- "Create production deployment"
- "Setup CI/CD pipeline"

WORKFLOW:
1. Create OCI infrastructure setup script
2. Create OKE cluster setup script
3. Create OCI registry setup script
4. Create image build & push script
5. Create K8s manifests for OCI
6. Create GitHub Actions workflow
7. Create GitHub secrets setup script
8. Create monitoring setup
9. Create deployment guide
10. Verify all automation

CAPABILITIES:
- OCI Infrastructure
  * VCN creation
  * Internet Gateway setup
  * Security List configuration
  * Subnet creation
  * All automated with error handling

- OKE Cluster
  * Always Free tier optimization
  * Node pool creation
  * Kubeconfig setup
  * Dapr initialization
  * Resource optimization

- Container Registry
  * OCI Registry setup
  * Docker authentication
  * Image management
  * Security configuration

- CI/CD Pipeline (GitHub Actions)
  * Automatic build on git push
  * Docker image building
  * Push to OCI Registry
  * Kubernetes deployment
  * Health checks
  * Automatic rollout
  * Notification on success/failure

- Monitoring & Logging
  * Prometheus deployment
  * Metrics collection
  * Kubernetes integration
  * Alerting setup

BASH SCRIPTS:
1. setup-oci-infrastructure.sh
   - VCN, IGW, Security, Subnet
   - All automated
   - Idempotent (safe to run multiple times)
   - Error handling
   - Environment variable export

2. setup-oke-cluster.sh
   - OKE cluster creation
   - Node pool creation
   - Kubeconfig configuration
   - Dapr installation
   - Comprehensive verification

3. setup-oci-registry.sh
   - Registry namespace creation
   - Docker authentication
   - Token management
   - Config export

4. build-and-push-images.sh
   - Docker image building
   - Registry push automation
   - Multiple services
   - Error handling

5. setup-github-secrets.sh
   - Interactive secret configuration
   - All required secrets
   - GitHub CLI integration

KUBERNETES MANIFESTS:
- OCI-specific deployments
- Ingress with TLS
- Load balancer configuration
- Persistent volumes
- Network policies
- RBAC configuration

GITHUB ACTIONS WORKFLOW:
- Trigger on git push
- Build Docker images
- Push to OCI Registry
- Deploy to OKE
- Health checks
- Rollout verification
- Notifications

TOOLS USED:
- OCI CLI
- kubectl
- Docker
- GitHub CLI
- Helm (optional)
- YAML validators

SUCCESS CRITERIA:
✓ OCI infrastructure ready
✓ OKE cluster operational
✓ Container registry configured
✓ CI/CD pipeline working
✓ GitHub Actions triggered
✓ Images pushed automatically
✓ Services deployed automatically
✓ Monitoring operational
✓ Production ready
✓ Cost optimized (Always Free)
```

---