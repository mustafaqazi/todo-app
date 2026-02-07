# Phase V Integration & Validation Workflow

**Status**: Awaiting agent completion
**Estimated Start**: T+20 minutes
**Expected Duration**: 60-90 minutes total

---

## 🔗 Integration Checklist

### STEP 1: Code Assembly (5 min)
**Responsible**: Assembly agent / Manual verification

- [ ] **backend/src/services/** files exist
  - [ ] recurring_tasks.py (400 LOC)
  - [ ] reminders.py (300 LOC)
  - [ ] search_service.py (350 LOC)
  - Verify: All imports valid, no circular dependencies

- [ ] **backend/src/routes/** files exist
  - [ ] recurring.py (200 LOC, 4 endpoints)
  - [ ] reminders.py (150 LOC, 4 endpoints)
  - [ ] tags.py (150 LOC, 5 endpoints)
  - [ ] search.py (100 LOC, 1 endpoint)
  - Verify: All route decorators correct, status codes right

- [ ] **backend/src/schemas/** files exist
  - [ ] recurring.py (100 LOC)
  - [ ] reminders.py (80 LOC)
  - [ ] tags.py (80 LOC)
  - [ ] search.py (60 LOC)
  - Verify: Pydantic validators work, field types correct

- [ ] **Kubernetes manifests** in k8s/
  - [ ] k8s/manifests/chat-api-deployment.yaml
  - [ ] k8s/manifests/notification-service-deployment.yaml
  - [ ] k8s/manifests/recurring-task-service-deployment.yaml
  - [ ] k8s/dapr/kafka-pubsub.yaml
  - [ ] k8s/kafka/kafka-cluster.yaml
  - [ ] k8s/kafka/kafka-topics.yaml
  - Verify: All YAML valid, no syntax errors

- [ ] **Scripts** in scripts/
  - [ ] setup-minikube.sh (executable, 755)
  - [ ] deploy-minikube.sh (executable, 755)
  - [ ] test-minikube.sh (executable, 755)
  - [ ] cleanup-minikube.sh (executable, 755)
  - Verify: Shell syntax correct, no hardcoded paths

- [ ] **Tests** in tests/
  - [ ] tests/unit/test_recurring_tasks.py (400 LOC, 20+ cases)
  - [ ] tests/unit/test_reminders.py (250 LOC, 15+ cases)
  - [ ] tests/unit/test_search_service.py (250 LOC, 15+ cases)
  - [ ] tests/unit/test_performance.py (150 LOC)
  - [ ] tests/integration/test_event_flow.py (100 LOC, 5 cases)
  - Verify: pytest discovery works, imports resolvable

- [ ] **Monitoring & Security** files
  - [ ] k8s/monitoring/prometheus-deployment.yaml
  - [ ] k8s/monitoring/grafana-dashboards.json
  - [ ] k8s/monitoring/alert-rules.yaml
  - [ ] backend/src/middleware/audit_logging.py
  - [ ] backend/src/middleware/rate_limiting.py
  - [ ] scripts/encrypt-db-setup.sh
  - [ ] scripts/tls-setup.sh
  - Verify: All files present and syntactically correct

---

### STEP 2: Dependency Check (3 min)

```bash
# Backend dependencies
cd backend
python -m pip check  # Verify no version conflicts
cat requirements.txt # Should include:
  - fastapi
  - sqlmodel
  - pydantic
  - dateutil
  - pytz
  - kafka-python
  - dapr

# Frontend dependencies
cd frontend
npm list  # Verify all dependencies installed
```

**Actions**:
- [ ] Run backend dependency check
- [ ] Run frontend dependency check
- [ ] Update requirements.txt if missing packages
- [ ] Add any new Phase V dependencies (e.g., pytest-benchmark)

---

### STEP 3: Database Migration (3 min)

```bash
# Apply database migration
psql $DATABASE_URL < backend/migrations/20250203_001_phase_v.sql

# Or for Neon:
psql postgresql://[user]:[password]@[host]/[db] < backend/migrations/20250203_001_phase_v.sql

# Verify schema
psql $DATABASE_URL -c "\dt"  # List tables
psql $DATABASE_URL -c "\di"  # List indices
```

**Actions**:
- [ ] Verify migration file exists
- [ ] Connect to Neon database
- [ ] Apply migration (non-destructive, uses IF EXISTS)
- [ ] Verify 6 new tables created
  - [ ] reminders
  - [ ] tags
  - [ ] task_tags
  - [ ] recurrence_instances
  - (tasks and notifications extended)
- [ ] Verify 12 indices created
- [ ] Run `SELECT COUNT(*) FROM reminders;` → should be 0

---

### STEP 4: Local Testing (15 min)

```bash
# Unit tests
cd backend
pytest tests/unit/test_recurring_tasks.py -v
pytest tests/unit/test_reminders.py -v
pytest tests/unit/test_search_service.py -v
pytest tests/unit/test_performance.py -v

# Integration tests
pytest tests/integration/test_event_flow.py -v

# Coverage report
pytest tests/ --cov=src/ --cov-report=html
```

**Success Criteria**:
- [ ] All 55+ tests passing
- [ ] Code coverage >80% for new code
- [ ] No deprecation warnings
- [ ] <200ms latency on search tests
- [ ] <500ms latency on recurring instance generation
- [ ] Zero import errors

**If tests fail**:
- [ ] Check pytest output for specific failures
- [ ] Verify mocks (datetime, Kafka, Dapr) working
- [ ] Check database fixtures (test DB setup)
- [ ] Run individual test with `-s` for debugging output

---

### STEP 5: Backend Startup (3 min)

```bash
# Start FastAPI backend locally
cd backend
uvicorn src.main:app --reload --port 8000

# Verify in another terminal
curl http://localhost:8000/health
# Should return: {"status": "healthy"}
```

**Success Criteria**:
- [ ] FastAPI server starts without errors
- [ ] /health endpoint returns 200 OK
- [ ] All routes registered (check FastAPI docs at /docs)
- [ ] No import errors on startup
- [ ] Dapr sidecar not required locally (optional)

**Routes to verify**:
- [ ] GET /api/tasks (existing)
- [ ] POST /api/tasks/recurring (NEW)
- [ ] GET /api/tasks/{id}/instances (NEW)
- [ ] POST /api/tasks/{task_id}/reminders (NEW)
- [ ] GET /api/tags (NEW)
- [ ] GET /api/tasks/search (NEW)

---

### STEP 6: Minikube Deployment (15 min)

```bash
# Setup Minikube cluster
./scripts/setup-minikube.sh
# Expected output:
#   - Minikube cluster created
#   - Dapr installed
#   - Strimzi Kafka operator installed
#   - Kafka namespace ready

# Deploy to Minikube
./scripts/deploy-minikube.sh
# Expected output:
#   - Docker images built
#   - Images loaded into Minikube
#   - K8s manifests applied
#   - Services created

# Verify deployment
kubectl get pods
# Expected output:
#   chat-api-deployment-xxx              1/1 Running
#   notification-service-deployment-xxx  1/1 Running
#   recurring-task-service-deployment-xxx 1/1 Running
#   kafka-xxx                            1/1 Running
#   prometheus-xxx                       1/1 Running
#   grafana-xxx                          1/1 Running

# Check logs
kubectl logs -f deployment/chat-api-deployment

# Run test suite in Minikube
./scripts/test-minikube.sh
# Expected: All unit + integration tests passing
```

**Success Criteria**:
- [ ] All 3 service pods running (1/1 Ready)
- [ ] Kafka cluster healthy
- [ ] Prometheus scraping metrics
- [ ] Grafana dashboards accessible
- [ ] No pod crashes or restart loops
- [ ] All tests pass in Minikube environment

**If pods fail**:
- [ ] Check pod logs: `kubectl logs <pod-name>`
- [ ] Describe pod: `kubectl describe pod <pod-name>`
- [ ] Check events: `kubectl get events`
- [ ] Common issues:
  - Missing Dapr component
  - Kafka broker not ready
  - Database connectivity
  - Environment variables not set

---

### STEP 7: Feature Verification (15 min)

**Test 1: Recurring Tasks**
```python
# Create recurring task
POST /api/tasks/recurring
{
  "title": "Weekly team meeting",
  "recurrence_pattern": "WEEKLY",
  "recurrence_config": {"interval": 1, "days_of_week": [0, 2, 4]},
  "due_date": "2026-02-10T14:00:00Z"
}
# Expect: 201 Created + instances generated (52 for year)

# Get instances
GET /api/tasks/123/instances
# Expect: List of 52 instance task objects
```

**Test 2: Reminders**
```python
# Create reminder
POST /api/tasks/123/reminders
{
  "type": "EMAIL",
  "notify_before_minutes": 15,
  "timezone": "America/New_York"
}
# Expect: 201 Created, scheduled_time calculated correctly

# Verify timezone calculation
reminder.scheduled_time = due_at - 15 minutes (in user's timezone, converted to UTC)
```

**Test 3: Priority & Tags**
```python
# Add tags
POST /api/tasks/123/tags
{"tags": ["work", "urgent"]}
# Expect: 201 Created, tags linked

# Filter by tags
GET /api/tasks/search?filters={"tags":["work"]}
# Expect: Only tasks with "work" tag returned
```

**Test 4: Search & Filter**
```python
# Search with filter
GET /api/tasks/search?q=meeting&filters={"priority":3}&sort=due_date&limit=10
# Expect: Matching tasks, sorted by due_date, <200ms response
```

**Test 5: Kafka Events**
```bash
# Monitor Kafka topic
kubectl exec -it kafka-pod -- kafka-console-consumer --bootstrap-server localhost:9092 \
  --topic task-events --from-beginning

# Create a task via API (triggers event)
POST /api/tasks ...
# Expect: task.created event appears in Kafka topic with user_id, task_id, timestamp
```

**Test 6: User Isolation**
```python
# Login as User A, get task ID
GET /api/tasks → returns User A's tasks

# Try to access User B's task (as User A)
GET /api/tasks/{user_b_task_id}
# Expect: 404 Not Found (not 403, to hide whether task exists)

# Try to delete User B's task (as User A)
DELETE /api/tasks/{user_b_task_id}
# Expect: 404 Not Found
```

**Success Criteria**:
- [ ] All 6 feature tests passing
- [ ] Kafka events flowing correctly
- [ ] User isolation enforced
- [ ] API responses <200ms
- [ ] Zero data leakage between users

---

### STEP 8: Documentation & PHR (5 min)

**Create Implementation PHR**:
```bash
# Record this implementation session
./sp.phr --title "Phase V Multi-Agent Implementation" \
         --stage red \
         --feature phase-v
```

**Update Documentation**:
- [ ] README.md: Add Phase V section
- [ ] DEPLOYMENT_GUIDE.md: Add Minikube steps
- [ ] API_REFERENCE.md: Document all 16 new endpoints
- [ ] Add MONITORING.md: Prometheus + Grafana setup
- [ ] Add SECURITY.md: Encryption, audit logging, rate limiting

**Git Commit**:
```bash
git add backend/src/services/*.py
git add backend/src/routes/*.py
git add backend/src/schemas/*.py
git add k8s/manifests/*.yaml
git add k8s/dapr/*.yaml
git add k8s/kafka/*.yaml
git add k8s/monitoring/*.yaml
git add scripts/*.sh
git add tests/**/*.py
git add docs/*.md

git commit -m "feat: Complete Phase V implementation

- Add recurring tasks service (daily, weekly, monthly, custom RRule)
- Add reminders service with timezone support and Dapr integration
- Add search service with full-text search, filters, and sorting
- Add 16 new API endpoints (recurring, reminders, tags, search)
- Add comprehensive test suite (55+ test cases)
- Add Kubernetes manifests for 3 microservices
- Add Prometheus monitoring and Grafana dashboards
- Add audit logging and rate limiting middleware
- Verify user isolation on all endpoints
- All tests passing (>80% code coverage)

Closes #Phase-V"
```

---

## 📊 Validation Checklist

| Step | Task | Status | Time |
|------|------|--------|------|
| 1 | Code Assembly | ⏳ Pending | 5 min |
| 2 | Dependency Check | ⏳ Pending | 3 min |
| 3 | Database Migration | ⏳ Pending | 3 min |
| 4 | Local Testing | ⏳ Pending | 15 min |
| 5 | Backend Startup | ⏳ Pending | 3 min |
| 6 | Minikube Deployment | ⏳ Pending | 15 min |
| 7 | Feature Verification | ⏳ Pending | 15 min |
| 8 | Documentation & PHR | ⏳ Pending | 5 min |
| **TOTAL** | | | **64 min** |

---

## 🚨 Rollback Plan (If Needed)

If any step fails catastrophically:

```bash
# Rollback database migration
psql $DATABASE_URL < backend/migrations/20250203_001_rollback.sql

# Delete Minikube cluster
minikube delete

# Reset to previous commit
git reset --hard HEAD~1

# Notify team
echo "Phase V implementation encountered critical error. Rolled back to Phase 4."
```

---

## ✅ Success Definition

Phase V implementation is **COMPLETE** when:

- ✅ All agent code generated without errors
- ✅ All 55+ tests passing locally
- ✅ Code coverage >80% for new code
- ✅ Minikube deployment fully functional
- ✅ All 5 features working end-to-end:
  - Recurring tasks (daily, weekly, monthly, custom)
  - Reminders (timezone-aware, Dapr integrated)
  - Priority & tags (4-level priority, unlimited tags)
  - Search/filter/sort (full-text, composable filters, <200ms)
  - Kafka events (task mutations published, consumers subscribed)
- ✅ User isolation verified
- ✅ Monitoring (Prometheus + Grafana) running
- ✅ Security features (audit logging, rate limiting) active
- ✅ All documentation updated
- ✅ PHR created and committed

---

**Next Step**: Monitor agent completion and execute integration workflow sequentially.

Monitor progress at: `.claude/PHASE_V_IMPLEMENTATION_DASHBOARD.md`

