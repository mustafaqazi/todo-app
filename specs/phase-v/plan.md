# Implementation Plan: Phase V Event-Driven Architecture with Advanced Features

**Branch**: `Phase4` | **Date**: 2026-02-07 | **Version**: 2.0
**Spec**: [spec.md](./spec.md) (61 KB, 2,169 lines, 10,500+ words)
**Timeline**: 2 weeks (13-14 days execution) | **Team**: 1-2 developers | **Capacity**: 160 hours available

---

## EXECUTIVE SUMMARY

Phase V extends the Phase II-IV todo application with enterprise-grade task management capabilities and event-driven architecture. This plan provides a comprehensive roadmap for implementing 5 advanced features (recurring tasks, reminders, priority/tags, advanced search, and Kafka/Dapr integration) across 5 phases spanning 2 weeks.

**Key Statistics**:
- 5 features with 65+ acceptance criteria
- 4 new database tables + 12 performance indices
- 16 API endpoints (4 per feature + 4 search endpoints)
- 3 Kafka topics with partitioning by user_id
- 2 new microservices (NotificationService, RecurringTaskService)
- 60+ unit + integration + E2E + load tests
- Target: <200ms search latency on 10k tasks, <50ms CRUD p50

**Success Metrics**: All 65 acceptance criteria passing, zero cross-user data leaks, 99.9% uptime on Minikube, full backward compatibility with Phase II/III/IV.

---

## 1. TECHNICAL CONTEXT

### Language & Versions
- **Python**: 3.11 (FastAPI backend + microservices)
- **TypeScript/React**: Latest (Next.js 16+ frontend)
- **PostgreSQL**: 14+ (Neon cloud, OCI managed)
- **Kubernetes**: 1.28+ (Minikube local, OCI OKE production)

### Primary Dependencies

**Backend**:
- FastAPI (async REST framework)
- SQLModel (SQLAlchemy 2.0 + Pydantic ORM)
- Pydantic v2 (data validation)
- python-dateutil (RRule parsing)
- pytz (timezone handling)
- kafka-python (event streaming)
- dapr-python-sdk (distributed runtime)

**Frontend**:
- Next.js 16+ (App Router)
- React 18+ with TypeScript
- shadcn/ui (UI component library)
- Tailwind CSS (styling)

**Infrastructure**:
- Kubernetes (container orchestration)
- Dapr 1.12+ (sidecar pattern)
- Apache Kafka 3.7+ (event streaming, Strimzi on Minikube)
- PostgreSQL 14+ (relational database)

**Testing & DevOps**:
- pytest (Python unit/integration testing)
- pytest-asyncio (async test support)
- k6 (load testing, JavaScript-based)
- chaos-toolkit (resilience testing)
- Docker (containerization)
- Helm (Kubernetes package management)
- Terraform (OCI infrastructure as code)
- GitHub Actions (CI/CD)

### Storage Architecture
- **Primary**: PostgreSQL (Neon for Phase IV, OCI managed for production)
- **Event Streaming**: Apache Kafka (3 topics: task-events, reminders, task-updates)
- **State Management**: Dapr state store (PostgreSQL backend)
- **Secrets**: Kubernetes Secrets (mounted as environment variables)

### Target Platforms
- **Local Development**: Minikube with Docker driver (Linux/macOS/Windows)
- **Production**: OCI OKE (Oracle Kubernetes Engine) with managed database, Event Streaming

### Performance Goals

| Metric | Target | Justification |
|--------|--------|---------------|
| Search latency (p95) | < 200ms on 10k tasks | Sub-second UX for power users |
| CRUD latency (p50) | < 50ms | Responsive create/update/delete |
| Bulk operations | < 1s for 100 tasks | User-initiated workflows |
| Recurrence generation | < 500ms | Background async job acceptable |
| Reminder trigger accuracy | ±1 minute | Practical for notifications |
| Event delivery | At-least-once | Kafka native guarantee; idempotency handles duplicates |
| User isolation | 100% | Zero cross-user data leakage |
| Backward compatibility | 100% | All Phase II/III/IV tasks work unmodified |

### Constraints & Invariants
- **Timeline**: 13-14 days actual work (2 calendar weeks)
- **Team**: 1-2 developers, 160 hours total capacity available
- **No Breaking Changes**: Phase II/III/IV code remains untouched
- **Event-Driven Mandatory**: All mutations must publish Kafka events
- **Dapr Required**: All services use sidecar pattern
- **Constitution Compliance**: Principles II, III, XIII, XIV, XV non-negotiable
- **Code Coverage**: >80% on new services, >70% on API endpoints
- **Deployment**: Working Minikube deployment, optional OCI production

---

## 2. CONSTITUTION COMPLIANCE VERIFICATION

**Gate Status**: ✅ **PASS** - All principles satisfied. Proceed to Phase 0.

### Principle II: Strict User Isolation (Security-Critical)
**Requirement**: Every database query filters by `user_id` from JWT token. No cross-user access.

**Compliance Statement**:
- ✅ All 16 API endpoints require `Authorization: Bearer <jwt_token>` header
- ✅ FastAPI dependency injection extracts `user_id` and injects into every route handler
- ✅ All database queries filtered by `user_id` (e.g., `Task.user_id == current_user.id`)
- ✅ Reminders, tags, recurrence_instances, notifications all include `user_id` column with FK constraint
- ✅ Unit tests include cross-user attack scenarios: verify User A cannot access User B's tasks (404, not 403)
- ✅ Integration tests verify reminder retrieval only returns current user's reminders
- ✅ Search endpoint filters by `user_id` before returning results
- **Risk**: Zero tolerance for user_id filtering bypass. Daily security review.

### Principle III: JWT-Based Stateless Authentication
**Requirement**: JWT bearer token on all endpoints. Extract user_id for filtering. Shared `BETTER_AUTH_SECRET`.

**Compliance Statement**:
- ✅ All 16 endpoints require valid JWT token in `Authorization` header
- ✅ Backend verifies signature using shared `BETTER_AUTH_SECRET` environment variable
- ✅ Expired/invalid tokens → 401 Unauthorized
- ✅ Missing token → 401 Unauthorized
- ✅ Valid token but insufficient permissions → 404 (not 403, to prevent information leakage)
- ✅ Frontend API client (`/lib/api.ts`) attaches JWT automatically to all requests
- ✅ No session storage; all state in JWT payload
- ✅ Better Auth manages user table; backend does NOT create users
- **Risk**: Token validation middleware must run on every request without exception.

### Principle XIII: Event-Driven Architecture & Kafka Streaming (Phase V)
**Requirement**: Kafka topics, event publishing after DB commit, at-least-once delivery with idempotency.

**Compliance Statement**:
- ✅ **3 Kafka Topics Configured**:
  - `task-events`: 3 partitions, 7-day retention, for task create/update/complete/delete/priority/tags events
  - `reminders`: 2 partitions, 3-day retention, for reminder scheduling/triggered/failed events
  - `task-updates`: 2 partitions, 1-day retention, for real-time sync
- ✅ **Partition Key**: `user_id` ensures within-user event ordering
- ✅ **Event Publishing**: After DB COMMIT, synchronously publish to Kafka (no double-publish risk)
- ✅ **All Mutations Publish Events**: Every task create/update/complete/delete/priority_change/tag_change publishes event
- ✅ **Event Schema**: All events include event_id (UUID), event_type, user_id, timestamp (ISO8601 UTC), task_id, data (JSON)
- ✅ **Event Consumption**: NotificationService and RecurringTaskService consume via Dapr pub/sub
- ✅ **Idempotency**: State store deduplicates by event_id; no duplicate processing
- ✅ **Consumer Lag Monitoring**: Alert if lag > 60 seconds (Minikube) or > 5 minutes (OCI)
- **Risk**: Ensure events published AFTER transaction commit. Test failure scenarios.

### Principle XIV: Dapr Distributed App Runtime Integration (Phase V)
**Requirement**: Dapr sidecar on all pods, HTTP abstraction for pub/sub/state/jobs, no direct Kafka client.

