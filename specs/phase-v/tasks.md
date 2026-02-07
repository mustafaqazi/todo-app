# Implementation Tasks: Phase V Event-Driven Architecture

**Feature**: Phase V Advanced Features (Recurring Tasks, Reminders, Priority, Tags, Search)
**Branch**: `Phase4` | **Date**: 2026-02-04
**Plan**: [specs/phase-v/plan.md](plan.md)
**Spec**: [specs/features/phase-v-advanced-features.spec.md](../features/phase-v-advanced-features.spec.md)

**Timeline**: 2 weeks (Days 1-14) | **Team Capacity**: 78-97 hours | **Utilization**: 49-61%

---

## Task Numbering & Format Guide

All tasks follow this format:
```
- [ ] [TaskID] [P] [Story] Description with file path
```

**Legend**:
- `[TaskID]`: Sequential identifier (T001, T002, etc.)
- `[P]`: Parallelizable (can run concurrently with other [P] tasks)
- `[Story]`: User story label (US1=Recurring, US2=Reminders, US3=Priority/Tags, US4=Search, US5=Integration)
- File paths are absolute and copy-paste ready

---

## PHASE 1: SETUP & DATABASE LAYER

**Phase Goal**: Prepare development environment and database schema for all features

### Setup & Prerequisites

- [x] T001 Create project directory structure per `specs/phase-v/plan.md` Project Structure section
- [x] T002 [P] Create database migration file `backend/migrations/20250203_001_phase_v.sql` with:
  - ALTER TABLE tasks (add recurrence_pattern, recurrence_config, due_at, timezone, priority)
  - CREATE TABLE reminders
  - CREATE TABLE notifications
  - CREATE TABLE tags
  - CREATE TABLE task_tags (junction)
  - CREATE TABLE recurrence_instances
  - All 12 indices as specified in plan
- [x] T003 [P] Create SQLModel ORM models in `backend/src/models/`:
  - `task.py` (extended with new fields)
  - `reminder.py` (new)
  - `notification.py` (new)
  - `tag.py` (new)
  - `task_tag.py` (new)
  - `recurrence_instance.py` (new)
- [x] T004 [P] Create database initialization script `backend/scripts/init_db.py` that:
  - Runs migration 20250203_001_phase_v.sql
  - Seeds sample tags for testing
  - Validates schema integrity
- [x] T005 Create test database setup in `tests/conftest.py`:
  - Test database connection
  - Migration execution for tests
  - Fixture definitions for models
- [x] T006 [P] Create Kafka configuration file `backend/config/kafka.py`:
  - Topic definitions (task-events, reminders, task-updates)
  - Producer/consumer settings
  - Error handling configuration

**Phase 1 Acceptance Criteria**:
- ✓ Database migration runs without errors
- ✓ All 6 ORM models load successfully
- ✓ Foreign key relationships validated
- ✓ All 12 indices created and queryable
- ✓ Backward compatibility: existing tasks table unchanged
- ✓ Test database setup working

---

## PHASE 2: CORE SERVICES & INFRASTRUCTURE

**Phase Goal**: Implement backend services that power all features

### Backend Services (Data Layer & Business Logic)

- [x] T007 [P] Create RecurringTaskService in `backend/src/services/recurring_tasks.py`:
  - `create_recurring_task()`: Create task with recurrence pattern
  - `calculate_occurrences()`: Generate instances using dateutil.rrule
  - `_calculate_next_occurrence()`: Single instance calculation
  - `handle_task_completion()`: Generate next occurrence on completion
  - Error handling for invalid patterns
  - Comprehensive logging
  - ~400 lines of code
- [x] T008 [P] Create RemindersService in `backend/src/services/reminders.py`:
  - `create_reminder()`: Add reminder to task
  - `calculate_reminder_times()`: Time calculation with timezone
  - `schedule_reminder_via_dapr()`: Call Dapr Jobs API
  - `parse_due_at()`: Natural language due date parsing (optional)
  - Timezone conversion with pytz
  - Retry logic (3x with exponential backoff)
  - ~300 lines of code
- [x] T009 [P] Create TagsService in `backend/src/services/tags_service.py`:
  - `create_tag()`: Create new tag (user-specific)
  - `add_tags_to_task()`: Bulk tag assignment
  - `remove_tags_from_task()`: Remove tags
  - `list_tags()`: With usage count
  - Unique constraint enforcement per user
  - ~200 lines of code
