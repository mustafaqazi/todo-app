# PART D: GitHub Actions CI/CD Pipeline Setup

**Duration**: 20 minutes
**Complexity**: Intermediate
**Prerequisites**: OKE cluster deployed, images built locally

---

## OVERVIEW

This guide sets up automated CI/CD using GitHub Actions to:

1. Build Docker images on every push to main
2. Push images to OCI Container Registry (OCIR)
3. Deploy to OKE cluster automatically
4. Run health checks and verification
5. Notify on success/failure

**Cost**: FREE (GitHub Actions included in free tier)

---

## PREREQUISITES

Before starting, ensure you have:

1. GitHub repository with todo-app code
2. OKE cluster deployed and operational
3. OCI Container Registry (OCIR) created
4. kubeconfig base64-encoded
5. OCIR auth token created

---

## STEP 1: PREPARE SECRETS (5 minutes)

### 1.1 Gather Required Information

You'll need the following values:

```bash
# OCI Configuration
OCI_TENANCY_ID="ocid1.tenancy.oc1..."
OCI_USER_ID="ocid1.user.oc1..."
OCI_FINGERPRINT="xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx"
OCI_REGION="us-phoenix-1"

# OCIR Configuration
OCIR_NAMESPACE="mynamespace"
OCIR_USERNAME="mynamespace/username@example.com"
OCIR_AUTH_TOKEN="your-auth-token"

# Kubeconfig (base64-encoded)
KUBECONFIG_BASE64=$(base64 -w 0 ~/.kube/config)
```

### 1.2 Get OCI Configuration

```bash
# Get tenancy ID
echo $OCI_TENANCY_ID

# Get your user ID
oci iam user list --query 'data[0].id' --raw-output

# Get fingerprint from your API key
oci setup config  # Will show current configuration
```

### 1.3 Create OCIR Auth Token

```bash
# Generate auth token
oci iam auth-token create --user-id <USER_ID>

# You'll get:
# Token: <long-token-string>
# Save this securely!
```

### 1.4 Get kubeconfig Base64

```bash
# Encode kubeconfig
base64 -w 0 ~/.kube/config > /tmp/kubeconfig.b64
cat /tmp/kubeconfig.b64  # Copy this entire output
```

---

## STEP 2: ADD GITHUB SECRETS (10 minutes)

### 2.1 Navigate to GitHub Settings

1. Go to your GitHub repository
2. Click **Settings** (top menu)
3. Click **Secrets and variables** > **Actions** (left sidebar)
4. Click **New repository secret** button

### 2.2 Add OCI Secrets

Add the following secrets:

**1. OCI_TENANCY_ID**
- Value: Your OCI tenancy ID
- Example: `ocid1.tenancy.oc1.phx...`

**2. OCI_USER_ID**
- Value: Your OCI user ID
- Example: `ocid1.user.oc1.phx...`

**3. OCI_FINGERPRINT**
- Value: Your API key fingerprint
- Example: `12:34:56:78:90:ab:cd:ef:12:34:56:78:90:ab:cd:ef`

**4. OCI_REGION**
- Value: Your region code
- Example: `us-phoenix-1`

**5. OCI_PRIVATE_KEY**
- Value: Your OCI private key (complete PEM format)
- Include BEGIN/END lines

### 2.3 Add OCIR Secrets

**6. OCIR_NAMESPACE**
- Value: Your OCIR namespace
- Example: `mynamespace`

**7. OCIR_USERNAME**
- Value: Username for OCIR login
- Format: `<namespace>/<username>`
- Example: `mynamespace/user@example.com`

**8. OCIR_AUTH_TOKEN**
- Value: Auth token generated in Step 1.3
- This is your registry password

### 2.4 Add Kubernetes Secrets

**9. OKE_KUBECONFIG**
- Value: Base64-encoded kubeconfig from Step 1.4
- This is the entire base64 string (with no line breaks)

---

## STEP 3: VERIFY WORKFLOW FILE (5 minutes)

### 3.1 Check Workflow File Location

The workflow file should be at:

```
.github/workflows/deploy-oke.yaml
```

### 3.2 Review Workflow Configuration

The workflow:

1. **Triggers**: On push to main or manual dispatch
2. **Builds**: Docker images for 3 services
3. **Pushes**: Images to OCIR with tags
4. **Deploys**: Updates deployments with new image tags
5. **Validates**: Waits for rollout completion
6. **Health checks**: Verifies pods are running

### 3.3 Key Workflow Sections

```yaml
# 1. Build and push images
- name: Build and push Chat API
  uses: docker/build-push-action@v5
  with:
    context: .
    file: ./backend/Dockerfile
    push: true
    tags: |
      phx.ocir.io/NAMESPACE/chat-api:latest
      phx.ocir.io/NAMESPACE/chat-api:SHORT_SHA

# 2. Deploy to OKE
- name: Update Chat API deployment
  run: |
    kubectl set image deployment/chat-api \
      chat-api=phx.ocir.io/NAMESPACE/chat-api:VERSION

# 3. Wait for rollout
- name: Wait for Chat API rollout
  run: |
    kubectl rollout status deployment/chat-api \
      -n default \
      --timeout=5m

# 4. Health check
- name: Check Chat API health
  run: |
    kubectl get pods -l app=chat-api
```