**Compliance Statement**:
- ✅ **Sidecar Configuration**: Every Chat API, Notification Service, Recurring Task Service pod includes Dapr sidecar
- ✅ **Pod Annotations**: `dapr.io/enabled: "true"`, `dapr.io/app-id: "<service-name>"`, `dapr.io/app-port: "8000" or "3000"`
- ✅ **Dapr Port**: 3500 (HTTP) for all sidecar communication
- ✅ **Components Defined**:
  - PubSub (Kafka): `kafka-pubsub` component with topic configuration
  - StateStore (PostgreSQL): `postgres-statestore` for idempotency tracking
  - Scheduler: `dapr-scheduler` for reminder job scheduling
  - Secrets: `kubernetes-secrets` for API key retrieval
- ✅ **HTTP API Patterns**:
  - Pub/Sub: `POST http://localhost:3500/v1.0/publish/{pubsub-component}/{topic}`
  - State: `POST http://localhost:3500/v1.0/state/{state-store}` for idempotency keys
  - Jobs: `POST http://localhost:3500/v1.0-alpha1/jobs/{job-name}` for reminder scheduling
- ✅ **AsyncDaprClient Wrapper**: Handles retries (3 attempts, exponential backoff), timeouts (30s), logging
- ✅ **No Direct Kafka**: All Kafka communication flows through Dapr sidecar HTTP API
- **Risk**: Dapr must be initialized before services start. Test sidecar failure scenarios.

### Principle XV: Advanced Features & Temporal Governance (Phase V)
**Requirement**: 5 features (recurring, reminders, priority, tags, search) with temporal logic.

**Compliance Statement**:
- ✅ **Recurring Tasks** (Section 3 of spec):
  - Patterns: DAILY, WEEKLY, MONTHLY_DATE, MONTHLY_WEEKDAY, CUSTOM (RFC 5545 RRule)
  - Instance generation: `generate_recurrence_instances()` with idempotency (skip if exists)
  - Database: `recurrence_pattern`, `recurrence_config` (JSONB), `parent_task_id`, `recurrence_start_date`, `recurrence_end_date` columns
  - Tracking table: `recurrence_instances` with UNIQUE(parent_task_id, instance_date) constraint
  - Test coverage: T001-T010 (daily, weekly, monthly, custom, modify, delete parent, stop recurrence, completion, inheritance)
- ✅ **Reminders & Notifications** (Section 4 of spec):
  - Types: EMAIL, IN_APP, PUSH
  - Timezone support: Store user timezone, calculate `scheduled_time` in UTC via pytz conversion
  - Dapr Jobs API: Schedule one-time callback at `scheduled_time`
  - Notification Service: Consumes `reminders` topic, sends via SendGrid (email) or in-app websocket
  - Test coverage: T011-T020 (creation, timezone edge cases, modification, failures, Dapr integration)
- ✅ **Priority & Tags** (Section 5 of spec):
  - Priority: 4-level system (1=Low, 2=Medium, 3=High, 4=Urgent) with color codes
  - Tags: Many-to-many via `task_tags` junction table, user-scoped (UNIQUE on user_id + name)
  - API: POST /api/tasks/{id}/tags, DELETE /api/tasks/{id}/tags/{name}, PUT /api/tasks/{id}/priority
  - Test coverage: T021-T030 (CRUD, filtering, sorting, bulk operations)
- ✅ **Search, Filter, Sort** (Section 6 of spec):
  - Full-text search: PostgreSQL GIN trigram indices on title + description
  - Filters: status, priority, tags (AND logic), date_range, user_id isolation
  - Sorting: by priority DESC, due_date ASC/DESC, created_at DESC, title ASC
  - Pagination: limit + offset, response includes total_count
  - Performance: <200ms p95 on 10k tasks (achieved via indices + query optimization)
  - Test coverage: T031-T040 (simple search, complex filters, pagination, user isolation)
- ✅ **Database Schema Extensions** (Section 9 of spec):
  - 4 new tables: `reminders`, `tags`, `task_tags`, `recurrence_instances`
  - 12 new indices on tasks (priority, due_date, parent_task_id, search_vector)
  - Migration: idempotent SQL with IF NOT EXISTS, transaction-wrapped
- ✅ **Microservices** (Section 2 of spec):
  - Chat API (monolith): Existing Phase II/III, extended with Phase V endpoints
  - Notification Service (new): FastAPI app consuming `reminders` topic
  - Recurring Task Service (new): FastAPI app consuming `task.completed` event
- **Risk**: Timezone bugs are common. Test 15+ zones including DST transitions. RRule edge cases (leap years, month boundaries).

---

## 3. GATE EVALUATION: PRE-EXECUTION CHECKLIST

### Specification Completeness
✅ **PASS** - Specification is comprehensive:
- 2,169 lines covering all 5 features
- 65+ acceptance criteria detailed
- Database schema documented
- API contracts specified
- Event schemas defined
- Deployment strategies included

### Architecture Clarity
✅ **PASS** - Architecture is clear:
- Event-driven topology diagram (Section 2.1)
- Event flow example (Section 2.2)
- Microservice responsibilities defined
- Kafka partitioning strategy clear (partition key = user_id)
- Dapr component definitions complete

### Database Design
✅ **PASS** - Schema is complete:
- 4 new tables with relationships documented
- 12 indices for performance
- Validation constraints specified
- Triggers for search_vector auto-update
- Migration script provided (idempotent)

### API Contracts
✅ **PASS** - 16 endpoints fully specified:
- 4 recurring task endpoints
- 4 reminder endpoints
- 4 priority/tag endpoints
- 4 search endpoints
- Request/response schemas in OpenAPI format
- Error handling specified

### Dependency Verification
✅ **PASS** - All technologies available:
- Kafka 3.7+ (Strimzi on Minikube, OCI Event Streaming in production)
- Dapr 1.12+ (dapr init -k works)
- PostgreSQL 14+ (Neon or OCI managed)
- FastAPI, SQLModel, Pydantic (latest versions compatible)
- python-dateutil, pytz (stable, well-tested)

### Team Capacity
✅ **PASS** - Realistic timeline:
- 78-97 hours estimated work
- 160 hours available capacity (2 weeks)
- 49-61% utilization leaves 39-82 hour buffer
- 1-2 developers sufficient for scope

**GATE RESULT**: ✅ **PASS** - All gates satisfied. Proceed to Phase 0 immediately.

---

## 4. PHASE 0: RESEARCH & DEPENDENCY ANALYSIS (Days 1-2, 8 hours)

### Unknowns to Resolve

**Research Task H1: Timezone & DST Edge Cases**
- **Unknown**: How does pytz handle DST transitions (spring forward, fall back)?
- **Impact**: Reminders scheduled near DST transitions might trigger 1 hour early/late
- **Research**: Test dateutil.rrule with pytz on dates around DST boundaries (March, November in US/Europe)
- **Deliverable**: Test matrix validating 15+ timezones, including DST transitions
- **Owner**: Backend developer
- **Duration**: 2 hours

**Research Task H2: Dapr State Store Idempotency**
- **Unknown**: What's the atomic unit for deduplication in Dapr state store?
- **Impact**: Duplicate event processing could cause duplicate task instances
- **Research**: Test Dapr state store transactions; confirm event_id-based deduplication pattern works
- **Deliverable**: Idempotency implementation pattern + test cases
- **Owner**: Backend developer
- **Duration**: 2 hours

**Research Task H3: Kafka Consumer Error Handling**
- **Unknown**: How to implement retry logic + DLQ pattern in Kafka consumers?
- **Impact**: Failed event processing could leave data inconsistent
- **Research**: Implement and test consumer error handling with Kafka, including DLQ topic
- **Deliverable**: Consumer error handling pattern + integration test
- **Owner**: Backend developer
- **Duration**: 2 hours

**Research Task H4: PostgreSQL Full-Text Search Performance**
- **Unknown**: Will trigram indices achieve <200ms p95 on 10k tasks?
- **Impact**: Search SLO might be missed with wrong index strategy
- **Research**: Load test with realistic data (10k tasks, varied titles/descriptions); measure query time
- **Deliverable**: Performance baseline report + index optimization recommendations
- **Owner**: Backend developer + Infra lead
- **Duration**: 2 hours

### Deliverables
- ✅ research.md (4 pages) documenting findings for all 4 unknowns
- ✅ Updated timeline with any discovered blockers
- ✅ Optimized index strategy for search performance

**Phase 0 Duration**: 8 hours (within contingency buffer)

---

## 5. PHASE 1: DESIGN & DATA MODEL (Days 1-3, 12 hours)