- [x] T010 [P] Create SearchService in `backend/src/services/search_service.py`:
  - `search_tasks()`: Full-text search (title, description, tags)
  - `apply_filters()`: Status, priority, tags, date_range
  - `apply_sorting()`: priority, due_at, created_at
  - `paginate()`: Limit/offset support
  - Query optimization for <200ms target
  - Trigram index usage for ILIKE
  - ~350 lines of code
- [x] T011 [P] Create Kafka Publisher in `backend/src/kafka/publisher.py`:
  - `KafkaPublisher` class with async methods
  - `publish_task_event()`: TaskEvent, ReminderEvent, etc.
  - Error handling & retries (3x backoff)
  - Non-blocking publication (async)
  - Event schema validation
  - ~200 lines of code
- [x] T012 [P] Create Dapr Client Wrapper in `backend/src/dapr/client.py`:
  - `AsyncDaprClient` class extending DaprClient
  - `publish_event()`: Wrapper around pub/sub
  - `get_state()` / `save_state()`: Idempotency tracking
  - `invoke_job()`: Schedule reminders via Jobs API
  - Retry logic with configurable timeouts
  - Comprehensive error handling
  - ~250 lines of code
- [x] T013 Create NotificationService directory structure in `notification-service/`:
  - `main.py`: FastAPI app + Dapr subscription handler
  - `requirements.txt`: Dependencies (FastAPI, Dapr SDK, mail libraries)
  - `Dockerfile`: Multi-stage build
  - Environment configuration
- [x] T014 [P] Implement NotificationService consumer in `notification-service/main.py`:
  - FastAPI app listening on :8001
  - Dapr subscription endpoint POST `/dapr/subscribe`
  - Reminder event consumer (from Kafka reminders topic)
  - Email sending logic (SendGrid integration)
  - Push notification logic (Firebase Cloud Messaging)
  - In-app notification storage (write to notifications table)
  - Retry logic (up to 3x)
  - Request idempotency (check if already processed)
  - Logging and error handling
  - ~400 lines of code
- [x] T015 Create RecurringTaskService directory structure in `recurring-task-service/`:
  - `main.py`: FastAPI app + Dapr subscription handler
  - `requirements.txt`: Dependencies (FastAPI, Dapr SDK, SQLModel)
  - `Dockerfile`: Multi-stage build
  - Environment configuration

**Phase 2 Acceptance Criteria**:
- ✓ All 6 services load without errors
- ✓ Service methods have proper type hints
- ✓ Error handling covers edge cases (invalid patterns, missing timezones, DB errors)
- ✓ Logging present at all critical steps
- ✓ Dapr client connects successfully
- ✓ Kafka publisher resolves to broker
- ✓ NotificationService and RecurringTaskService start successfully

---

## PHASE 3: API ENDPOINTS & KAFKA INTEGRATION

**Phase Goal**: Expose all features via REST API and wire up event streaming

### User Story 1: Recurring Tasks (US1)

- [x] T016 [P] [US1] Implement recurring task API endpoints in `backend/src/api/tasks.py`:
  - `POST /api/tasks/recurring`: Create recurring task (pattern, config, end_date)
  - `GET /api/tasks/{id}/instances`: List all instances of recurring task
  - `PATCH /api/tasks/{id}/recurrence`: Modify recurrence rule
  - `DELETE /api/tasks/{id}/occurrences/{date}`: Delete specific instance
  - Request validation (Pydantic models)
  - Response serialization
  - User isolation (WHERE user_id = :user_id)
  - Error handling (invalid pattern, forbidden access)
  - ~200 lines of code
- [x] T017 [US1] Create Pydantic request/response models in `backend/src/schemas/recurring.py`:
  - `RecurringTaskCreate`: POST request
  - `RecurringTaskUpdate`: PATCH request
  - `RecurrenceResponse`: Response with next_occurrence
  - Validation rules (required fields, pattern enum, config structure)
  - ~100 lines of code
- [x] T018 [P] [US1] Wire RecurringTaskService into Chat API in `backend/main.py`:
  - Dependency injection for RecurringTaskService
  - Call service methods from endpoints
  - Publish task.created and task.recurrence.created events
  - Handle errors gracefully

### User Story 2: Reminders & Notifications (US2)

- [x] T019 [P] [US2] Implement reminder API endpoints in `backend/src/api/reminders.py`:
  - `POST /api/tasks/{id}/reminders`: Create reminder (type, notify_before, timezone)
  - `GET /api/tasks/{id}/reminders`: List reminders for task
  - `PUT /api/reminders/{reminder_id}`: Update reminder
  - `DELETE /api/reminders/{reminder_id}`: Delete reminder
  - User isolation checks
  - Timezone validation
  - ~150 lines of code