---

## STEP 4: TEST CI/CD PIPELINE (Manual Trigger)

### 4.1 Manually Trigger Workflow

Instead of pushing code, you can test the workflow manually:

1. Go to **Actions** tab in GitHub
2. Select **Deploy to OKE** workflow
3. Click **Run workflow**
4. Select branch: **main**
5. Click **Run workflow** button

### 4.2 Monitor Workflow Execution

1. The workflow should start within seconds
2. Click the running workflow to view logs
3. Each step shows real-time output

### 4.3 Expected Steps

```
✓ Checkout repository (5s)
✓ Set up Docker Buildx (10s)
✓ Generate image tags (2s)
✓ Login to OCIR (5s)
✓ Build and push Chat API (60-90s)
✓ Build and push Notification Service (60-90s)
✓ Build and push Recurring Task Service (60-90s)
✓ Setup kubectl (5s)
✓ Verify images in registry (5s)
✓ Update Chat API deployment (10s)
✓ Wait for Chat API rollout (30-60s)
✓ Update Notification Service deployment (10s)
✓ Wait for Notification Service rollout (30-60s)
✓ Update Recurring Task Service deployment (10s)
✓ Wait for Recurring Task Service rollout (30-60s)
✓ Health checks (30s)
✓ Deployment verification (10s)
✓ Success notification
```

**Total Time**: 10-15 minutes

### 4.4 Check Deployment Result

After workflow completes:

```bash
# Check deployment status
kubectl get deployments -n default

# Check pods
kubectl get pods -n default

# Check rollout history
kubectl rollout history deployment/chat-api -n default

# View recent deployments
kubectl describe deployment chat-api -n default
```

---

## STEP 5: CONFIGURE FOR AUTOMATIC DEPLOYMENT (5 minutes)

### 5.1 Push Code to Trigger Deployment

Once you've successfully tested manual workflow:

```bash
# Make a small change (e.g., update a comment)
echo "# Updated $(date)" >> backend/README.md

# Commit and push
git add .
git commit -m "trigger: test auto-deployment"
git push origin main
```

### 5.2 Monitor Automatic Deployment

1. Go to **Actions** tab
2. The **Deploy to OKE** workflow should start automatically
3. Follow the same steps as manual trigger
4. Verify deployment succeeds

---

## STEP 6: ADVANCED CONFIGURATION (Optional)

### 6.1 Add Slack Notifications

To get Slack notifications on deployment success/failure:

**1. Get Slack Webhook URL**
- Go to your Slack workspace
- Create incoming webhook: https://api.slack.com/messaging/webhooks
- Copy webhook URL

**2. Add Secret**
- Add GitHub secret: `SLACK_WEBHOOK_URL`
- Value: Your webhook URL

**3. Update Workflow**

Add to `.github/workflows/deploy-oke.yaml`:

```yaml
# On success
- name: Slack notification on success
  if: success()
  uses: slackapi/slack-github-action@v1.24.0
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK_URL }}
    payload: |
      {
        "text": "Deployment to OKE successful!",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "*OKE Deployment Successful* :rocket:\nCommit: ${{ github.sha }}\nAuthor: ${{ github.actor }}"
            }
          }
        ]
      }

# On failure
- name: Slack notification on failure
  if: failure()
  uses: slackapi/slack-github-action@v1.24.0
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK_URL }}
    payload: |
      {
        "text": "Deployment to OKE failed!",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "*OKE Deployment Failed* :x:\nCommit: ${{ github.sha }}\nAuthor: ${{ github.actor }}\nCheck logs: ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"
            }
          }
        ]
      }
```

### 6.2 Add Docker Build Cache

The workflow uses GitHub Actions cache for Docker builds. This speeds up subsequent builds significantly.

To clear cache if needed:

1. Go to **Actions** > **Caches**
2. Find cache entries for your repo
3. Click delete icon

### 6.3 Add Status Badge

Add deployment status badge to README.md:

```markdown
[![Deploy to OKE](https://github.com/YOUR_USER/YOUR_REPO/actions/workflows/deploy-oke.yaml/badge.svg)](https://github.com/YOUR_USER/YOUR_REPO/actions)
```

---

## TROUBLESHOOTING

### Issue: Build takes too long

**Symptom**: Docker build step takes 30+ minutes

**Solution**:
- First build without cache is slow (normal)
- Subsequent builds use cache and are faster (2-5 minutes)
- Check GitHub Actions logs for layer caching info

### Issue: Images not pushed to OCIR

**Symptom**: Build succeeds but images not in OCIR