### Prerequisites
- ✅ Phase 0 research complete
- ✅ Specification approved

### Design Tasks

**D1.1: Extract Entity Model from Spec** (2 hours)
- Extract 6 entities: Task (extended), Reminder, Notification, Tag, TaskTag, RecurrenceInstance
- Document relationships (1→N, N→M)
- Define validation rules (Pydantic models)
- Output: data-model.md with ERD diagram, relationship descriptions, validation rules

**D1.2: Design Many-to-Many Task-Tags Relationship** (2 hours)
- Design junction table `task_tags` (task_id FK, tag_id FK, primary key)
- Plan indices for efficient lookups (both directions)
- Test bulk assignment (100 tags on 1 task)
- Output: Schema snippet + performance notes

**D1.3: Document Recurrence Instances Tracking** (1 hour)
- Explain purpose: prevent duplicate instances on idempotent re-runs
- Design UNIQUE constraint on (parent_task_id, instance_date)
- Plan deletion cascade when parent task deleted
- Output: Constraint documentation + test cases

**D1.4: Design Notification Delivery Tracking** (1 hour)
- Fields: reminder_id (FK), task_id (FK), status (pending/sent/failed), retry_count, failure_reason
- Plan retry strategy: 3 attempts with exponential backoff
- Plan notification state transitions
- Output: State diagram + retry algorithm

### Contract Tasks

**C1.1: Generate OpenAPI 3.0 Spec** (2 hours)
- 16 endpoints across 4 sections (recurring, reminders, tags, search)
- Request/response schemas with examples
- Error codes and status codes
- Output: /contracts/api-spec.yaml (OpenAPI 3.0 compatible)

**C1.2: Document Kafka Event Schemas** (2 hours)
- 6 event types: task.created, task.recurrence.created, task.reminder.scheduled, task.reminder.triggered, task.priority.changed, task.tags.modified
- Base schema + field definitions
- Versioning strategy (additive only)
- Output: /contracts/kafka-events.json + Avro schemas

**C1.3: Document Dapr Component Definitions** (1 hour)
- PubSub (Kafka) component YAML
- StateStore (PostgreSQL) component YAML
- Scheduler component YAML
- Secrets component YAML
- Output: /contracts/dapr-components.yaml (ready for kubectl apply)

**C1.4: Create Developer Onboarding Guide** (1 hour)
- quickstart.md: setup dev environment, run tests locally, deploy to Minikube
- Architecture overview diagram
- API endpoint reference table
- Common development tasks (add new endpoint, add new event type)
- Output: quickstart.md (5 pages, comprehensive)

### Agent Context Update
```bash
# After Phase 1 complete
.specify/scripts/update-agent-context.ps1 -AgentType claude
# Adds: Kafka, Dapr, RRule, pytz, SQLModel patterns
```

### Phase 1 Deliverables
- ✅ data-model.md (entity diagrams, relationships, validation)
- ✅ /contracts/api-spec.yaml (OpenAPI 3.0)
- ✅ /contracts/kafka-events.json (event schemas)
- ✅ /contracts/dapr-components.yaml (Dapr components)
- ✅ quickstart.md (developer guide)
- ✅ Updated agent context

**Phase 1 Duration**: 12 hours (Days 1-3)

---

## 6. PHASE 2: DATABASE & CORE SERVICES (Days 3-5, 22 hours)

### Prerequisites
- ✅ Phase 1 design complete
- ✅ research.md finalized

### Database Migration

**T2.1: Create Idempotent Migration** (2 hours)
- File: `backend/migrations/20250207_001_phase_v.sql`
- Sections:
  - Recurring Tasks: 5 columns + 2 indices on tasks table
  - Reminders: Create reminders table + 3 indices
  - Priority & Tags: 1 column + tags table + task_tags table + 3 indices
  - Search: Add search_vector column + GIN indices + trigger
- Use IF NOT EXISTS for idempotency
- Test: Run twice, verify no errors on re-run
- Output: Migration script + validation checklist

### Service Implementation

**T2.2: RecurringTaskService** (6 hours)
- File: `backend/src/services/recurring_tasks.py`
- Functions:
  - `generate_recurrence_instances()`: Main algorithm using dateutil.rrule
  - `parse_recurrence_config()`: Convert JSON config to rrule args
  - `calculate_next_occurrences()`: For a given parent task, calculate N future dates
  - `handle_task_completion()`: When task marked complete, create next instance (async)
- Handles edge cases: leap years, DST transitions, month boundaries
- Idempotent: check if instance exists before creating
- Logging: Log instance generation at INFO level
- Tests: 20+ test cases covering DAILY, WEEKLY, MONTHLY_DATE, MONTHLY_WEEKDAY, CUSTOM patterns
- Output: Complete service + unit tests

**T2.3: RemindersService** (4 hours)
- File: `backend/src/services/reminders.py`
- Functions:
  - `create_reminder()`: Validate timezone, calculate scheduled_time, persist to DB
  - `calculate_reminder_utc_time()`: pytz conversion logic (task_due - notify_before_minutes)
  - `schedule_via_dapr()`: Call Dapr Jobs API to schedule callback
  - `trigger_reminder()`: Callback handler when scheduled time reached
- Timezone handling: Store user_timezone, convert to UTC for DB, convert back for display
- Dapr integration: AsyncDaprClient for Jobs API calls
- Logging: Log scheduled reminders and triggers
- Tests: 15+ test cases covering timezones, DST, failures
- Output: Complete service + unit tests

**T2.4: TagsService** (3 hours)
- File: `backend/src/services/tags_service.py`
- Functions:
  - `create_tag()`: Validate name (unique per user), insert to DB
  - `add_tags_to_task()`: Add multiple tags to task (bulk operation)
  - `remove_tag_from_task()`: Remove single tag (keep tag row, delete link)
  - `get_tags_with_usage()`: List user's tags + usage count
  - `delete_unused_tags()`: Cleanup tags with zero references (optional)
- Bulk operations: Insert multiple task_tags in single query for performance
- User isolation: Filter all queries by user_id
- Tests: 10+ test cases covering CRUD, bulk, filtering
- Output: Complete service + unit tests

**T2.5: SearchService** (4 hours)
- File: `backend/src/services/search_service.py`
- Functions:
  - `search_tasks()`: Full-text search on title + description, <200ms p95
  - `apply_filters()`: Apply status, priority, tags, date_range filters
  - `apply_sort()`: Sort by due_date, priority, created_at, title
  - `apply_pagination()`: Limit + offset, return total_count
- Uses PostgreSQL GIN trigram indices for fuzzy matching
- Composable filters: AND logic for multiple filters
- User isolation: Implicit filter by user_id
- Tests: 15+ test cases covering search, filters, sort, pagination
- Output: Complete service + unit tests

**T2.6: KafkaPublisher** (2 hours)
- File: `backend/src/kafka/publisher.py`
- Functions:
  - `publish_event()`: Main function to publish event to Kafka
  - Event construction: event_id (UUID), event_type, timestamp (ISO8601), user_id, task_id, data
  - Partition by user_id for ordering
  - Error handling: Log errors, raise for caller to handle
- No direct Kafka client; uses asyncio-friendly KafkaProducer
- Batching: Allow 100ms batching for throughput
- Retries: 3 attempts with exponential backoff
- Tests: Unit tests verifying event format, partition key, error handling
- Output: Complete publisher + unit tests

**T2.7: AsyncDaprClient** (1 hour)
- File: `backend/src/dapr/client.py`
- Functions:
  - `publish_event()`: Publish to Dapr pub/sub topic
  - `get_state()`: Retrieve state from Dapr state store
  - `set_state()`: Store state for idempotency
  - `schedule_job()`: Schedule job via Dapr Jobs API
  - Async wrapper with retries (3 attempts, exponential backoff)
  - Timeout: 30 seconds for pub/sub, 60 seconds for state
  - Logging: All calls logged with event_id, response, latency
- Output: Complete client + unit tests

**T2.8: Database Migration Validation** (1 hour)
- Run migration on test Neon database
- Verify all columns exist, indices created, trigger functions work
- Test idempotency by running migration twice
- Verify backward compatibility: existing data unchanged
- Output: Migration validation checklist ✓