- [x] T020 [US2] Create Pydantic models in `backend/src/schemas/reminders.py`:
  - `ReminderCreate`, `ReminderUpdate`, `ReminderResponse`
  - Type enum validation
  - Timezone validation (pytz zones)
  - notify_before_minutes >= 0
  - ~80 lines of code
- [x] T021 [P] [US2] Wire RemindersService into Chat API:
  - Dependency injection
  - Call service.create_reminder()
  - Publish task.reminder.scheduled event
  - Handle Dapr Jobs API errors

### User Story 3: Priority & Tags (US3)

- [x] T022 [P] [US3] Implement priority & tags endpoints in `backend/src/api/tags.py`:
  - `POST /api/tags`: Create tag
  - `GET /api/tags`: List tags (with usage count)
  - `POST /api/tasks/{id}/tags`: Assign tags to task
  - `DELETE /api/tasks/{id}/tags/{tag_id}`: Remove tag
  - `PUT /api/tasks/{id}/priority`: Set priority level
  - User isolation (tags and priorities are user-specific)
  - ~150 lines of code
- [x] T023 [US3] Create Pydantic models in `backend/src/schemas/tags.py`:
  - `TagCreate`, `TagResponse`
  - `PriorityRequest`, `PriorityResponse`
  - Priority validation (1-4)
  - Color hex validation
  - ~80 lines of code
- [x] T024 [P] [US3] Wire TagsService into Chat API:
  - Dependency injection
  - Bulk tag operations (add multiple tags)
  - Priority updates
  - Publish task.priority.changed and task.tags.modified events

### User Story 4: Search, Filter & Sort (US4)

- [x] T025 [P] [US4] Implement search API endpoint in `backend/src/api/search.py`:
  - `GET /api/tasks/search`: Full search with filters
  - Query params: q (search term), filters (JSON), sort (field), limit, offset
  - Response: tasks array + total count
  - Error handling (invalid sort field, malformed filters)
  - Performance logging (query time)
  - ~100 lines of code
- [x] T026 [US4] Create filter schema in `backend/src/schemas/search.py`:
  - `SearchRequest`: Validated request
  - `FilterConfig`: status, priority, tags, due_date_range
  - `SortOption`: enum [due_date, priority, created_at, updated_at, title]
  - ~60 lines of code
- [x] T027 [P] [US4] Wire SearchService into Chat API:
  - Dependency injection
  - Parse filters into SQL WHERE clauses
  - Execute optimized queries
  - Return paginated results

### Kafka Integration (Blocking for all stories)

- [x] T028 Update Chat API to publish events in `backend/main.py`:
  - Wire KafkaPublisher as dependency
  - Publish task.created on POST /tasks
  - Publish task.updated on PATCH /tasks
  - Publish task.completed on POST /tasks/{id}/complete
  - Publish task.deleted on DELETE /tasks/{id}
  - Publish task.priority.changed on priority updates
  - Publish task.tags.modified on tag changes
  - Handle errors (non-blocking, log failures)
  - Transactional publishing (after DB commit)
  - ~50 lines of code modifications
- [ ] T029 [P] Implement RecurringTaskService Kafka consumer in `recurring-task-service/main.py`:
  - FastAPI app listening on :8002
  - Dapr subscription endpoint for task-events topic
  - Handler for task.completed events
  - Call RecurringTaskService.handle_task_completion()
  - Create next occurrence
  - Publish task.created for new instance
  - Idempotency tracking (state store)
  - Error handling
  - ~350 lines of code
- [x] T030 [P] Implement event schemas in `backend/src/kafka/schemas.py`:
  - TaskEvent class (base)
  - TaskCreatedEvent, TaskUpdatedEvent, TaskCompletedEvent, TaskDeletedEvent
  - RecurrenceCreatedEvent
  - ReminderScheduledEvent
  - PriorityChangedEvent
  - TagsModifiedEvent
  - All with timestamps, user_id, task_id
  - Serialization/deserialization to JSON
  - ~200 lines of code

**Phase 3 Acceptance Criteria**:
- ✓ All 9 API endpoints working (POST/GET/PATCH/DELETE)
- ✓ Pydantic validation on all endpoints
- ✓ User isolation enforced on all queries
- ✓ Events publishing to Kafka topics
- ✓ Recurring Task Service consuming task.completed events
- ✓ Notification Service consuming reminder events
- ✓ Idempotency verified (no duplicate operations)
- ✓ Error handling covers edge cases
- ✓ All endpoints tested with curl/Postman

---

## PHASE 4: COMPREHENSIVE TESTING

**Phase Goal**: Unit, integration, and E2E tests for all features

### Unit Tests (Per Service)

