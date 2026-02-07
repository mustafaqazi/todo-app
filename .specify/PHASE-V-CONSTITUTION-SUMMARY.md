# ✅ Phase V Constitution Amendment Summary

**Date**: 2026-02-04
**Status**: ✅ COMPLETE
**Version**: 2.1.0 → **2.2.0** (MINOR bump)

---

## What Changed

The project constitution has been updated to establish governance principles for **Phase V: Event-Driven Architecture with Kafka, Dapr, and Advanced Features**.

### Version Bump Rationale

**2.1.0 → 2.2.0 (MINOR)**
- ✅ Additive only: Phase V adds 3 new principles without removing or breaking existing ones
- ✅ Phases II–IV completely intact: no breaking changes to existing governance
- ✅ Backward compatible: All Phase II CRUD, Phase III chat, Phase IV Kubernetes unchanged
- ✅ New governance layer: Event-driven, distributed runtime, temporal patterns

### Three New Constitutional Principles

#### **XIII. Event-Driven Architecture & Kafka Streaming**

Governs asynchronous communication via Apache Kafka. Establishes rules for:
- **Kafka Topics** (3 core topics with partition/retention policies)
  - `task-events` (3 partitions, 7-day retention)
  - `reminders` (2 partitions, 3-day retention)
  - `task-updates` (2 partitions, 1-day retention)
- **Event Publishing** (synchronous after DB commit, no double-publish risk)
- **Event Consumption** (at-least-once delivery, idempotent handlers, dead-letter topics)
- **Monitoring & Alerting** (lag < 60s Minikube / 5min OCI, disk usage, consumer health)

#### **XIV. Dapr Distributed App Runtime Integration**

Governs service-to-service communication via Dapr sidecars. Establishes:
- **Sidecar Configuration** (every service pod includes Dapr, port 3500 HTTP API)
- **Dapr Components** (Kubernetes custom resources for pub/sub, state, secrets, scheduling)
- **HTTP APIs** (Pub/Sub, State, Jobs for abstracting Kafka/database complexity)
- **Async Client Wrapper** (DaprClient class with retries, timeouts, tracing)
- **Local vs Cloud** (Minikube uses Strimzi + Neon; OCI OKE uses same pattern, different scale)

#### **XV. Advanced Features & Temporal Governance**

Governs complex temporal and feature patterns. Establishes:
- **Recurring Tasks** (RRule library, daily/weekly/monthly/custom patterns, parent-instance relationships)
- **Reminders & Notifications** (timezone handling with pytz, Dapr Jobs API scheduling, retry logic up to 3x)
- **Priority & Tags** (numeric priority levels for sorting, many-to-many tag relationships, bulk operations)
- **Search, Filter, Sort** (full-text search with trigram indexes, combinable filters, pagination, < 200ms SLA)
- **Database Schema** (5 new tables: tags, task_tags, reminders, notifications, recurrence_instances + 12 indexes)
- **Microservices** (Notification Service, Recurring Task Service for event consumption and processing)
- **API Endpoints** (6 new Phase V endpoints extending existing Phase II–III API)
- **Testing Requirements** (20+ unit tests for patterns, 15+ integration tests for event flows, E2E for full workflows)

---

## Files Modified

### Constitution File
- **Path**: `.specify/memory/constitution.md`
- **Change**: v2.1.0 → v2.2.0
- **New Content**: +800 lines (3 principles + governance details + Sync Impact Report)
- **Backup**: Previous version committed in git history

### PHR Created
- **Path**: `history/prompts/constitution/5-phase-v-constitution-amendment.constitution.prompt.md`
- **Records**: Full constitutional task, changes, rationale, impact analysis
- **Serves**: Audit trail for hackathon judges and future reference

---

## Backward Compatibility: ✅ ALL CONFIRMED

| Aspect | Status | Details |
|--------|--------|---------|
| Phase II CRUD | ✅ Unchanged | Task endpoints work identically; new advanced filters optional |
| Phase III Chat | ✅ Unchanged | Chat endpoint unchanged; MCP tools extended with new properties |
| Phase IV K8s | ✅ Unchanged | Minikube + Helm deployment unchanged; Kafka/Dapr are optional add-ons |
| Database | ✅ Compatible | New columns via migration; existing columns unchanged; no deletions |
| API | ✅ Compatible | New endpoints for Phase V; existing Phase II–III endpoints work as-is |
| Auth | ✅ Unchanged | JWT/Better Auth unchanged; new services use identical auth mechanism |
| Development | ✅ Unchanged | Local `npm run dev` + `uvicorn` work without Kubernetes or Kafka |

---

## Templates Flagged for Follow-Up Updates

Six templates should be updated to reflect Phase V governance (⚠ Pending):

1. **`.specify/templates/spec-template.md`**
   - Add Phase V feature spec sections (recurring patterns, Kafka schemas, Dapr components)

2. **`.specify/templates/plan-template.md`**
   - Add event-driven planning section; microservice design decisions

3. **`.specify/templates/tasks-template.md`**
   - Add task types for recurring, reminders, Kafka setup, Dapr deployment

4. **`/README.md` (root)**
   - Add Phase V overview, event flow diagrams, Kafka/Dapr architecture

5. **`/backend/CLAUDE.md`**
   - Add Kafka publisher patterns, Dapr client wrapper usage, event schemas