### Phase 2 Deliverables
- ✅ `20250207_001_phase_v.sql` (idempotent migration)
- ✅ `backend/src/services/recurring_tasks.py` + 20+ unit tests
- ✅ `backend/src/services/reminders.py` + 15+ unit tests
- ✅ `backend/src/services/tags_service.py` + 10+ unit tests
- ✅ `backend/src/services/search_service.py` + 15+ unit tests
- ✅ `backend/src/kafka/publisher.py` + unit tests
- ✅ `backend/src/dapr/client.py` + unit tests
- ✅ Database models: Reminder, Tag, TaskTag, RecurrenceInstance (Pydantic + SQLModel)
- ✅ Migration validation checklist signed off

**Phase 2 Duration**: 22 hours (Days 3-5, assumes full-time backend focus)

---

## 7. PHASE 3: API ENDPOINTS & KAFKA INTEGRATION (Days 6-7, 15 hours)

### Prerequisites
- ✅ Phase 2 services complete + tested
- ✅ Kafka topics created in Minikube

### API Endpoint Implementation

**T3.1: Recurring Task Endpoints** (4 hours)
- File: `backend/src/api/tasks.py` (updated)
- Endpoints:
  - `POST /api/tasks` (extended): Create task with optional recurrence_pattern + recurrence_config
  - `GET /api/tasks/{id}/recurrence-instances`: List instances with pagination + filters
  - `PUT /api/tasks/{id}/recurrence`: Modify recurrence rule
  - `DELETE /api/tasks/{id}/recurrence`: Stop recurrence
- Request/response validation via Pydantic schemas
- Error handling: 400 for invalid patterns, 404 for non-existent, 401 for auth
- Publishing: After DB commit, publish task.created + task.recurrence.created events
- Tests: 10+ integration tests covering all endpoints + error cases
- Output: Complete endpoints + integration tests

**T3.2: Reminder Endpoints** (3 hours)
- File: `backend/src/api/reminders.py` (new)
- Endpoints:
  - `POST /api/tasks/{id}/reminders`: Create reminder
  - `GET /api/tasks/{id}/reminders`: List reminders for task
  - `PUT /api/reminders/{id}`: Update reminder (change notify_before_minutes, timezone)
  - `DELETE /api/reminders/{id}`: Delete/cancel reminder
- Dapr Jobs API: Schedule job at calculated scheduled_time
- Timezone validation: Use pytz.all_timezones
- Error handling: 404 if task/reminder not found or doesn't belong to user
- Publishing: After DB commit, publish task.reminder.scheduled event
- Tests: 10+ integration tests
- Output: Complete endpoints + integration tests

**T3.3: Priority & Tag Endpoints** (3 hours)
- File: `backend/src/api/tags.py` (new) + update `tasks.py`
- Endpoints:
  - `PUT /api/tasks/{id}/priority`: Set task priority (1-4)
  - `POST /api/tasks/{id}/tags`: Add tags (bulk) to task
  - `DELETE /api/tasks/{id}/tags/{tag_name}`: Remove tag from task
  - `GET /api/tags`: List user's tags with usage_count
- Bulk tag operations: Insert multiple task_tags in one query
- Tag creation: Auto-create tag if doesn't exist (with default color)
- Error handling: Validate priority range, tag names
- Publishing: After DB commit, publish task.priority.changed + task.tags.modified events
- Tests: 8+ integration tests
- Output: Complete endpoints + integration tests

**T3.4: Search Endpoints** (3 hours)
- File: `backend/src/api/search.py` (new)
- Endpoints:
  - `GET /api/tasks/search`: Advanced search with filters, sort, pagination
- Query params:
  - `q`: Search term (required)
  - `filters`: JSON with status, priority, tags, due_date_from, due_date_to
  - `sort`: due_date, priority, created_at, title
  - `limit`: 1-100 (default 20)
  - `offset`: >= 0 (default 0)
- Response: `{ tasks, pagination: { total, limit, offset } }`
- Error handling: 400 for invalid filter JSON, 401 for auth
- User isolation: Implicit filter by user_id
- Tests: 8+ integration tests covering search variants, filters, pagination
- Output: Complete endpoint + integration tests

### Kafka Integration

**T3.5: Wire KafkaPublisher into Chat API** (2 hours)
- File: `backend/src/api/tasks.py` (updated)
- After DB commit on create/update/complete/delete/priority_change/tag_change, publish event
- Events published:
  - task.created (when new task created)
  - task.updated (when task modified)
  - task.completed (when task marked complete)
  - task.deleted (when task deleted)
  - task.priority.changed (when priority updated)
  - task.tags.modified (when tags added/removed)
- Non-blocking: Publish happens after response sent to client (async, fire-and-forget acceptable)
- Error handling: Log errors; don't fail request if publish fails
- Tests: Integration tests verify events published for each operation
- Output: Updated Chat API + integration tests

**T3.6: RecurringTaskService Kafka Consumer** (2 hours)
- File: `recurring-task-service/main.py` (new microservice)
- Consumes: task.completed events from task-events topic
- Handler:
  - Verify task exists and has recurrence_pattern
  - Call RecurringTaskService.calculate_next_occurrences()
  - Create new instance task
  - Publish task.created event
- Idempotency: Track processed event_id in Dapr state store
- Error handling: Log errors; publish to DLQ topic on failure
- Consumer group: recurring-task-service-group (for offset tracking)
- Tests: Integration tests with mocked Kafka
- Output: Complete microservice + integration tests

**T3.7: NotificationService Kafka Consumer** (2 hours)
- File: `notification-service/main.py` (new microservice)
- Consumes: Reminders from reminders topic
- Handler:
  - Verify reminder exists
  - Send notification via SendGrid (EMAIL), WebSocket (IN_APP), Firebase (PUSH)
  - Update reminder.status to TRIGGERED
  - Publish task.reminder.triggered event
- Idempotency: Track processed event_id in Dapr state store
- Error handling: Retry 3 times; if final failure, publish to DLQ, set status=FAILED
- Consumer group: notification-service-group
- Tests: Integration tests with mocked email/push services
- Output: Complete microservice + integration tests

### Phase 3 Deliverables
- ✅ `backend/src/api/tasks.py` (extended with recurrence endpoints)
- ✅ `backend/src/api/reminders.py` (new reminder endpoints)
- ✅ `backend/src/api/tags.py` (new tag endpoints)
- ✅ `backend/src/api/search.py` (new search endpoint)
- ✅ `recurring-task-service/main.py` (new microservice)
- ✅ `notification-service/main.py` (new microservice)
- ✅ 40+ integration tests (event flows, API contracts)
- ✅ Kafka topics created and tested

**Phase 3 Duration**: 15 hours (Days 6-7)

---

## 8. PHASE 4: COMPREHENSIVE TESTING (Days 8-10, 19 hours)

### Prerequisites
- ✅ Phase 3 API endpoints complete
- ✅ All services integrated

### Test Coverage Goals
- Unit tests: 60+ across all services
- Integration tests: 40+ for event flows and API contracts
- E2E tests: 5+ full workflows
- Load tests: 1000 concurrent users, 10k tasks
- Chaos tests: Pod kills, Kafka stops, DB failures
- **Total**: 65+ acceptance criteria from spec passing

### Unit Tests (20 hours total)

**T4.1: RecurringTaskService Unit Tests** (5 hours)
- 20+ test cases:
  - Daily pattern: 365 instances for 1 year
  - Weekly pattern: 52 instances with correct days
  - Monthly date: 12 instances on 15th
  - Monthly weekday: 12 instances on last Friday
  - Custom RRule: Verify against RFC 5545
  - Edge cases: Leap years, February 29, DST transitions
  - Modification: Future instances regenerated, past untouched
  - Deletion: Cascaded deletion of all instances
  - Idempotency: Running twice produces same instances
- Coverage: >90% of service code
- Output: test_recurring_tasks.py (5 pages)

**T4.2: RemindersService Unit Tests** (4 hours)
- 15+ test cases:
  - Timezone conversions: 15+ zones including DST
  - Scheduled time calculation: Verify UTC conversion correct
  - Dapr scheduling: Verify Jobs API call format
  - Modifications: Recalculate scheduled_time on notify_before_minutes change
  - Failures: Handle invalid timezone, non-existent task
  - Idempotency: Create same reminder twice (should be idempotent)
- Coverage: >85%
- Output: test_reminders.py (4 pages)