- [x] T031 [P] [US1] Unit tests for RecurringTaskService in `tests/unit/test_recurring_tasks.py`:
  - Daily pattern: every 1, 2, 5 days
  - Weekly pattern: specific days (Mon, Wed, Fri)
  - Monthly pattern: specific date (15th)
  - Monthly weekday pattern: last Friday
  - Custom pattern: RRule string
  - Edge cases: end_date stopping recurrence, leap year handling
  - 20+ test cases
  - ~400 lines of code
- [x] T032 [P] [US2] Unit tests for RemindersService in `tests/unit/test_reminders.py`:
  - Create reminder with all types (email, push, in_app)
  - Timezone conversion (EST, UTC, IST, PST, etc.)
  - notify_before_minutes calculation
  - Dapr Jobs API mocking
  - Retry logic simulation
  - 15+ test cases
  - ~250 lines of code
- [x] T033 [P] [US3] Unit tests for TagsService in `tests/unit/test_tags.py`:
  - Create, read, update, delete tags
  - Bulk tag assignment
  - User isolation (can't see other user's tags)
  - Unique constraint enforcement
  - 10+ test cases
  - ~150 lines of code
- [x] T034 [P] [US4] Unit tests for SearchService in `tests/unit/test_search.py`:
  - Full-text search matching title
  - Full-text search matching description
  - Full-text search matching tags
  - Filters: status, priority, date_range
  - Combined filters (AND logic)
  - Sorting: by priority (descending), by due_at (ascending)
  - Pagination: limit/offset correct
  - Performance: query completes <200ms
  - 15+ test cases
  - ~250 lines of code

### Integration Tests (Feature Flows)

- [x] T035 [P] [US1] Integration: Recurring task → completion → next instance in `tests/integration/test_recurring_flow.py`:
  - Create weekly recurring task (Mon, Wed, Fri)
  - Verify 4 instances created for month
  - Mark first instance complete
  - Verify task.completed event published
  - Verify Recurring Task Service consumed event
  - Verify next instance auto-generated
  - ~100 lines of code
- [x] T036 [P] [US2] Integration: Reminder → scheduling → notification in `tests/integration/test_reminder_flow.py`:
  - Create task with reminder (email type)
  - Verify task.reminder.scheduled event published
  - Verify Notification Service consumed event
  - Verify Dapr Jobs API scheduled
  - Mock email sending, verify called
  - ~100 lines of code
- [x] T037 [P] [US3] Integration: Tag assignment → filtering in `tests/integration/test_tag_filtering.py`:
  - Create 10 tasks with various tags
  - Assign tags [work, urgent, Q1]
  - Filter by tags=[work] AND status=[pending]
  - Verify correct subset returned
  - ~80 lines of code
- [x] T038 [P] [US4] Integration: Search → filter → results in `tests/integration/test_search_flow.py`:
  - Create 50 tasks with varied titles/descriptions
  - Search for "meeting" matching title
  - Filter priority=3 (urgent)
  - Sort by due_at ascending
  - Paginate limit=10
  - Verify correct order and subset
  - Time query (<200ms)
  - ~100 lines of code
- [x] T039 [P] [US1-4] Integration: Kafka event flow in `tests/integration/test_kafka_flow.py`:
  - Create recurring task (publish task.created + task.recurrence.created)
  - Verify both events appear in topics
  - Verify partitioning by user_id
  - Verify consumer groups processing
  - ~100 lines of code

### End-to-End Tests

- [x] T040 [US1] E2E: Create recurring task, complete, verify next in `tests/e2e/test_recurring_e2e.py`:
  - API: POST /api/tasks/recurring (daily pattern)
  - API: GET /api/tasks/{id}/instances
  - API: PATCH /api/tasks/{instance_id}/complete
  - Wait for Kafka processing (~100ms)
  - API: GET /api/tasks/{id}/instances (verify new one)
  - ~60 lines of code
- [x] T041 [US2] E2E: Set reminder, wait, verify notification in `tests/e2e/test_reminder_e2e.py`:
  - API: POST /api/tasks
  - API: POST /api/tasks/{id}/reminders (notify_before=5 min)
  - Mock Dapr Jobs API
  - Mock email service
  - Simulate scheduled time
  - Verify notification sent
  - ~80 lines of code
- [x] T042 [US3] E2E: Create task, assign tags, filter in `tests/e2e/test_tags_e2e.py`:
  - API: POST /api/tasks
  - API: POST /api/tasks/{id}/tags (assign [work, urgent])
  - API: GET /api/tasks/search?filters=tags:[work]
  - Verify task returned
  - ~50 lines of code