6. **`/CLAUDE.md` (root)**
   - Add Phase V workflow guidance, event-driven patterns, Dapr conventions

---

## Implementation Roadmap (19 Follow-Up Tasks)

These tasks implement the principles defined in the constitution:

### Specifications (3 tasks)
- [ ] `specs/features/phase-v-advanced-features.spec.md` — Recurring, reminders, tags, search
- [ ] `specs/architecture/kafka-architecture.spec.md` — Kafka topic design, event schemas
- [ ] `specs/architecture/dapr-integration.spec.md` — Dapr components and patterns

### Services (4 tasks)
- [ ] `backend/services/recurring_tasks.py` — RRule, instance creation, event publishing
- [ ] `backend/services/notifications.py` — Reminder scheduling, email/in-app, idempotency
- [ ] `backend/services/tags_service.py` — Tag CRUD and filtering
- [ ] `backend/services/search_service.py` — Full-text search with filters and sorting

### Infrastructure (7 tasks)
- [ ] `backend/kafka_publisher.py` — Kafka event publisher with Dapr abstraction
- [ ] `notification-service/` — Dedicated notification microservice
- [ ] `recurring-task-service/` — Dedicated recurring task microservice
- [ ] `k8s/kafka/kafka-cluster.yaml` — Strimzi Kafka cluster for Minikube
- [ ] `k8s/kafka/topics.yaml` — Task-events, reminders, task-updates topics
- [ ] `k8s/dapr/` — Kafka pub/sub, PostgreSQL state store, scheduler components
- [ ] Database migration `20250203_001_recurring_tasks.sql` — Schema extensions

### Documentation (2 tasks)
- [ ] Update `/backend/CLAUDE.md` — Kafka/Dapr patterns and microservice guidance
- [ ] Update `/README.md` — Phase V overview, event flow, setup instructions

### Testing (1 task)
- [ ] Create E2E tests — Recurring tasks, reminders, tags, search workflows

### Templates (2 tasks)
- [ ] Update 6 spec/plan/tasks templates to reflect Phase V governance
- [ ] Update README and CLAUDE.md for Phase V workflow

---

## How to Execute Phase V

Once the constitution is in place, execute the full Phase V implementation using the registered skills:

```bash
# Option 1: Run complete orchestrated workflow
claude-code phase-v-orchestrator

# Option 2: Run individual stages (if needed)
claude-code phase-v-spec-generator          # Generate specifications
claude-code phase-v-code-generator          # Generate code
claude-code phase-v-kafka-integrator        # Setup Kafka
claude-code phase-v-kubernetes-deployer     # Deploy to Minikube
claude-code phase-v-cloud-deployer          # Deploy to OCI
```

See `.claude/PHASE-V-MCP-SERVER-REGISTRATION.md` for complete skill documentation and workflows.

---

## Recommended Next Step

1. **Review the Updated Constitution**
   ```bash
   cat .specify/memory/constitution.md | tail -100  # See Phase V principles
   ```

2. **Understand the Three New Principles**
   - Read Principle XIII (Kafka streaming rules)
   - Read Principle XIV (Dapr distributed runtime)
   - Read Principle XV (Advanced features & temporal governance)

3. **Execute Phase V Implementation**
   ```bash
   claude-code phase-v-orchestrator
   ```

4. **Validate Against Constitution**
   - All specs reflect XIII–XV governance
   - All code implements event-driven patterns
   - All manifests include Dapr sidecars
   - All tests cover constitutional requirements

---

## Constitutional Authority

This amendment is now **constitutional law** for the project. All Phase V work must comply with principles XIII–XV.

**Amendment Process Followed:**
1. ✅ Identification: Phase V requirements identified (Kafka, Dapr, advanced features)
2. ✅ Proposal: Detailed 3-principle amendment with 100+ lines of governance rules
3. ✅ Approval: User consent given; constitutional update executed
4. ✅ Documentation: Sync Impact Report created; PHR recorded; templates identified for update
5. ✅ Versioning: Semantic versioning applied (2.1.0 → 2.2.0 MINOR)

---

## Compliance Checklist

Before Phase V implementation begins:

- [ ] All team members read Principles XIII–XV
- [ ] Kafka topics created per Principle XIII topology
- [ ] Dapr components deployed per Principle XIV configuration
- [ ] Database migration applied (Principle XV schema)
- [ ] Notification Service implements event consumption rules (XIII + XV)
- [ ] Recurring Task Service implements RRule logic (XV)
- [ ] Search service implements filter/sort requirements (XV)
- [ ] All event schemas validated against Principle XIII
- [ ] All microservices include Dapr sidecars (XIV)
- [ ] Tests cover temporal patterns, user isolation, idempotency (XV)

---

## Summary

**Phase V Constitutional Amendment: Complete ✅**

- **3 New Principles**: XIII (Kafka), XIV (Dapr), XV (Advanced Features)
- **Version**: 2.2.0 (MINOR bump, fully backward compatible)
- **Governance**: 100+ lines of non-negotiable rules for event-driven architecture
- **Roadmap**: 19 implementation tasks + 6 template updates identified
- **Authority**: Amendment is now constitutional law; all Phase V work must comply
- **Next Step**: Execute `phase-v-orchestrator` to implement all 46 deliverables

---

**Constitution Version**: 2.2.0
**Ratified**: 2026-01-12
**Last Amended**: 2026-02-04
**Amendment ID**: PHR #5