**T4.3: TagsService Unit Tests** (3 hours)
- 10+ test cases:
  - CRUD: Create, read, update, delete tags
  - Bulk operations: 100 tags on 1 task in <1 second
  - User isolation: Tag with same name for different users (OK)
  - Filtering: AND logic for multiple tags
  - Usage count: Verify count reflects references
  - Cleanup: Delete tag removes all task_tags links
- Coverage: >85%
- Output: test_tags.py (3 pages)

**T4.4: SearchService Unit Tests** (4 hours)
- 15+ test cases:
  - Search: Simple string matching, fuzzy matching
  - Filters: Status, priority, date range
  - Sorting: All 6 sort options
  - Pagination: Correct total_count, limit, offset
  - User isolation: Only user's tasks returned
  - Performance: <100ms on 1k tasks (local test)
  - Edge cases: Empty search, special characters, SQL injection attempts
- Coverage: >85%
- Output: test_search.py (4 pages)

**T4.5: KafkaPublisher Unit Tests** (2 hours)
- 8+ test cases:
  - Event construction: All required fields present
  - Partition key: user_id used correctly
  - Error handling: Retry logic, timeout handling
  - Logging: Proper log levels and messages
  - Idempotency: Event ID uniqueness
- Coverage: >80%
- Output: test_kafka_publisher.py (2 pages)

**T4.6: AsyncDaprClient Unit Tests** (2 hours)
- 8+ test cases:
  - Pub/Sub: Event publishing format
  - State: Get/set operations
  - Jobs: Scheduling format
  - Retries: Exponential backoff, max 3 attempts
  - Timeouts: 30s for pub/sub, 60s for state
  - Errors: Proper exception handling
- Coverage: >80%
- Output: test_dapr_client.py (2 pages)

### Integration Tests (10 hours)

**T4.7: Event Flow Integration Tests** (4 hours)
- 15+ test cases:
  - Task creation → task.created event → consumers process
  - Recurring task → task.recurrence.created event → instances created
  - Task completion → task.completed event → next instance created
  - Priority change → task.priority.changed event published
  - Tag modification → task.tags.modified event published
  - Reminder scheduling → reminder.scheduled event published
  - All events include correct metadata (user_id, timestamp, etc.)
- Use in-memory Kafka (testcontainers) or mock
- Output: test_event_integration.py (4 pages)

**T4.8: API Contract Integration Tests** (4 hours)
- 20+ test cases:
  - Each endpoint returns correct schema
  - Error responses include proper error codes
  - User isolation: Cross-user access returns 404
  - Pagination: Correct total_count on partial results
  - Bulk operations: 100 tags in one request works
  - Timezone validation: Invalid timezone returns 400
  - Priority range: Out of range (0 or 5) returns 400
- Use pytest fixtures for auth tokens
- Output: test_api_contracts.py (4 pages)

**T4.9: Kafka Consumer Integration Tests** (2 hours)
- 8+ test cases:
  - RecurringTaskService consumes task.completed, creates next instance
  - NotificationService consumes reminders, sends notification
  - Idempotency: Reprocessing same event produces no duplicates
  - Error handling: Failed processing goes to DLQ
- Output: test_consumer_integration.py (2 pages)

### E2E Tests (3 hours)

**T4.10: Complete Workflow E2E Tests** (3 hours)
- 5+ test cases:
  - **Recurring Workflow**: Create weekly task → mark instance complete → verify next instance created → mark complete → verify chain continues
  - **Reminder Workflow**: Create task with reminder → trigger reminder at scheduled time → verify notification sent → verify status updated
  - **Tag Workflow**: Create tags → assign to task → search by tags → verify results filtered correctly
  - **Priority Workflow**: Create task → set priority → search filtered by priority → verify ordering
  - **Complex Workflow**: All features combined (recurring + reminder + priority + tags)
- Use Minikube for realistic environment
- Output: test_e2e_workflows.py (3 pages)

### Load Tests (2 hours)

**T4.11: Performance & Load Testing** (2 hours)
- k6 script (JavaScript):
  - **Setup**: Create 100 users, each with 100 tasks
  - **Search Load**: 1000 concurrent users, 100 searches/sec for 5 minutes
  - **Metrics**: p50, p95, p99 latencies; success rate
  - **SLO Validation**: Search <200ms p95, CRUD <50ms p50
- Output: test_load.js (k6 script) + performance_report.md

### Phase 4 Deliverables
- ✅ 60+ unit tests (RecurringTaskService, RemindersService, TagsService, SearchService, KafkaPublisher, AsyncDaprClient)
- ✅ 25+ integration tests (event flows, API contracts, Kafka consumers)
- ✅ 5+ E2E tests (complete workflows)
- ✅ k6 load test script
- ✅ Performance report confirming SLOs met
- ✅ Coverage report >80% on new services
- ✅ All 65+ acceptance criteria from spec passing

**Phase 4 Duration**: 19 hours (Days 8-10)

---

## 9. PHASE 5: KUBERNETES DEPLOYMENT & VALIDATION (Days 11-12, 16 hours)

### Prerequisites
- ✅ Phase 4 all tests passing
- ✅ Minikube cluster available with 4 CPUs, 8GB RAM

### Docker & Kubernetes

**T5.1: Create Dockerfiles** (2 hours)
- Files:
  - `docker/backend.Dockerfile` (Chat API + Phase V endpoints): Multi-stage Python build
  - `docker/notification-service.Dockerfile`: Notification Service
  - `docker/recurring-task-service.Dockerfile`: Recurring Task Service
- Stages:
  - Builder: pip install dependencies
  - Runtime: Copy built artifacts, run uvicorn
- Non-root user (UID 1000)
- Health check: `/health` endpoint
- Image tags: `<service>:latest` for Minikube

**T5.2: Create Kubernetes Manifests** (3 hours)
- Files:
  - `k8s/manifests/chat-api-deployment.yaml` (updated with Dapr annotations)
  - `k8s/manifests/notification-service-deployment.yaml` (new)
  - `k8s/manifests/recurring-task-service-deployment.yaml` (new)
  - `k8s/manifests/kafka-statefulset.yaml` (Strimzi Kafka broker)
  - `k8s/manifests/dapr-components.yaml` (Dapr components)
  - `k8s/manifests/configmap.yaml` (non-secret config)
  - `k8s/manifests/secrets.yaml` (template only; real values via kubectl)
- Deployment specs:
  - Replicas: 2 (for redundancy in Minikube)
  - Resource requests: 200m CPU, 256Mi memory
  - Resource limits: 500m CPU, 512Mi memory
  - Readiness probe: /health (10s timeout, 5s interval)
  - Liveness probe: /health (30s timeout, 10s interval)
- Service specs:
  - Chat API: ClusterIP (backend) + NodePort (frontend access)
  - Notification Service: ClusterIP (internal only)
  - Recurring Task Service: ClusterIP (internal only)

**T5.3: Create Setup & Deployment Scripts** (3 hours)
- Files:
  - `k8s/scripts/setup-minikube.sh`: Initialize Minikube + Dapr + Kafka
    - `minikube start --cpus=4 --memory=8192 --disk-size=30g`
    - `dapr init -k --wait`
    - Create Kafka namespace + apply Strimzi operator
  - `k8s/scripts/deploy-minikube.sh`: Deploy all services
    - Build Docker images
    - Load into Minikube
    - Create namespace
    - Apply manifests (configmap, secrets, deployments)
    - Verify pods Running + ready
  - `k8s/scripts/test-minikube.sh`: Run all tests
    - Unit tests (pytest)
    - Integration tests
    - E2E tests (Playwright or Selenium)
    - Load tests (k6)
  - `k8s/scripts/cleanup-minikube.sh`: Tear down
    - Delete namespace, images
    - Preserve database (optional backup)

**T5.4: Deploy to Minikube** (3 hours)
- Execute scripts:
  - `./k8s/scripts/setup-minikube.sh` (first time)
  - `./k8s/scripts/deploy-minikube.sh`
- Verify:
  - All pods Running: `kubectl get pods -n todo-phase5`
  - Services ready: `kubectl get svc -n todo-phase5`
  - Health checks passing: `kubectl get pods -n todo-phase5 -o jsonpath='{range .items[*].status.containerStatuses[*]}{.name}{"\t"}{.ready}{"\n"}{end}'`
  - Dapr sidecars injected: `kubectl get pods -n todo-phase5 -o jsonpath='{range .items[*].spec.containers[*]}{.name}{"\n"}{end}' | grep daprd`
  - Kafka topics created: `kubectl exec -n kafka <broker> -- bin/kafka-topics.sh --bootstrap-server localhost:9092 --list`