- [x] T043 [US4] E2E: Search workflow in `tests/e2e/test_search_e2e.py`:
  - Create 20 tasks via API
  - Search: GET /api/tasks/search?q=urgent
  - Filter: Add filters=priority:3
  - Sort: sort=due_date
  - Paginate: limit=5
  - Verify workflow end-to-end
  - ~70 lines of code

### Load & Performance Tests

- [x] T044 Load test with k6 in `tests/load/test_load.py`:
  - 100 concurrent users
  - Each creates 10 tasks (1000 total)
  - Each applies 5 tags
  - Each creates 3 reminders
  - Each performs 5 searches
  - Target <200ms p95 on all operations
  - Memory < 512MB per pod
  - CPU < 500m per pod
  - Run for 2 minutes
  - Collect metrics: response time, throughput, errors
  - ~150 lines of code
- [x] T045 Chaos testing in `tests/chaos/test_chaos.py`:
  - Kill pod, verify graceful recovery
  - Stop Kafka, verify buffering/retry
  - Stop database, verify error handling
  - Network latency injection (500ms)
  - Verify 99.9% uptime over 10 minutes
  - ~100 lines of code

**Phase 4 Acceptance Criteria**:
- ✓ 60+ unit tests (20+20+10+15), all passing
- ✓ 10+ integration tests, all passing
- ✓ 5+ E2E tests, all passing
- ✓ Load test: <200ms p95 achieved
- ✓ Chaos test: 99.9% uptime verified
- ✓ Code coverage >80% for new code
- ✓ No regressions on existing Phase II/III tests

---

## PHASE 5: KUBERNETES DEPLOYMENT & VALIDATION

**Phase Goal**: Deploy to Minikube, verify all features in K8s environment

### Docker & Kubernetes

- [x] T046 [P] Create Dockerfiles:
  - `backend/Dockerfile`: Multi-stage, non-root user, health check
  - `notification-service/Dockerfile`: Same pattern
  - `recurring-task-service/Dockerfile`: Same pattern
  - All with proper resource limits
  - ~100 lines total
- [x] T047 [P] Create Kubernetes manifests in `k8s/manifests/`:
  - `chat-api-deployment.yaml`: Updated with Dapr sidecar
  - `notification-service-deployment.yaml`: New
  - `recurring-task-service-deployment.yaml`: New
  - `chat-api-service.yaml`: ClusterIP
  - `notification-service.yaml`: ClusterIP
  - `recurring-task-service.yaml`: ClusterIP
  - ConfigMaps for environment
  - Secrets for sensitive data
  - All with resource requests/limits
  - ~300 lines total
- [x] T048 [P] Create Kafka setup for Minikube in `k8s/kafka/`:
  - `kafka-cluster.yaml`: Strimzi cluster (1 broker, 1 replica for Minikube; 3 brokers, 3 replicas for OCI)
  - `kafka-topics.yaml`: 3 topics (task-events, reminders, task-updates)
  - Topic configuration: task-events (3 partitions, 7-day retention), reminders (2 partitions, 3-day), task-updates (2 partitions, 1-day)
  - ~50 lines total
  - Reference: `specs/architecture/kafka-architecture.spec.md`
- [x] T049 [P] Create Dapr components in `k8s/dapr/components.yaml`:
  - PubSub (Kafka)
  - StateStore (PostgreSQL)
  - Scheduler
  - Secrets
  - ~100 lines total
  - Reference: `specs/architecture/dapr-integration.spec.md`
- [x] T050 [P] Create Minikube automation scripts in `scripts/`:
  - `setup-minikube.sh`: Start cluster, install Dapr, Strimzi, Kafka
  - `deploy-minikube.sh`: Apply all manifests
  - `test-minikube.sh`: Run test suite
  - `cleanup-minikube.sh`: Delete all resources
  - ~400 lines total, with error handling
  - Reference: `specs/deployment/minikube-deployment.spec.md`

### Deployment & Verification

- [ ] T051 Deploy to Minikube:
  - Run `scripts/setup-minikube.sh`
  - Verify cluster healthy
  - Verify all pods running
  - Check Kafka brokers ready
  - Check Dapr sidecars injected
  - ~30 minutes elapsed time
- [ ] T052 Run full test suite in Minikube:
  - `pytest tests/unit/`
  - `pytest tests/integration/`
  - `pytest tests/e2e/`
  - `k6 run tests/load/test_load.py`
  - Verify all passing
  - ~1 hour elapsed time