**Solution**:
```bash
# Check OCIR credentials
echo -n "NAMESPACE/USERNAME:TOKEN" | base64

# Verify secrets are set correctly in GitHub
# Check workflow logs for authentication errors
```

### Issue: Deployment fails with "ImagePullBackOff"

**Symptom**: Pods stuck in ImagePullBackOff state

**Solution**:
```bash
# Check if registry secret exists
kubectl get secrets -n default | grep ocir

# Check pod events
kubectl describe pod <pod-name> -n default

# Verify kubeconfig is valid
kubectl config view
```

### Issue: Workflow timeout during rollout

**Symptom**: Workflow fails waiting for rollout (>5 minutes)

**Solution**:
```bash
# Check pod status manually
kubectl get pods -n default

# Check events
kubectl get events -n default

# Check pod logs
kubectl logs <pod-name> -n default

# Increase timeout in workflow if slow cluster
```

### Issue: "Insufficient compute resources"

**Symptom**: Nodes not ready, pods pending

**Solution**:
```bash
# Check node resources
kubectl describe nodes

# Check requests/limits in deployments
kubectl get deployment -n default -o yaml

# Reduce resource requests in deployment specs
```

---

## MONITORING DEPLOYMENTS

### 4.1 View Deployment History

```bash
# List all rollouts
kubectl rollout history deployment/chat-api -n default

# View specific rollout
kubectl rollout history deployment/chat-api -n default --revision=2

# Rollback if needed
kubectl rollout undo deployment/chat-api -n default
```

### 4.2 Monitor Real-Time Deployment

```bash
# Watch pod creation
kubectl get pods -n default --watch

# Stream logs from pod
kubectl logs -f deployment/chat-api -n default

# Get recent events
kubectl get events -n default --sort-by='.lastTimestamp'
```

### 4.3 Check Image Versions

```bash
# See deployed images
kubectl get deployments -n default -o custom-columns=\
NAME:.metadata.name,\
IMAGE:.spec.template.spec.containers[0].image

# See image pull policy
kubectl get pod <name> -n default -o jsonpath='{.spec.containers[0].imagePullPolicy}'
```

---

## BEST PRACTICES

### 1. Always Use Tags

Don't rely on `latest` tag alone. Include commit SHA:

```yaml
tags: |
  phx.ocir.io/namespace/app:latest
  phx.ocir.io/namespace/app:${{ github.sha }}
```

### 2. Implement Health Checks

The workflow includes health checks. Don't skip them:

```yaml
- name: Health check
  run: kubectl get pods -l app=chat-api -n default
```

### 3. Monitor Deployment Time

Track how long deployments take:

```bash
# Check deployment timestamp
kubectl get deployment chat-api -n default -o jsonpath='{.metadata.creationTimestamp}'
```

### 4. Use Private Registry

Ensure OCIR is private and requires authentication:

```bash
# Verify registry is private
oci artifacts repository get-resource-count --repository-id <repo-id>
```

### 5. Rotate Auth Tokens

Rotate OCIR auth tokens regularly:

```bash
# Generate new token
oci iam auth-token create --user-id <USER_ID>

# Update GitHub secret
# Delete old token
oci iam auth-token delete --auth-token-id <TOKEN_ID>
```

---

## VALIDATION CHECKLIST

- [ ] All 9 GitHub secrets configured
- [ ] Workflow file exists at `.github/workflows/deploy-oke.yaml`
- [ ] Manual workflow trigger succeeds
- [ ] All 3 services deploy successfully
- [ ] Pods reach Running state
- [ ] Health checks pass
- [ ] Images appear in OCIR
- [ ] kubectl commands work
- [ ] Automatic deployment on push works
- [ ] Rollout status verified for all services

---

## COST ANALYSIS

### GitHub Actions (Free Tier)

- **Monthly allowance**: 2,000 minutes
- **Build time per deployment**: 10-15 minutes
- **Deployments per month**: 100+ (free)
- **Cost**: FREE

### When to Upgrade

- If deploying 10+ times daily
- If using large runners
- When exceeding 2,000 monthly minutes

---

## NEXT STEPS

1. **Part E**: Set up monitoring and logging
   - Read: `PART-E-MONITORING-GUIDE.md`
   - Time: 20 minutes

2. **Monitor Deployments**: Watch workflow executions
   - Go to Actions tab regularly
   - Review logs for any warnings

3. **Optimize Builds**: Reduce build time
   - Use Docker layer caching
   - Optimize Dockerfile multi-stage builds
   - Consider using smaller base images

4. **Add More Automation**: Extend workflow
   - Add automated tests
   - Add security scanning
   - Add performance checks

---

## REFERENCES

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Docker Build Action](https://github.com/docker/build-push-action)
- [Kubernetes Deployment Updates](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#updating-a-deployment)
- [OCI Container Registry](https://docs.oracle.com/en-us/iaas/Content/Registry/Concepts/registryoverview.htm)

---

**Guide Version**: 1.0
**Last Updated**: 2026-02-07
**Status**: Complete
**Estimated Time**: 20 minutes