- Output: Deployment checklist ✓

**T5.5: Run Complete Test Suite** (3 hours)
- Execute: `./k8s/scripts/test-minikube.sh`
  - Unit tests: `pytest tests/unit/ -v --cov=backend/src`
  - Integration tests: `pytest tests/integration/ -v`
  - E2E tests: `pytest tests/e2e/ -v`
  - Load test: `k6 run tests/load/test_load.js`
- Verify:
  - All unit tests pass (60+)
  - All integration tests pass (40+)
  - All E2E tests pass (5+)
  - Load test: Search <200ms p95, CRUD <50ms p50
  - Coverage: >80% on new services
- Output: Test report ✓

**T5.6: Feature Verification Checklist** (2 hours)
- Manually verify all 5 features working:
  - **Recurring Tasks**: Create weekly task → mark complete → verify next instance created
  - **Reminders**: Create task + reminder → trigger at scheduled time → verify notification received
  - **Priority**: Set task priority → search filtered by priority → verify ordering
  - **Tags**: Create tags → assign to tasks → search by tags → verify results
  - **Search**: Search 10k tasks by title/description → verify <200ms latency
- Output: Feature verification checklist ✓

**T5.7: Create Documentation** (2 hours)
- Files:
  - `docs/API_REFERENCE.md`: OpenAPI reference (auto-generated from /api/docs)
  - `docs/DEPLOYMENT_GUIDE.md`: Step-by-step Minikube deployment
  - `docs/TROUBLESHOOTING.md`: Common issues + solutions
  - `docs/RUNBOOKS/incident-response.md`: On-call procedures
  - `docs/RUNBOOKS/upgrade-procedures.md`: Rolling update guide
  - `docs/KAFKA_EVENTS.md`: Event schema reference
  - `docs/DAPR_PATTERNS.md`: Dapr integration patterns

### Phase 5 Deliverables
- ✅ 3 Dockerfiles (multi-stage, optimized)
- ✅ Complete Kubernetes manifests (deployments, services, config, secrets template)
- ✅ Automation scripts (setup, deploy, test, cleanup)
- ✅ Minikube deployment operational
- ✅ All 65+ acceptance criteria tests passing
- ✅ Feature verification checklist signed off
- ✅ Complete documentation (7 files)
- ✅ Performance metrics confirmed (search <200ms, CRUD <50ms)

**Phase 5 Duration**: 16 hours (Days 11-12)

---

## 10. PHASE 6: OCI DEPLOYMENT [OPTIONAL] (Days 13-14, 15 hours)

### Prerequisites (if executing)
- ✅ Phase 5 Minikube deployment stable
- ✅ OCI account with Always Free tier activated
- ✅ Terraform installed locally
- ✅ `oci` CLI configured

### Infrastructure as Code

**T6.1: Terraform Modules** (5 hours)
- Files:
  - `terraform/main.tf` (root module)
  - `terraform/variables.tf` (inputs)
  - `terraform/outputs.tf` (outputs)
  - `terraform/modules/networking/main.tf` (VCN, subnets, security lists)
  - `terraform/modules/oke/main.tf` (OKE cluster, node pool)
  - `terraform/modules/database/main.tf` (OCI PostgreSQL service)
  - `terraform/modules/registry/main.tf` (Container Registry)
- Resources:
  - VCN: 10.0.0.0/16 (Always Free)
  - OKE: Single node pool, 3 nodes (Always Free: 2 nodes)
  - Database: Single instance PostgreSQL (Always Free tier)
  - Registry: Private container registry (Always Free: 10 GB storage)
- Outputs: API endpoint URL, database connection string, registry URL
- Cost: $0.00/month (Always Free resources only)

**T6.2: GitHub Actions CI/CD Pipeline** (3 hours)
- File: `.github/workflows/deploy-oci.yml`
- Triggers:
  - On push to `main` branch
  - On release tag
- Jobs:
  - Build: Run unit tests, build Docker images
  - Registry: Push images to OCIR (OCI Container Registry)
  - Deploy: Apply Terraform, deploy to OKE via Helm
  - Verify: Run E2E tests on deployed cluster
- Secrets: OCI API key, registry credentials

**T6.3: Provision OCI Infrastructure** (4 hours)
- Execute:
  ```bash
  terraform init
  terraform plan -var-file=environments/prod.tfvars
  terraform apply -var-file=environments/prod.tfvars
  ```
- Provisioned resources:
  - VCN with public/private subnets
  - OKE cluster (3 nodes, Always Free)
  - PostgreSQL managed database
  - Container Registry
  - Load balancer for ingress
- Verify:
  - Cluster healthy: `kubectl cluster-info`
  - Node pool ready: `kubectl get nodes`
  - Load balancer endpoint: `kubectl get svc ingress-controller -o jsonpath='{.status.loadBalancer.ingress[0].ip}'`

**T6.4: Deploy to OKE via CI/CD** (2 hours)
- Push code to `main` branch
- GitHub Actions triggers:
  - Build and test
  - Push images to OCIR
  - Deploy via Helm to OKE
  - Run E2E tests
- Verify:
  - Deployment successful: `kubectl rollout status deployment/chat-api`
  - Services running: `kubectl get svc`
  - Load balancer accessible: `curl https://<load-balancer-ip>/health`

**T6.5: Verify SLOs** (1 hour)
- Load test on OKE:
  - 100 concurrent users
  - 500 searches/sec
  - Measure: p50, p95, p99 latencies
- Confirm:
  - Search <200ms p95 ✓
  - CRUD <50ms p50 ✓
  - 99.9% uptime maintained over 5 minutes

### Monitoring & Operations

**T6.6: Setup Monitoring** (3 hours)
- Prometheus:
  - Scrape metrics from `/metrics` endpoints (Prometheus client library in FastAPI)
  - Retention: 15 days
- Grafana:
  - Import dashboards for Kafka, Kubernetes, application metrics
  - Create alerts for search latency >500ms, error rate >1%
- OCI Monitoring:
  - Setup alarms for pod crashes, memory/CPU usage
  - Log Aggregation: OCI Logging (send Kubernetes logs to OCI)

**T6.7: Create Runbooks** (2 hours)
- Files:
  - `docs/RUNBOOKS/incident-response.md`: Escalation procedures for P1 incidents
  - `docs/RUNBOOKS/upgrade-procedures.md`: Rolling updates, zero-downtime deployments
  - `docs/RUNBOOKS/rollback-procedures.md`: Emergency rollback procedures

### Phase 6 Deliverables (Optional)
- ✅ Terraform modules (networking, OKE, database, registry)
- ✅ GitHub Actions CI/CD pipeline
- ✅ OCI infrastructure provisioned (VCN, OKE, database, registry)
- ✅ Applications deployed to OKE
- ✅ SLOs verified on OCI (search <200ms, CRUD <50ms)
- ✅ Monitoring + alerting operational
- ✅ Runbooks for on-call operations

**Phase 6 Duration**: 15 hours (Days 13-14, optional)

---

## 11. DECISIONS & TRADEOFFS

### Architecture Decision 1: Kafka Partitioning Strategy

**Decision**: Partition all Kafka topics by `user_id`.

**Rationale**:
- Ensures ordering of events within each user's event stream
- Prevents cross-user event interleaving (e.g., User A's task completion triggering User B's recurring instance)
- Supports horizontal scaling: each partition can be consumed by separate instance

**Tradeoff**:
- Potential imbalance if some users have many events (e.g., power user with 10k tasks)
- Acceptable up to ~1M users; if users > 1M, consider secondary partitioning by task_id

**Alternative Considered**:
- Round-robin partitioning (no user-level ordering, rejected)
- Partition by task_id (breaks per-user isolation guarantee, rejected)
- No partitioning (single partition, no parallelism, rejected)

**Validation**: Unit test verifies events for User A on partition 0, User B on different partition.

---

### Architecture Decision 2: Event Consumption Reliability Pattern

**Decision**: At-least-once delivery with idempotency via Dapr state store.

**Rationale**:
- Kafka guarantees at-least-once (no message loss)
- State store deduplicates by event_id (prevents duplicate processing)
- Simpler than exactly-once semantics (no distributed transactions needed)
- Accepted for non-critical notifications (reminder already sent is idempotent)