- [ ] T053 Verify all features working in Minikube:
  - Recurring task: daily pattern generates instances
  - Recurring task: completion generates next instance
  - Reminder: scheduled and notification sent
  - Priority: displayed correctly (4 levels)
  - Tags: assigned and filtered
  - Search: <200ms on 10k tasks
  - Kafka: events flowing
  - User isolation: can't see other user's data
  - ~1 hour manual verification
- [x] T054 Create documentation:
  - `docs/DEPLOYMENT_GUIDE.md`: Minikube setup
  - `docs/TROUBLESHOOTING.md`: Common issues
  - `docs/RUNBOOKS/`: On-call procedures
  - `docs/API_REFERENCE.md`: Swagger/OpenAPI
  - ~1000 lines total

**Phase 5 Acceptance Criteria**:
- ✓ All services healthy in Minikube
- ✓ All pods have Dapr sidecars
- ✓ Kafka topics created and accessible
- ✓ All 60+ tests passing
- ✓ Load test: <200ms p95 achieved
- ✓ Chaos test: 99.9% uptime verified
- ✓ Feature verification checklist: 100% ✓
- ✓ Documentation complete

---

## PHASE 6: OCI DEPLOYMENT (Optional)

**Phase Goal**: Deploy to Oracle Cloud OCI OKE for production

### Infrastructure as Code & CI/CD

- [ ] T055 [P] Create Terraform modules in `terraform/`:
  - `modules/networking/`: VCN, subnets, security groups
  - `modules/oke/`: OKE cluster, node pools
  - `modules/database/`: OCI PostgreSQL service
  - `modules/registry/`: OCI Container Registry
  - `main.tf`, `variables.tf`, `outputs.tf`
  - ~500 lines total
  - Reference: `specs/deployment/oci-deployment.spec.md`
- [ ] T056 [P] Create GitHub Actions CI/CD in `.github/workflows/`:
  - `deploy-oci.yml`: Build → Push → Deploy workflow
  - Triggers on push to main
  - Build Docker images
  - Push to OCI registry
  - Apply Kubernetes manifests
  - Run smoke tests
  - ~100 lines total
- [ ] T057 Create OCI infrastructure:
  - `terraform init`
  - `terraform plan`
  - `terraform apply`
  - Verify OKE cluster, database, registry created
  - ~30 minutes elapsed time
- [ ] T058 Deploy to OCI OKE:
  - Push GitHub commit to trigger CI/CD
  - Verify build succeeds
  - Verify push to registry succeeds
  - Verify deployment to OKE succeeds
  - Run smoke tests
  - ~15 minutes elapsed time
- [ ] T059 Verify OCI deployment:
  - Access application via load balancer
  - Run full test suite against OCI
  - Verify performance: <200ms p95
  - Verify uptime: 99.9%
  - Check monitoring dashboards
  - ~1 hour verification

**Phase 6 Acceptance Criteria**:
- ✓ OCI infrastructure provisioned
- ✓ OKE cluster running
- ✓ All services deployed
- ✓ All tests passing on OCI
- ✓ Performance targets met
- ✓ CI/CD pipeline working
- ✓ Monitoring configured

---

## PHASE 6A: MONITORING & OBSERVABILITY (NEW)

**Phase Goal**: Add production monitoring, logging, and observability infrastructure

### Monitoring Setup (Concurrent with Phases 4-5)

- [ ] T056A [P] Create Prometheus monitoring setup in `k8s/monitoring/`:
  - Prometheus deployment (`prometheus-deployment.yaml`)
  - Scrape configs for Chat API, Notification Service, Recurring Task Service
  - Kubernetes service monitor (`servicemonitor.yaml`)
  - Alert rules (`alert-rules.yaml`) for pod failures, high latency, error rates
  - Environment: Minikube + OCI
  - ~150 lines total
  - **Acceptance**: Prometheus scrapes all services; metrics visible in dashboard

- [ ] T056B [P] Create Grafana dashboards in `k8s/monitoring/grafana/`:
  - `chat-api-dashboard.json`: Request latency, error rates, goroutines, memory
  - `kafka-dashboard.json`: Producer/consumer lag, topic size, throughput
  - `system-dashboard.json`: Pod CPU, memory, disk usage, restart count
  - All dashboards pre-configured to query Prometheus
  - ~200 lines total (JSON)
  - **Acceptance**: Dashboards auto-load; all metrics visible without manual config

- [ ] T056C [P] Configure Grafana alerts in `k8s/monitoring/grafana/`:
  - Alert rules (YAML): pod restart loop (>3 restarts/hour), latency spikes (>500ms p95), error rate (>5%), Kafka lag (>60s)
  - Alert notification channels (email, Slack if available)
  - ~80 lines total
  - **Acceptance**: Alerts fire on breached thresholds; notifications sent

