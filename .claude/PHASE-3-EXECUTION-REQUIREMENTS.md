# 🔧 PHASE 3 EXECUTION REQUIREMENTS & SETUP GUIDE

**Date**: 2026-02-07
**Status**: All code ready, infrastructure requirements documented
**Action Required**: Install missing tools

---

## CURRENT TOOL STATUS

| Tool | Status | Location | Action Required |
|------|--------|----------|-----------------|
| **kubectl** | ✅ INSTALLED | `/c/Users/Mustafa Qazi/AppData/Local/Microsoft/WinGet/Links/kubectl` | None |
| **dapr** | ✅ INSTALLED | `/c/dapr/dapr` | None |
| **Docker** | ❌ NOT INSTALLED | - | **INSTALL REQUIRED** |
| **Minikube** | ❌ NOT INSTALLED | - | **INSTALL REQUIRED** |
| **Kubernetes Cluster** | ❌ NOT RUNNING | - | **START REQUIRED** |

---

## WHAT'S NEEDED TO EXECUTE PHASE 3

### 1. Install Docker Desktop (Required)

**Windows Installation**:

**Option A: Docker Desktop (Recommended)**
```powershell
# Using WinGet (if available)
winget install Docker.DockerDesktop

# Or download from: https://www.docker.com/products/docker-desktop
# System Requirements:
# - Windows 11 (recommended) or Windows 10 Pro/Enterprise
# - 4GB RAM minimum (8GB recommended)
# - Virtualization enabled (Hyper-V or WSL2)
```

**Option B: Docker via WSL2 (Alternative)**
```powershell
# Enable WSL2 and install Docker inside WSL2
wsl --install
# Then install Docker on WSL2 instance
```

**Verify Installation**:
```powershell
docker --version
docker run hello-world
```

### 2. Install Minikube (Required)

**Windows Installation**:

```powershell
# Using WinGet
winget install Kubernetes.minikube

# Or download from: https://minikube.sigs.k8s.io/docs/start/

# Or using Chocolatey
choco install minikube

# Or manually download from:
# https://github.com/kubernetes/minikube/releases
```

**Verify Installation**:
```powershell
minikube version
```

### 3. Enable Virtualization (Windows)

**Check if Virtualization is Enabled**:
```powershell
# Run PowerShell as Administrator
Get-ComputerInfo | Select-Object -Property SystemSkuNumber, HyperVRequirementVirtualizationFirmwareEnabled
```

**If Virtualization is Disabled**:
1. Restart Windows
2. Enter BIOS/UEFI (usually F2, F10, or Del during boot)
3. Find "Virtualization" or "VT-x" or "AMD-V" option
4. Enable it
5. Save and restart

---

## PHASE 3 EXECUTION PROCEDURE

### Step-by-Step Execution

**Prerequisites Check** (5 minutes):
```powershell
# Verify all tools installed
docker --version
minikube version
kubectl version --client
dapr --version
```

**Start Minikube** (5-10 minutes):
```powershell
# Start with 4 CPUs and 4GB memory
minikube start --cpus=4 --memory=4096

# Verify cluster is running
minikube status
kubectl cluster-info
```

**Install Dapr on Minikube** (5 minutes):
```powershell
# Initialize Dapr on Kubernetes
dapr init --kubernetes

# Verify Dapr is running
dapr status -k
kubectl get pods -n dapr-system
```

**Create Namespace** (2 minutes):
```powershell
# Create phase-v namespace
kubectl create namespace phase-v
kubectl config set-context --current --namespace=phase-v
```

**Deploy PostgreSQL** (5-10 minutes):
```powershell
# Apply PostgreSQL manifest
kubectl apply -f k8s/manifests/postgresql-deployment.yaml

# Wait for PostgreSQL to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n phase-v --timeout=300s
```

**Deploy Kafka** (10-15 minutes):
```powershell
# Install Strimzi operator (if not using pre-built manifests)
kubectl create namespace kafka
kubectl apply -f k8s/kafka/ -n kafka

# Wait for Kafka to be ready
kubectl wait --for=condition=Ready kafka/kafka-cluster --timeout=600s -n kafka
```

**Deploy Dapr Components** (3-5 minutes):
```powershell
# Apply Dapr pub/sub, state store, etc.
kubectl apply -f k8s/dapr/components.yaml -n phase-v
```

**Build Docker Images** (10-15 minutes):
```powershell
# Build Chat API image
docker build -f docker/backend.Dockerfile -t chat-api:latest ./backend

# Build NotificationService image
docker build -f notification-service/Dockerfile -t notification-service:latest ./notification-service

# Build RecurringTaskService image
docker build -f recurring-task-service/Dockerfile -t recurring-task-service:latest ./recurring-task-service

# Load images into Minikube
minikube image load chat-api:latest
minikube image load notification-service:latest
minikube image load recurring-task-service:latest
```

**Deploy Services** (10-15 minutes):
```powershell
# Deploy Chat API
kubectl apply -f k8s/manifests/chat-api-deployment.yaml -n phase-v

# Deploy NotificationService
kubectl apply -f k8s/manifests/notification-service-deployment.yaml -n phase-v

# Deploy RecurringTaskService
kubectl apply -f k8s/manifests/recurring-task-service-deployment.yaml -n phase-v

# Wait for all deployments
kubectl wait --for=condition=available --timeout=600s \
  deployment/chat-api deployment/notification-service \
  deployment/recurring-task-service -n phase-v
```