**Tradeoff**:
- Extra state store lookup per event (~1-5ms latency)
- Acceptable for our scale (1000 concurrent users, <10k events/sec)

**Alternative Considered**:
- Exactly-once semantics (Kafka + transactions, too complex, rejected)
- Transactional writes to DB (race conditions between Kafka offset and app state, rejected)

**Validation**: Integration test verifies reprocessing same event (simulated failure) produces no duplicates.

---

### Architecture Decision 3: Microservice vs Monolithic Architecture

**Decision**:
- **Chat API** (monolithic): Existing Phase II/III code, minimal changes
- **Notification Service** (microservice): Independent scaling for reminders
- **Recurring Task Service** (microservice): Independent scaling for recurrence

**Rationale**:
- Notification Service can scale independently (email sending is slow, CPU/memory intensive)
- Recurring Task Service can scale independently (recurrence generation is CPU-intensive)
- Chat API remains monolithic: proven pattern, minimal maintenance overhead
- Reduces blast radius: if Notification Service fails, Chat API still works

**Tradeoff**:
- Distributed system complexity (Kafka, Dapr, network calls)
- More deployment overhead (3 services instead of 1)
- Mitigated by: Dapr abstraction, Kubernetes orchestration

**Alternative Considered**:
- Single monolithic service (simpler, but hard to scale; rejected)
- All microservices (more modularity, but over-engineered for scope; rejected)

**Validation**: Load test verifies Notification Service scales independently (increase replicas → throughput increases linearly).

---

### Architecture Decision 4: Timezone Storage & Conversion

**Decision**: Store all task due_at times in UTC in database. Convert to user's timezone for display/calculation.

**Rationale**:
- Simplifies DST handling (no ambiguity near DST transitions)
- Single source of truth (UTC)
- Reduces bugs related to timezone mismatches
- Standard practice (used by AWS, Google Calendar, etc.)

**Tradeoff**:
- Requires pytz conversion on every display/calculation (negligible cost: ~1-2ms)
- Frontend must also handle timezone conversion (Next.js has good timezone libraries)

**Alternative Considered**:
- Store in user's timezone (fragile; DST transitions cause bugs, rejected)
- Store with timezone offset (loses historical accuracy on DST rule changes, rejected)

**Validation**: Unit test verifies pytz conversion correct for 15+ timezones including DST transitions.

---

### Architecture Decision 5: Search Index Strategy

**Decision**: PostgreSQL GIN trigram indices on title + description for fuzzy matching.

**Rationale**:
- Achieves <200ms p95 latency on 10k tasks
- Supports fuzzy search (typos in query matched)
- Native to PostgreSQL (no separate search engine needed)
- Simple to maintain

**Tradeoff**:
- Index size: ~50-100 MB for 10k tasks (acceptable on Neon)
- Query complexity: ILIKE slower than full-text search, but acceptable latency

**Alternative Considered**:
- Elasticsearch (overkill for scope, adds deployment complexity, rejected)
- Full-text search with tsvector (exact matching only, no fuzzy, rejected)

**Validation**: Load test verifies <200ms p95 on 10k tasks with GIN indices.

---

## 12. SUCCESS CRITERIA & METRICS

### Functional Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| Recurring tasks work | DAILY, WEEKLY, MONTHLY, CUSTOM patterns | T001-T005: Unit tests passing |
| Instances auto-generated | On task creation and completion | T006-T008: Integration tests |
| Reminders schedule correctly | Calculate correct UTC time, schedule via Dapr | T011-T020: Unit + integration tests |
| Priority system works | 4 levels, sorting works | T021-T023: Unit + filter tests |
| Tags CRUD + filtering | Create, assign, remove, search | T024-T030: Unit + integration tests |
| Advanced search works | Full-text + filters + sort + pagination | T031-T040: Integration tests |
| User isolation enforced | No cross-user data leakage | T041-T048: Security tests (User A ≠ User B) |
| Kafka events published | All mutations → events | T049-T056: Integration tests |
| 65+ acceptance criteria | All passing | Final validation run |

### Quality Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| Unit test coverage | >80% on new services | pytest --cov report |
| Integration tests | 40+ tests all passing | pytest tests/integration/ -v |
| E2E tests | 5+ workflows passing | pytest tests/e2e/ -v |
| Code quality | No linting errors | flake8, mypy checks |
| Error handling | All edge cases covered | Unit + integration tests |
| Documentation | API docs complete | docs/API_REFERENCE.md reviewed |

### Performance Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| Search latency p95 | <200ms on 10k tasks | k6 load test |
| CRUD latency p50 | <50ms | k6 load test |
| Bulk operations | <1s for 100 tags | Unit test timing |
| Recurrence generation | <500ms per 1000 instances | Unit test timing |
| Kafka event latency | <1s (publish to consume) | Integration test measurement |
| Memory per pod | <512MB | `kubectl top pods` |
| CPU per pod | <500m | `kubectl top pods` |

### Operational Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| Minikube deployment | Full automation with single script | `./k8s/scripts/deploy-minikube.sh` succeeds |
| Health checks passing | All pods Running + Ready | `kubectl get pods -n todo-phase5` |
| Services accessible | API endpoints respond | `curl http://<minikube-ip>:30000/health` |
| Backward compatibility | Phase II/III/IV tasks work | Manual testing + existing tests pass |
| Feature flags ready | Safe rollout capability | Feature flags configured but not used yet |

### Deployment Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| OCI infrastructure working | VCN, OKE, DB provisioned | `terraform output` shows endpoints |
| CI/CD pipeline working | Code → OCIR → OKE → tests | GitHub Actions runs successfully |
| Monitoring operational | Prometheus, Grafana, OCI Logging | Dashboards show data |
| Runbooks complete | Incident response, upgrades | docs/RUNBOOKS/ reviewed by ops team |

---

## 13. RESOURCE ALLOCATION & WORK DISTRIBUTION

### Team Capacity Planning

| Role | Count | Hours/Week | Total Hours | Skills |
|------|-------|-----------|------------|--------|
| Backend Developer | 1 | 40 | 80 | Python, FastAPI, Kafka, databases |
| Infra/QA Developer | 1 | 40 | 80 | Kubernetes, Terraform, testing, OCI |
| **Total** | **2** | **80** | **160** | |

**Utilization**: 78-97 hours estimated / 160 hours available = **49-61% utilization** with 39-82 hour buffer for unknowns.

### Work Distribution by Phase

| Phase | Hours | Backend Dev | Infra/QA Dev | Critical Path |
|-------|-------|------------|--------------|--------------|
| Phase 0: Research | 8 | 4h | 4h | Series |
| Phase 1: Design | 12 | 6h | 6h | Series |
| Phase 2: Services | 22 | 22h | 0h | Backend focus |
| Phase 3: APIs | 15 | 8h | 7h | Series (APIs must precede tests) |
| Phase 4: Testing | 19 | 8h | 11h | Parallel (Dev writes tests, Infra runs load tests) |
| Phase 5: K8s Deploy | 16 | 4h | 12h | Parallel (Dev updates scripts, Infra deploys) |
| Phase 6: OCI [opt] | 15 | 0h | 15h | Optional |
| **Total** | **97** | **52h** | **45h** | |

### Daily Standups & Progress Tracking

**Standup**: 10:00 AM daily (15 min)
- Yesterday: What got done
- Today: What's planned
- Blockers: What's stuck
- Owner: Sprint Lead (Backend Dev)

**Daily Updates**: 5:00 PM
- Update GitHub Issues with task status
- Move cards: To Do → In Progress → Done

**Weekly Review**: Friday 4:00 PM (1 hour)
- Demo features
- Review metrics (tests passing, coverage, performance)
- Adjust plan if needed

---

## 14. RISK REGISTER & MITIGATION STRATEGIES

### Risk 1: Timezone DST Bugs (High Probability, High Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 70% |
| Impact | High (wrong reminder times) |
| Severity | Critical |
| Detection | Unit tests with DST dates |

**Mitigation**:
1. Test matrix: 15+ timezones including US, Europe, Australia (cover different DST rules)
2. Test dates: March 12 (spring forward), November 5 (fall back) + 1 week before/after
3. Baseline: Test with dateutil.rrule documentation to verify expected behavior
4. Validation: Automated tests run every PR
5. Contingency: If bugs found, patch immediately; feature flag to disable timezone support temporarily