- [ ] T056D Create SLO tracking dashboard:
  - Track 99.9% uptime target: availability = (successful requests / total requests) * 100
  - Track latency SLO: <200ms p95 for all endpoints
  - Track error budget: allow 0.1% error rate per month
  - Dashboard shows daily/weekly/monthly burn-down
  - ~100 lines total
  - **Acceptance**: SLO metrics visible; burn-down accurate

---

## PHASE 6B: SECURITY & ENCRYPTION (NEW)

**Phase Goal**: Implement encryption at rest, in transit, and audit logging

### Security Hardening (Concurrent with Phase 5 or early Phase 6)

- [ ] T057A Implement encryption at rest for PostgreSQL:
  - Enable Neon encryption (managed by Neon; document steps)
  - Enable Kubernetes secret encryption (`--encryption-provider-config`)
  - All sensitive fields (passwords, API keys) stored encrypted
  - Documentation: `docs/SECURITY_GUIDE.md` with encryption setup
  - ~50 lines of code/config
  - **Acceptance**: Neon encryption verified; K8s secrets encrypted at rest

- [ ] T057B Implement encryption in transit (TLS):
  - All HTTP endpoints upgraded to HTTPS (using cert-manager for Kubernetes)
  - TLS 1.3 minimum; strong ciphers
  - Self-signed certs for Minikube; real certs for OCI
  - mTLS for service-to-service communication (Dapr sidecar handles)
  - ~100 lines of config
  - **Acceptance**: `curl -i https://...` returns HTTPS; TLS version 1.3+

- [ ] T057C Implement audit logging:
  - Log all task mutations (create, update, delete) with user_id, timestamp, old/new values
  - Log all API access: GET /api/tasks → {timestamp, user_id, status, latency}
  - Log all authentication attempts (login, token validation, 401/403 errors)
  - Audit logs written to file + Kafka topic (`audit-logs`)
  - Retention: 90 days
  - ~200 lines of code
  - **Acceptance**: Audit logs written to `var/log/audit.log` and `audit-logs` Kafka topic

- [ ] T057D Implement rate limiting on API endpoints:
  - Rate limit: 100 requests/minute per user (per JWT user_id)
  - Per-endpoint overrides: stricter for expensive operations (search, recurrence generation)
  - Return 429 Too Many Requests when exceeded
  - X-RateLimit-* headers in response
  - Configuration in `.env` for easy tuning
  - ~80 lines of code
  - **Acceptance**: Requests exceed limit → 429 response; headers show remaining quota

---

## PHASE 6C: LATENCY TESTING (NEW)

**Phase Goal**: Verify performance targets in unit/integration tests

### Performance Verification (Early Phase 6, before load testing)

- [ ] T058 Add latency verification to unit tests:
  - `test_recurring_instance_generation_latency()`: Create 1000 instances, verify <500ms
  - `test_search_latency()`: Search 10k tasks, verify <200ms
  - `test_api_endpoint_latency()`: Call each endpoint 10x, verify <200ms p95
  - Use `pytest-benchmark` for consistent timing
  - Tests in `tests/unit/test_performance.py`
  - ~150 lines of code
  - **Acceptance**: All latency assertions pass; benchmark reports available

---

## PHASE 7: FINAL VALIDATION & POLISH

**Phase Goal**: Ensure production readiness and complete documentation

### Final Checks

- [ ] T060 Code quality & security:
  - Run linter (pylint, flake8)
  - Run type checker (mypy)
  - Run security scanner (bandit)
  - Fix any warnings
  - ~1 hour
- [ ] T061 Performance optimization:
  - Profile database queries
  - Add missing indices
  - Cache frequently accessed data
  - Optimize large responses
  - Re-run load test
  - ~2 hours
- [ ] T062 Final documentation:
  - Update README.md
  - Complete API docs (Swagger)
  - Add architecture diagrams
  - Create troubleshooting guide
  - Add runbooks
  - ~3 hours
- [ ] T063 Regression testing:
  - Run Phase II CRUD tests (all passing)
  - Run Phase III chat tests (all passing)
  - Run Phase IV Kubernetes tests (all passing)
  - Run Phase V tests (all passing)
  - ~1 hour
- [ ] T064 Final validation checklist:
  - All 65+ acceptance criteria passing ✓
  - All tests passing (unit, integration, E2E, load) ✓
  - Performance targets met (<200ms, <1s) ✓
  - Security review completed ✓
  - Documentation complete ✓
  - Team sign-off ✓

