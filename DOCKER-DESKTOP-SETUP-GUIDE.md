# Docker Desktop Setup Guide for Phase 3

## Overview

Docker Desktop was installed via winget but requires manual completion of setup to use the `docker` CLI. This guide walks through the complete setup process.

---

## Step 1: Locate Docker Installer

The Docker Desktop installer was downloaded during the winget installation. Find it:

### Option A: Automatic Installer (Recommended)

Docker Desktop usually installs to one of these locations:
```
C:\Program Files\Docker\Docker\Docker.exe
C:\Program Files\Docker\Docker Desktop.exe
C:\Users\<YourUsername>\AppData\Local\Programs\Docker\Docker\Docker.exe
```

### Option B: Download Fresh Installer

Visit https://www.docker.com/products/docker-desktop and download the latest installer.

---

## Step 2: Run the Installer

**Note:** You'll need **Administrator privileges** for this step.

### Windows 11 (Current System)

1. Open **File Explorer** and navigate to `C:\Program Files\Docker\`
2. Right-click **Docker Desktop.exe** → **Run as administrator**
3. If prompted by User Account Control, click **Yes**
4. The Docker Desktop installer will launch

### Alternative: PowerShell Method

Open PowerShell **as Administrator** and run:

```powershell
Start-Process -FilePath "C:\Program Files\Docker\Docker\Docker.exe" -Verb RunAs
```

---

## Step 3: Complete Installation Wizard

Follow these steps in the Docker Desktop installer:

1. **Welcome Screen** - Click "Install"
2. **Configuration** - Keep defaults:
   - ✅ WSL 2 backend (Recommended)
   - ✅ Add Docker to PATH
   - ✅ Create desktop shortcut
3. **Installation Progress** - Wait for completion (5-10 minutes)
4. **Restart** - Computer restart may be required

---

## Step 4: Post-Installation Configuration

After installation completes, Docker may need to finish setup:

### Check Docker Version

Open a **new Command Prompt or PowerShell** and run:

```bash
docker --version
# Expected output: Docker version 24.x.x or higher
```

### Start Docker Service

If Docker isn't running, start it:

**Option A: Auto-start on boot**
- Docker Desktop → Settings → General → ✅ "Start Docker Desktop when you log in"

**Option B: Manual start**
- Search for "Docker Desktop" in Windows Start menu
- Click to launch Docker Desktop
- Wait for it to finish initializing (30-60 seconds)

---

## Step 5: Verify Docker is Working

Run this test to confirm Docker is fully operational:

```bash
docker run hello-world
# Should output: "Hello from Docker!"
```

---

## Step 6: Configure for Minikube

Once Docker is working, verify Minikube can use it:

```bash
# Delete old Minikube cluster (if any)
minikube delete

# Verify docker driver is available
minikube config set memory 8192
minikube config set cpus 4

# Test starting Minikube with Docker
minikube start --driver=docker
```

---

## Step 7: Run Phase 3 Deployment

Once Docker is fully configured and Minikube starts successfully, execute the Phase 3 deployment:

### Option A: Automated Deployment Script

```bash
cd E:\GH-Q4\Hackathon2\todo-app-Phase5
bash PHASE3-DEPLOYMENT-AUTOMATION.sh
```

This will:
- ✅ Verify all prerequisites
- ✅ Start Minikube cluster
- ✅ Install Dapr and Strimzi
- ✅ Deploy PostgreSQL and Kafka
- ✅ Build and deploy microservices
- ✅ Run integration tests
- ✅ Report success/failures

**Expected Duration:** ~15 minutes

### Option B: Manual Step-by-Step Deployment

Follow `PHASE_3_QUICK_DEPLOYMENT_GUIDE.md` for manual commands.

---

## Troubleshooting

### "Docker is not in PATH"

After installing Docker Desktop, the PATH may not be updated. Try:

1. **Close and reopen** your terminal/PowerShell
2. **Restart your computer** (PATH changes sometimes require this)
3. **Verify installation path**: `where docker` or `Get-Command docker`

### "Docker daemon is not running"

Docker Desktop runs as a service. To fix:

```bash
# Check if Docker is running
docker ps

# If not, start Docker Desktop from Start menu
# Or restart the Docker service:
docker system info
```

### "Minikube fails to start with Docker driver"

```bash
# Delete the old cluster first
minikube delete

# Try starting with verbose output
minikube start --driver=docker -v 10

# If Docker driver fails, try default:
minikube start
```

### "Permission Denied on Docker commands"

Add your user to the docker group:

```powershell
# PowerShell as Administrator
net localgroup docker-users "$env:username" /add
```

Then restart your computer.

---

## Next Steps After Docker Setup

1. **Verify Docker is working**:
   ```bash
   docker --version
   docker run hello-world
   ```

2. **Delete old Minikube cluster**:
   ```bash
   minikube delete
   ```

3. **Run Phase 3 Deployment**:
   ```bash
   bash PHASE3-DEPLOYMENT-AUTOMATION.sh
   ```

4. **Monitor deployment**:
   ```bash
   # In another terminal, watch pod status
   kubectl get pods -n todo-app -w
   ```

---

## Expected Output After Successful Setup

```
[SUCCESS] All prerequisites met!
[INFO] Starting Minikube Cluster...
[SUCCESS] Minikube cluster is ready!
[INFO] Installing Infrastructure...
[SUCCESS] Infrastructure installation complete!
[INFO] Deploying Infrastructure...
[SUCCESS] Infrastructure deployment complete!
[INFO] Building and Deploying Applications...
[SUCCESS] Applications deployment complete!
[INFO] Verifying Deployment...
[SUCCESS] Deployment verification complete!
[SUCCESS] All tests passed!
[SUCCESS] Phase 3 Deployment Complete!
```

---

## Getting Help

If you encounter issues:

1. Check Docker Desktop is running: `docker ps`
2. Check Minikube status: `minikube status`
3. View Minikube logs: `minikube logs -f`
4. Check Pod logs: `kubectl logs -f <pod-name> -n todo-app`
5. Describe Pod: `kubectl describe pod <pod-name> -n todo-app`

---

## Next Phase

Once Phase 3 is complete:
- ✅ Kubernetes cluster running locally
- ✅ All microservices deployed
- ✅ 307+ integration tests passing
- ✅ Ready for Phase 4 (Optional: OCI Cloud Deployment)

See `PHASE_3_KUBERNETES_DEPLOYMENT_REPORT.md` for complete details.