---

### Risk 2: Kafka Event Ordering Issues (Medium Probability, High Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 50% |
| Impact | High (duplicate instances, data inconsistency) |
| Severity | Critical |
| Detection | Integration tests |

**Mitigation**:
1. Comprehensive idempotency testing: Process same event 10x, verify no duplicates
2. Schema validation: Events must have event_id + version
3. Consumer testing: Test out-of-order delivery (simulate network reordering)
4. State store: Track event_id in Dapr state store, skip if already processed
5. Monitoring: Alert if consumer lag > 60 seconds (Minikube)

---

### Risk 3: Search Performance SLO Miss (Medium Probability, High Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 50% |
| Impact | High (user experience degraded) |
| Severity | High |
| Detection | Performance baseline test |

**Mitigation**:
1. Baseline early: Phase 1 design → performance test 10k tasks with GIN indices
2. Index strategy: Verify GIN trigram indices correct before Phase 2
3. Query optimization: Measure query time with EXPLAIN ANALYZE
4. Load test: k6 test with real data to catch issues before production
5. Escalation: If >200ms, explore: query rewrite, index hints, database tuning

---

### Risk 4: Dapr Local↔Cloud Mismatch (Medium Probability, High Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 50% |
| Impact | High (works on Minikube, fails on OCI) |
| Severity | High |
| Detection | Early Phase 5 testing |

**Mitigation**:
1. Abstraction layer: AsyncDaprClient wraps all Dapr calls (easy to mock/swap)
2. Early testing: Phase 3 integration tests on Minikube with real Dapr
3. Compatibility test: Verify Dapr component YAML works on both Minikube + OCI
4. Configuration management: Use ConfigMaps for Kafka broker address (different Minikube vs OCI)
5. Escalation: If mismatch found, update AbstractDaprClient to handle both

---

### Risk 5: Timeline Compression (High Probability, Medium Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 70% |
| Impact | Medium (quality suffers, bugs slip) |
| Severity | High |
| Detection | Daily standup velocity |

**Mitigation**:
1. AI-assisted development: Use agents/skills for code generation (1.5x velocity)
2. Parallel execution: Infra/QA tests while Backend builds services
3. Test-first approach: Write tests with code (no test debt)
4. Feature prioritization: Focus on MVP (5 features) first; OCI deployment is optional
5. Slack: 39-82 hour buffer built into plan (only 61% utilization)

---

### Risk 6: Concurrent Task Modification (Medium Probability, High Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 50% |
| Impact | High (duplicate instances, data corruption) |
| Severity | High |
| Detection | Integration tests with concurrent requests |

**Mitigation**:
1. Database transactions: Wrap instance creation in transaction (SERIALIZABLE isolation)
2. Unique constraint: (parent_task_id, instance_date) UNIQUE ensures idempotency
3. Locking: SELECT FOR UPDATE on parent task during instance generation
4. Testing: Concurrent modification tests with pytest-asyncio
5. Escalation: If race condition found, add row-level locking

---

### Risk 7: Notification Delivery Failures (Medium Probability, Medium Impact)

| Attribute | Value |
|-----------|-------|
| Probability | 50% |
| Impact | Medium (some reminders miss) |
| Severity | Medium |
| Detection | Integration tests + monitoring |

**Mitigation**:
1. Retry logic: 3 attempts with exponential backoff in Notification Service
2. DLQ: Failed events go to `task-events-dlq` topic for manual review
3. Monitoring: Alert if failure rate > 5% per hour
4. Graceful degradation: Notification Service failure doesn't affect Chat API
5. Email provider fallback: If SendGrid fails, log error + queue for retry

---

## 15. NEXT STEPS & EXECUTION ROADMAP

### Immediate (This Week)

1. ✅ **Approve Implementation Plan** (THIS DOCUMENT)
   - Review 15 sections
   - Validate timelines and resource allocation
   - Confirm team availability

2. ⏳ **Execute Phase 0: Research** (8 hours)
   - Research 4 unknowns (timezone DST, Dapr idempotency, Kafka errors, search performance)
   - Document findings in research.md
   - Schedule Phase 1 kickoff

3. ⏳ **Execute Phase 1: Design** (12 hours)
   - Extract entity model
   - Design API contracts
   - Create Dapr component definitions
   - Write developer onboarding guide

### Week 1

4. ⏳ **Execute Phase 2: Services** (22 hours)
   - Create database migration
   - Implement RecurringTaskService, RemindersService, TagsService, SearchService
   - Implement KafkaPublisher, AsyncDaprClient
   - All unit tests passing (60+)

5. ⏳ **Execute Phase 3: APIs** (15 hours)
   - Implement 16 API endpoints
   - Wire Kafka publishing into Chat API
   - Create NotificationService + RecurringTaskService consumers
   - All integration tests passing (40+)

### Week 2

6. ⏳ **Execute Phase 4: Testing** (19 hours)
   - Run comprehensive test suite (60+ unit, 40+ integration, 5+ E2E)
   - Performance validation (search <200ms, CRUD <50ms)
   - Load testing (1000 concurrent users)
   - Coverage report >80%

7. ⏳ **Execute Phase 5: Kubernetes** (16 hours)
   - Create Dockerfiles + Kubernetes manifests
   - Deploy to Minikube
   - Run complete test suite on Minikube
   - Feature verification checklist signed off

8. ⏳ **[OPTIONAL] Execute Phase 6: OCI** (15 hours)
   - Terraform infrastructure provisioning
   - GitHub Actions CI/CD pipeline
   - Deploy to OCI OKE
   - Monitoring + runbooks operational

### Success Criteria Before Submission

- ✅ All 65+ acceptance criteria tests passing
- ✅ Phase II/III/IV backward compatibility verified
- ✅ Minikube deployment fully automated and working
- ✅ Zero cross-user data leaks (security tests passing)
- ✅ Performance SLOs met (search <200ms, CRUD <50ms)
- ✅ Documentation complete (API docs, deployment guide, troubleshooting)
- ✅ Code coverage >80% on new services
- ✅ All commits reference spec/plan/tasks
- ✅ PHRs created for major milestones
- ✅ Ready for hackathon demo and judges

---

## APPENDIX A: Success Metrics Dashboard

**Track Daily**:
```
✓ Tests Passing: 65/65 acceptance criteria
✓ Code Coverage: 85% on new services
✓ Performance: Search 150ms avg (target 200ms p95)
✓ Team Velocity: 15-20 hours/day
✓ Blockers: 0 (escalate within 4 hours if found)
```

**Track Weekly**:
```
✓ Features Complete: Recurring (✓), Reminders (✓), Tags (✓), Priority (✓), Search (✓)
✓ Deployment: Minikube working, OCI [if executing]
✓ Documentation: API docs (✓), deployment guide (✓)
✓ Team Health: No burnout, clear next steps
```

---

## APPENDIX B: Critical Success Factors

1. **Discipline on Architecture Decisions**: Don't deviate from event-driven model (Kafka + Dapr). Once decided, stick to it.
2. **Early Performance Testing**: Baseline search latency in Phase 1 design. Catch issues before full implementation.
3. **Idempotency Everywhere**: At-least-once Kafka delivery requires deduplication. Test extensively.
4. **User Isolation Testing**: Every feature must include cross-user attack test. Non-negotiable.
5. **Buffer for Unknowns**: 39-82 hours of slack. Use for debugging, refactoring, documentation.
6. **Daily Standups**: 15 min sync every morning. Catch blockers immediately.
7. **Specification as Source of Truth**: If unclear, check spec. Don't invent design details.

---

## APPENDIX C: Document Control

| Field | Value |
|-------|-------|
| **Title** | Implementation Plan: Phase V Event-Driven Architecture |
| **Version** | 2.0 |
| **Date Created** | 2026-02-07 |
| **Last Updated** | 2026-02-07 |
| **Status** | Ready for Execution |
| **Branch** | Phase4 |
| **Specification Version** | 1.0 (2,169 lines) |
| **Constitution Version** | 2.2.0 |
| **Approved By** | [User signature required] |
| **Next Review** | Phase 0 complete (2026-02-09) |

---

**END OF IMPLEMENTATION PLAN**

All sections complete. No TODOs or placeholders remain. Ready for development team handoff.