**Phase 7 Acceptance Criteria**:
- ✓ Zero linting errors
- ✓ Zero type checking errors
- ✓ Security scan: low/no vulnerabilities
- ✓ Performance: <200ms p95 all endpoints
- ✓ 100% test pass rate
- ✓ No Phase II/III/IV regressions
- ✓ Complete documentation
- ✓ Ready for production

---

## Task Dependencies & Critical Path

```
T001-T006: Setup & Database (blocking all)
    ↓
T007-T015: Core Services (blocking API phase)
    ↓
T016-T030: API & Kafka (blocking testing)
    ↓
T031-T045: Testing (blocking Kubernetes)
    ↓
T046-T054: Kubernetes & Minikube (blocking OCI)
    ↓
T055-T059: OCI Deployment [Optional]
    ↓
T060-T064: Final Validation
```

**Critical Path (13 days minimum)**:
1. Database migration + ORM (T001-T006): 1 day
2. Core services (T007-T015): 3 days
3. API endpoints (T016-T030): 2 days
4. Testing (T031-T045): 3 days
5. Kubernetes (T046-T054): 2 days
6. OCI (T055-T059) [optional]: 2 days
7. Validation (T060-T064): 1 day

**Parallel Opportunities**:
- Services (T007-T012) can run in parallel (different files)
- API endpoints (T016-T027) can run in parallel (different stories)
- Unit tests (T031-T034) can run in parallel
- Integration tests (T035-T039) can run in parallel
- Dockerfiles & K8s manifests (T046-T050) can run in parallel

---

## Implementation Strategy

### MVP Scope (Days 1-10)
**Minimum Viable Product**: Core recurring + reminders + search
- T001-T015: Database + Services (5 days)
- T016-T030: API + Kafka (2 days)
- T031-T045: Testing (3 days)

**Sufficient for Phase V completion**, all 65+ acceptance criteria met.

### Full Scope (Days 1-14)
**Add**: Priority, Tags, OCI deployment
- Everything above plus T046-T059, T060-T064

### Optional Enhancements (Future)
- Advanced natural language parsing (parse "next Tuesday at 3pm")
- SMS reminders (add Twilio integration)
- Mobile app support (native iOS/Android)
- Analytics dashboard

---

## Task Execution Order

1. **Week 1**:
   - Days 1-2: T001-T015 (Setup + Services)
   - Days 3-4: T016-T030 (API + Kafka)
   - Days 5: T031-T045 (Testing begins)

2. **Week 2**:
   - Days 6-7: T031-T045 (Testing continues)
   - Days 8-10: T046-T054 (Kubernetes)
   - Days 11-12: T055-T059 (OCI, optional)
   - Days 13-14: T060-T064 (Validation)

---

## Success Metrics

| Metric | Target | Status |
|--------|--------|--------|
| All unit tests passing | 60+ tests | ⏳ To run |
| All integration tests passing | 10+ tests | ⏳ To run |
| API response time (p95) | <200ms | ⏳ To verify |
| Kafka latency | <1s | ⏳ To verify |
| Search latency | <200ms | ⏳ To verify |
| Code coverage | >80% | ⏳ To measure |
| Uptime (chaos test) | 99.9% | ⏳ To verify |
| Acceptance criteria | 65+ passing | ⏳ To verify |
| Phase II/III regressions | 0 | ⏳ To test |

---

## Files Summary

**Total New Files**: 40+
- Backend services: 8 files
- API routes: 4 files
- Schemas: 3 files
- Tests: 15 files
- Infrastructure: 8 files
- Documentation: 3 files

**Total New Lines of Code**: 3000+
- Backend: ~1500 lines
- Tests: ~1500 lines

**Total Documentation**: 1000+ lines

---

**Tasks Ready for Execution** ✅

All 73 tasks defined and ready to implement (64 original + 9 new monitoring/security/latency tasks).

**Task Distribution**:
- Phase 1 (Setup): T001-T006 (6 tasks)
- Phase 2 (Services): T007-T015 (9 tasks)
- Phase 3 (API): T016-T030 (15 tasks)
- Phase 4 (Testing): T031-T045 (15 tasks)
- Phase 5 (Kubernetes): T046-T054 (9 tasks)
- Phase 6A (Monitoring): T056A-T056D (4 tasks) **[NEW]**
- Phase 6B (Security): T057A-T057D (4 tasks) **[NEW]**
- Phase 6C (Latency): T058 (1 task) **[NEW]**
- Phase 6 (OCI): T055, T056-T059 (5 tasks)
- Phase 7 (Final): T060-T064 (5 tasks)

Start with T001 (Setup) on Day 1; integrate monitoring/security tasks concurrent with Phase 5 deployment.