**Verify Deployment** (5 minutes):
```powershell
# Check all pods are running
kubectl get pods -n phase-v

# Check services
kubectl get services -n phase-v

# Check logs
kubectl logs -f deployment/chat-api -n phase-v

# Port forward to access API
kubectl port-forward svc/chat-api 8000:8000 -n phase-v &
```

**Run Integration Tests** (10-30 minutes):
```powershell
# Run full test suite
pytest backend/tests/unit/ backend/tests/integration/ -v

# Or specific test categories
pytest backend/tests/integration/ -v --tb=short
```

**Validate Complete Workflows** (10-15 minutes):
```powershell
# Test API endpoints
curl http://localhost:8000/health
curl http://localhost:8000/api/tasks

# Create a task with recurrence
curl -X POST http://localhost:8000/api/tasks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Weekly Meeting",
    "recurrence_pattern": "WEEKLY",
    "recurrence_config": {"days_of_week": [0, 2, 4]}
  }'

# Test reminder scheduling
curl -X POST http://localhost:8000/api/tasks/1/reminders \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "notify_before": 3600,
    "type": "EMAIL"
  }'
```

---

## SUCCESS CRITERIA CHECKLIST

### Deployment Success ✓

After following the procedure above, verify:

- [ ] `minikube status` shows "Running"
- [ ] `kubectl get pods -n phase-v` shows all pods as "Running"
- [ ] `dapr status -k` shows Dapr is running
- [ ] `kubectl logs` show no error messages
- [ ] All 3 services are deployed and healthy

### Connectivity Success ✓

- [ ] PostgreSQL is accessible from pods
- [ ] Kafka is accepting connections
- [ ] Services can reach each other
- [ ] Dapr sidecar is injected on all pods

### Test Success ✓

- [ ] `pytest backend/tests/unit/ -v` passes (100%)
- [ ] `pytest backend/tests/integration/ -v` passes (100%)
- [ ] All 234+ tests pass in Kubernetes

### Feature Validation ✓

- [ ] Create task: API responds with 201
- [ ] Create recurring task: Instances generated
- [ ] Schedule reminder: Dapr job created
- [ ] Search tasks: Results returned correctly
- [ ] Filter by tags: Correct tasks returned

---

## TROUBLESHOOTING

### Issue: "Docker daemon is not running"
**Solution**:
1. Open Docker Desktop application
2. Wait for it to fully start (check system tray icon)
3. Run `docker ps` to verify

### Issue: "Hyper-V is not enabled"
**Solution**:
1. Open PowerShell as Administrator
2. Run: `Enable-WindowsOptionalFeature -Online -FeatureName Hyper-V -All`
3. Restart computer
4. Try `minikube start` again

### Issue: "Minikube fails to start"
**Solution**:
1. Delete existing Minikube cluster: `minikube delete`
2. Restart Docker Desktop
3. Start fresh: `minikube start --cpus=4 --memory=4096`

### Issue: "Kubectl can't connect to cluster"
**Solution**:
1. Verify cluster is running: `minikube status`
2. Check kubectl config: `kubectl config current-context`
3. If needed, update context: `kubectl config use-context minikube`

### Issue: "Pods not starting / stuck in Pending"
**Solution**:
1. Check pod events: `kubectl describe pod <pod-name> -n phase-v`
2. Check resource usage: `minikube ssh` then `free -h`
3. Increase Minikube resources: `minikube stop` then `minikube start --cpus=6 --memory=8192`

---

## TOTAL TIME ESTIMATE

| Step | Time |
|------|------|
| Install Docker & Minikube | 20-30 min |
| Start Minikube & Dapr | 10-15 min |
| Deploy Infrastructure | 20-30 min |
| Build Docker Images | 10-15 min |
| Deploy Services | 10-15 min |
| Verify & Test | 15-30 min |
| **TOTAL** | **1.5-2.5 hours** |

---

## AFTER PHASE 3 COMPLETES

### Success = Ready for Phase 4 (Optional)

Once all Phase 3 validation passes, you can:

1. **Deploy to OCI** (Phase 4)
   - Set up Oracle Kubernetes Engine
   - Configure production infrastructure
   - Enable CI/CD pipeline

2. **Or Keep Running on Minikube**
   - Continue development
   - Run more tests
   - Add more features

---

## QUICK REFERENCE COMMANDS

```powershell
# Install tools
winget install Docker.DockerDesktop
winget install Kubernetes.minikube

# Start cluster
minikube start --cpus=4 --memory=4096
minikube status

# Install Dapr
dapr init --kubernetes
dapr status -k

# Deploy application
kubectl apply -f k8s/manifests/ -n phase-v

# Check status
kubectl get pods -n phase-v
kubectl get services -n phase-v
kubectl logs -f deployment/chat-api -n phase-v

# Run tests
pytest backend/tests/ -v

# Port forward
kubectl port-forward svc/chat-api 8000:8000 -n phase-v
```

---

## NEXT STEPS

1. **Install Missing Tools**
   - Docker Desktop
   - Minikube

2. **Enable Virtualization**
   - Check BIOS/UEFI settings
   - Enable Hyper-V

3. **Follow Phase 3 Execution Procedure**
   - Start Minikube
   - Deploy infrastructure & services
   - Run tests

4. **Verify Success**
   - All pods running
   - All tests passing
   - All features working

---

**Phase 3 Status**: READY FOR EXECUTION
**Blocker**: Missing Docker and Minikube installations
**Time to Deploy**: 1.5-2.5 hours once tools are installed
**Next Phase**: Phase 4 (OCI Cloud Deployment - Optional)
