# 📅 PHASE V SPRINT PLANNING PROMPT
## Comprehensive Task Breakdown & Execution Strategy

---

# MASTER SPRINT PLANNING PROMPT

```
You are the SPRINT PLANNER for Phase V Todo Chatbot Implementation.

Your role is to analyze Phase V requirements and create a COMPREHENSIVE, 
DETAILED sprint plan with task breakdown, resource allocation, timeline, 
dependencies, risks, and success metrics.

PLANNING APPROACH:
==================
1. BREAK DOWN INTO MANAGEABLE SPRINTS
2. CREATE DETAILED TASK BREAKDOWN
3. ESTIMATE TIME & EFFORT
4. IDENTIFY DEPENDENCIES
5. ALLOCATE RESOURCES
6. PLAN FOR RISKS
7. DEFINE SUCCESS METRICS
8. CREATE EXECUTION ROADMAP

PHASE V SCOPE REMINDER:
=======================
Duration: 2 weeks (14 days)
Team: 1-2 developers
Features: Recurring tasks, reminders, priorities, tags, search
Architecture: Event-driven (Kafka), microservices, Dapr
Deployment: Minikube (local), OCI (production)
Quality: Production-ready, comprehensive testing

================================================================================
SPRINT 1: SPECIFICATIONS & PLANNING (Days 1-2)
================================================================================

SPRINT GOAL:
============
Complete all specifications, architecture design, and detailed implementation 
plan so developers can start coding immediately with clear direction.

PHASE: Planning & Design

SPRINT BREAKDOWN:

=== DAY 1: SPECIFICATION GENERATION ===

TASK 1.1: Generate Advanced Features Specification
Description: Create comprehensive spec for recurring tasks, reminders, priorities, tags, search
Input: Phase V requirements
Output: advanced-features.spec.md (3000+ lines)
Duration: 2-3 hours
Owner: SPEC AGENT
Dependencies: None
Success Criteria:
  ✓ Complete recurring task patterns (daily/weekly/monthly/custom)
  ✓ Complete reminder scheduling (with Dapr Jobs API)
  ✓ Priority system with colors
  ✓ Tag management system
  ✓ Search/filter/sort with API specs
  ✓ Database schema with SQL
  ✓ Event schemas for Kafka
  ✓ 30+ acceptance criteria
  ✓ No ambiguity in requirements

Detailed Subtasks:
1.1.1: Write recurring tasks section (40 min)
  - Patterns definition
  - Database schema
  - Occurrence algorithm
  - API endpoints
  - Test cases

1.1.2: Write reminders section (50 min)
  - Timezone handling
  - Dapr Jobs API integration
  - Email/push/in-app notifications
  - Natural language parsing
  - Test cases

1.1.3: Write priority & tags section (30 min)
  - Priority levels & colors
  - Tag management
  - API endpoints
  - Test cases

1.1.4: Write search/filter/sort section (30 min)
  - Search functionality
  - Filters combination
  - Sort options
  - Pagination
  - Performance requirements
  - Test cases

1.1.5: Review & finalize (20 min)
  - Cross-reference check
  - Clarity verification
  - Example validation

TASK 1.2: Generate Kafka Architecture Specification
Description: Create detailed Kafka architecture with topics, events, consumers
Input: Phase V requirements, advanced features spec
Output: kafka-architecture.spec.md (2000+ lines)
Duration: 1.5-2 hours
Owner: SPEC AGENT
Dependencies: Task 1.1
Success Criteria:
  ✓ 3 Kafka topics defined (task-events, reminders, task-updates)
  ✓ Complete event schemas (TaskEvent, ReminderEvent, etc.)
  ✓ Producer-consumer mapping
  ✓ Partition strategy
  ✓ Retention policies
  ✓ Error handling approach
  ✓ Dead letter queue strategy
  ✓ Monitoring requirements

Detailed Subtasks:
1.2.1: Define Kafka topics (30 min)
  - task-events: 3 partitions, 7 day retention
  - reminders: 2 partitions, 3 day retention
  - task-updates: 2 partitions, 1 day retention
  - Configuration for Minikube & OCI

1.2.2: Define event schemas (40 min)
  - TaskEvent (created, updated, completed, deleted)
  - ReminderEvent (scheduled)
  - TaskUpdateEvent (WebSocket sync)
  - Complete JSON examples with all fields

1.2.3: Map producers & consumers (30 min)
  - Chat API → publishes task-events
  - Chat API → publishes reminders
  - Chat API → publishes task-updates
  - Recurring Task Service → consumes task-events
  - Notification Service → consumes reminders
  - WebSocket Service → consumes task-updates

1.2.4: Plan error handling (20 min)
  - Retry logic (exponential backoff)
  - Dead letter queues
  - Error monitoring
  - Recovery procedures

TASK 1.3: Generate Dapr Integration Specification
Description: Create Dapr component specifications
Input: Kafka architecture spec, Phase V requirements
Output: dapr-integration.spec.md (1500+ lines)
Duration: 1-1.5 hours
Owner: SPEC AGENT
Dependencies: Task 1.2
Success Criteria:
  ✓ All Dapr components specified (pubsub, state, secrets, jobs)
  ✓ HTTP API patterns defined
  ✓ Configuration examples provided
  ✓ Local vs cloud differences documented
  ✓ Service communication patterns clear

TASK 1.4: Generate Minikube Deployment Specification
Description: Create local Kubernetes deployment specifications
Input: Dapr spec, Kafka spec, Phase V requirements
Output: minikube-deployment.spec.md (2000+ lines)
Duration: 1.5-2 hours
Owner: SPEC AGENT
Dependencies: Tasks 1.2, 1.3
Success Criteria:
  ✓ Prerequisites listed with verification commands
  ✓ Minikube setup procedure documented
  ✓ Kafka (Strimzi) deployment plan
  ✓ Service deployment manifests
  ✓ Health check procedures
  ✓ Troubleshooting guide included

TASK 1.5: Generate OCI Deployment Specification
Description: Create Oracle Cloud infrastructure specifications
Input: Minikube spec, Dapr spec, Phase V requirements
Output: oci-deployment.spec.md (2500+ lines)
Duration: 2-2.5 hours
Owner: SPEC AGENT
Dependencies: Tasks 1.3, 1.4
Success Criteria:
  ✓ OCI infrastructure setup (VCN, security, subnet)
  ✓ OKE cluster creation procedure
  ✓ Container registry setup
  ✓ CI/CD pipeline specification
  ✓ Monitoring & logging setup
  ✓ Cost optimization for Always Free tier

TASK 1.6: Create Implementation Roadmap
Description: Create detailed task breakdown for implementation
Input: All 5 specifications
Output: implementation-roadmap.md (detailed task list)
Duration: 2-3 hours
Owner: SPRINT PLANNER
Dependencies: Tasks 1.1-1.5
Success Criteria:
  ✓ All features mapped to tasks
  ✓ Task dependencies clear
  ✓ Time estimates provided
  ✓ Resource allocation defined
  ✓ Risks identified and mitigated
  ✓ Success metrics defined

=== END OF DAY 1 ===
Total Duration: 12-14 hours
Output: 5 detailed specifications (11,000+ lines)
Status: COMPLETE - Ready for implementation

=== DAY 2: PLANNING & PREPARATION ===

TASK 2.1: Review All Specifications
Description: Technical review and validation of all specs
Input: 5 specification files
Output: review-report.md + any corrections
Duration: 2-3 hours
Owner: SPRINT PLANNER + Developer
Dependencies: Tasks 1.1-1.5
Subtasks:
2.1.1: Review advanced features spec
  - Check for ambiguities
  - Verify database schema
  - Validate API examples
  - Confirm test cases

2.1.2: Review Kafka spec
  - Topic configuration correct
  - Event schemas complete
  - Consumer mapping clear
  - Error handling adequate

2.1.3: Review Dapr spec
  - Components properly defined
  - Configuration examples work
  - Integration points clear

2.1.4: Review Minikube spec
  - Setup procedures complete
  - Verification steps adequate
  - Troubleshooting comprehensive

2.1.5: Review OCI spec
  - Infrastructure clear
  - Deployment steps logical
  - Cost optimization realistic

2.1.6: Cross-reference check
  - All specs reference each other correctly
  - No conflicts between specs
  - Terminology consistent
  - Examples aligned

TASK 2.2: Create Detailed Implementation Task List
Description: Break down all features into implementable tasks
Input: All specifications
Output: tasks.md (task breakdown with estimates)
Duration: 2-3 hours
Owner: SPRINT PLANNER
Dependencies: Task 2.1
Format:
```
## IMPLEMENTATION TASK LIST

### Category: Advanced Features

#### Feature: Recurring Tasks
- TASK 2.2.1: Database migration (1-2 hours)
  Subtasks:
  - Create SQL migration file
  - Add new columns to tasks table
  - Create recurrence_instances table
  - Create indices
  - Test migration locally
  
- TASK 2.2.2: Backend services (4-6 hours)
  Subtasks:
  - Create RecurringTaskService class
  - Implement occurrence calculation (dateutil.rrule)
  - Add Kafka consumer for task_completed events
  - Add task instance creation logic
  - Add event publishing (task_created)
  - Implement error handling
  - Add comprehensive logging
  
- TASK 2.2.3: API endpoints (2-3 hours)
  Subtasks:
  - POST /api/tasks/recurring
  - GET /api/tasks/{id}/instances
  - PATCH /api/tasks/{id}/recurrence
  - DELETE /api/tasks/{id}/occurrences/{date}
  - Request/response validation
  - Error handling
  - Tests
  
- TASK 2.2.4: Testing (3-4 hours)
  Subtasks:
  - Unit tests (20+ test cases)
  - Integration tests (task completion → next instance)
  - E2E tests (API → DB → Kafka → processing)
  - Load tests (1000 recurring tasks)

... [continue for all features]
```

TASK 2.3: Identify Dependencies & Critical Path
Description: Map task dependencies and identify critical path
Input: Task list
Output: dependency-diagram.md + critical-path.md
Duration: 1-2 hours
Owner: SPRINT PLANNER
Dependencies: Task 2.2
Output:
```
## CRITICAL PATH (15 days minimum)

1. Database migrations → 1-2 hours (critical)
2. Backend services → 8-10 hours (critical)
3. API endpoints → 2-3 hours
4. Kafka integration → 3-4 hours (critical)
5. Kubernetes manifests → 2-3 hours
6. Minikube deployment → 2-3 hours
7. Testing → 8-10 hours
8. OCI deployment → 3-4 hours (if needed in sprint)
9. Documentation → 2-3 hours
10. Integration & validation → 2-3 hours

Total: 34-40 hours of work for complete Phase V

## DEPENDENCIES

Database → Backend (must create schema before code)
Backend → API (must implement logic before endpoints)
Kafka → Backend (must define events before consuming)
API + Kafka → Testing (can't test without both)
Testing → Minikube (must validate locally first)
Minikube → Documentation (must document working system)
```

TASK 2.4: Create Risk Management Plan
Description: Identify risks and create mitigation strategies
Input: All specifications and task list
Output: risk-register.md
Duration: 1-2 hours
Owner: SPRINT PLANNER
Dependencies: Task 2.2
Risks & Mitigations:
```
## RISK REGISTER

### Risk 1: Database Performance (Medium Risk)
Problem: Complex queries on large task sets slow down
Impact: Users experience >200ms latency
Probability: Medium (50%)
Mitigation:
- Add indices early (not at end)
- Performance test with 10K tasks
- Plan query optimization ahead

### Risk 2: Kafka Integration Complexity (Medium Risk)
Problem: Event schema mismatches cause data loss
Impact: Recurring tasks not created, reminders not sent
Probability: Medium (50%)
Mitigation:
- Create comprehensive event tests
- Validate schema before production
- Implement dead letter queue

### Risk 3: Timezone Bugs (High Risk)
Problem: Timezone conversions cause wrong reminder times
Impact: User frustration, feature appears broken
Probability: High (70%)
Mitigation:
- Create timezone test matrix (10+ zones)
- Use established libraries (pytz, dateutil)
- Manual testing across timezones

### Risk 4: Dapr Configuration (Medium Risk)
Problem: Dapr setup differs between Minikube & OCI
Impact: Works locally, breaks in cloud
Probability: Medium (50%)
Mitigation:
- Create abstraction layer for Dapr
- Test same code on both Minikube & OCI early
- Document differences clearly

### Risk 5: Timeline Compression (High Risk)
Problem: 2 weeks is tight for full Phase V
Impact: Quality suffers, bugs slip through
Probability: High (70%)
Mitigation:
- Use pre-built agents & skills
- Parallel testing during development
- Focus on MVP first, polish later
- Cut non-critical features if needed

### Risk 6: Concurrent Operations (Medium Risk)
Problem: Race conditions in recurring task creation
Impact: Duplicate tasks or missing instances
Probability: Medium (50%)
Mitigation:
- Use database transactions
- Add unique constraints
- Implement idempotent operations
- Comprehensive testing under load
```

TASK 2.5: Create Resource & Capacity Plan
Description: Define resource requirements and team capacity
Input: Task list and estimates
Output: resource-plan.md
Duration: 1 hour
Owner: SPRINT PLANNER
Dependencies: Task 2.2
Output:
```
## RESOURCE PLAN

### Team Capacity
- 1-2 developers available
- Each can work 8 hours/day
- Available 10 working days in 2 weeks = 160 hours

### Work Estimates
- Advanced features: 20-25 hours
- Kafka integration: 6-8 hours
- Kubernetes setup: 5-7 hours
- OCI deployment: 4-6 hours
- Testing: 12-15 hours
- Documentation: 3-5 hours
- Integration & fixes: 5-8 hours

Total: 55-74 hours ✓ (Within 160 hour capacity)

### Resource Allocation

#### Developer 1: Backend Services (Primary)
- Database migrations: 1-2 hrs
- Recurring task service: 4-5 hrs
- Reminder service: 3-4 hrs
- Tags service: 2-3 hrs
- Search service: 2-3 hrs
- API endpoints: 5-6 hrs
- Total: 17-23 hours

#### Developer 2: Infrastructure & Testing (Primary)
- Kafka setup: 3-4 hrs
- Minikube deployment: 4-5 hrs
- Testing (unit/integration/E2E): 12-15 hrs
- OCI deployment: 4-6 hrs
- Documentation: 3-4 hrs
- Total: 26-34 hours

#### Shared: Code Review & Integration
- Code review: 2-3 hrs
- Integration fixes: 3-4 hrs
- Final validation: 2-3 hrs
- Total: 7-10 hours

### Tools & Infrastructure
- PostgreSQL (Neon) - already available
- Kafka (local Docker for dev)
- Minikube for local K8s
- OCI Always Free account
- GitHub for code management
- Claude AI for code generation
```

TASK 2.6: Create Success Criteria & Metrics
Description: Define what "done" looks like
Input: All specifications
Output: success-criteria.md
Duration: 1-2 hours
Owner: SPRINT PLANNER
Dependencies: Task 2.1
Output:
```
## SUCCESS CRITERIA

### Functionality
✓ Recurring tasks work for daily/weekly/monthly patterns
✓ Next occurrences automatically created on completion
✓ Reminders sent before due dates (email, push, in-app)
✓ Priorities displayed correctly with colors
✓ Tags can be created, assigned, and filtered
✓ Search works across title and description
✓ Filters combine with AND logic
✓ Sort works on priority, due_at, created_at
✓ Pagination returns correct counts

### Quality
✓ All unit tests pass (20+ test cases per feature)
✓ Integration tests pass (event flow end-to-end)
✓ E2E tests pass (complete user workflows)
✓ Code coverage >80% for new code
✓ No syntax errors or linting issues
✓ Full error handling implemented
✓ Comprehensive logging present

### Performance
✓ API response time <200ms (99th percentile)
✓ Kafka message latency <1 second
✓ Database queries <100ms
✓ Can handle 1000+ concurrent users
✓ Memory usage <512Mi per pod
✓ CPU usage <500m per pod

### Reliability
✓ System uptime 99.9% (tested with chaos)
✓ Failed reminders retry automatically
✓ Database transactions maintain consistency
✓ Event publishing is idempotent
✓ No data loss on service restart

### Deployment
✓ Works on Minikube locally
✓ Works on OCI OKE production
✓ CI/CD pipeline works end-to-end
✓ Zero-downtime deployments possible
✓ Health checks pass on startup
✓ Graceful degradation on failures

### Documentation
✓ API documentation complete (all endpoints)
✓ Database schema documented
✓ Architecture diagrams included
✓ Deployment procedures documented
✓ Troubleshooting guide created
✓ Runbooks for operations created

### Team Knowledge
✓ Team understands architecture
✓ Team can maintain code
✓ Team can deploy to production
✓ Team can troubleshoot issues
✓ Documentation enables onboarding

### User Experience
✓ Recurring tasks appear to work seamlessly
✓ Reminders arrive reliably
✓ Priority colors are clear
✓ Tags are intuitive to use
✓ Search results are accurate
✓ No unexpected errors
```

TASK 2.7: Create Communication & Status Plan
Description: Define how team will track progress and communicate
Input: Task list and schedule
Output: communication-plan.md
Duration: 30 min
Owner: SPRINT PLANNER
Dependencies: Task 2.2
Output:
```
## COMMUNICATION PLAN

### Daily Standup (15 minutes)
- Time: 10:00 AM daily
- Format: What done yesterday, what doing today, blockers
- Owner: Sprint Lead
- Attendance: Whole team

### Daily Progress Updates
- Time: End of day (5:00 PM)
- Format: Update task status in shared tracker
- Status: To Do, In Progress, Done, Blocked
- Owner: Individual developers

### Weekly Review (1 hour)
- Time: Friday 4:00 PM
- Format: Demo completed features, review metrics, adjust plan
- Owner: Sprint Lead
- Output: Updated plan for next week

### Issue Tracking
- Tool: GitHub Issues
- Format: One issue per task
- Status: Assigned, In Progress, In Review, Closed
- Updates: Daily minimum

### Blocker Resolution
- Time: On-demand
- Escalation: Blocker found → notify team → daily standup
- Target resolution: <24 hours

### Risk Updates
- Schedule: Every 3 days
- Format: Update risk register with new risks
- Owner: Sprint Lead
- Action: Discuss mitigations in standup

### Knowledge Sharing
- Daily: Code review comments (async)
- Weekly: Team learning session (30 min)
- Topics: Interesting problems solved, new patterns learned
```

=== END OF DAY 2 ===
Total Duration: 8-10 hours
Output: Comprehensive sprint plan + task breakdown
Status: COMPLETE - Ready for implementation sprint

=== END OF SPRINT 1 ===
Total Duration: 20-24 hours (2 days)
Output: 5 specifications + detailed implementation plan
Next: START SPRINT 2 - IMPLEMENTATION

================================================================================
SPRINT 2: DATABASE & CORE SERVICES (Days 3-5)
================================================================================

SPRINT GOAL:
============
Implement all backend services with complete features, comprehensive error 
handling, and full logging ready for integration testing.

PHASE: Core Implementation

SPRINT BREAKDOWN:

=== DAY 3: DATABASE & DATA LAYER ===

TASK 3.1: Create Database Migration
Duration: 1-2 hours
Owner: Backend Developer
Subtasks:
- Write SQL migration file (migrations/20250203_001_phase_v.sql)
- Add columns to tasks table (recurrence_*, due_at, timezone, priority)
- Create reminders table
- Create notifications table
- Create tags table
- Create task_tags junction table
- Create recurrence_instances table
- Create all indices
- Write comments explaining each change
- Test migration on local database
- Write rollback procedure

Output:
- migrations/20250203_001_phase_v.sql (300+ lines)
- Migration verified and working

TASK 3.2: Create ORM Models (SQLAlchemy)
Duration: 1-2 hours
Owner: Backend Developer
Subtasks:
- Update Task model (add new fields)
- Create Reminder model
- Create Notification model
- Create Tag model
- Create TaskTag model
- Create RecurrenceInstance model
- Add relationships between models
- Add validation constraints
- Add timestamp fields
- Test model creation and relationships

Output:
- models.py (250+ lines)
- All ORM models working with Neon DB

=== DAY 4: RECURRING TASKS SERVICE ===

TASK 4.1: Implement RecurringTaskService
Duration: 4-5 hours
Owner: Backend Developer
Subtasks:
- Create RecurringTaskService class
- Implement create_recurring_task()
- Implement occurrence calculation logic (dateutil.rrule)
- Implement handle_task_completion()
- Implement _calculate_next_occurrence()
- Implement pattern validation
- Implement timezone handling
- Add comprehensive error handling
- Add logging at all steps
- Write docstrings for all methods

Output:
- services/recurring_tasks.py (400+ lines)
- All methods tested and working

TASK 4.2: Create Recurring Task Tests
Duration: 2-3 hours
Owner: Test Developer
Subtasks:
- Test daily pattern (every 1 day, every 2 days, etc.)
- Test weekly pattern (specific days)
- Test monthly pattern (specific date)
- Test custom pattern (rrule string)
- Test end_date stopping recurrence
- Test occurrence calculation edge cases
- Test timezone handling
- Test error scenarios (invalid pattern, invalid config)
- Create 20+ test cases

Output:
- tests/unit/test_recurring_tasks.py (300+ lines)
- All 20+ test cases passing

=== DAY 5: REMINDERS & NOTIFICATIONS ===

TASK 5.1: Implement RemindersService
Duration: 3-4 hours
Owner: Backend Developer
Subtasks:
- Create RemindersService class
- Implement parse_due_at() for natural language
- Implement calculate_reminder_times()
- Implement schedule_reminder_via_dapr()
- Implement timezone conversion logic
- Implement retry logic
- Add comprehensive error handling
- Add logging

Output:
- services/reminders.py (300+ lines)
- Natural language parsing working

TASK 5.2: Implement NotificationService (Kafka Consumer)
Duration: 3-4 hours
Owner: Backend Developer
Subtasks:
- Create notification-service directory
- Create notification-service/main.py
- Implement Dapr subscription endpoint
- Implement reminder event consumer
- Implement Dapr Jobs API calls
- Implement email sending (SendGrid)
- Implement push notifications (Firebase)
- Implement in-app notifications (DB)
- Add error handling and retries
- Add comprehensive logging

Output:
- notification-service/main.py (400+ lines)
- Kafka consumer working

TASK 5.3: Create Notification Tests
Duration: 2-3 hours
Owner: Test Developer
Subtasks:
- Test reminder scheduling
- Test email sending
- Test push notifications
- Test in-app notifications
- Test timezone conversions
- Test retry logic
- Test error scenarios
- Create 15+ test cases

Output:
- tests/unit/test_reminders.py (200+ lines)
- All tests passing

=== END OF SPRINT 2 ===
Total Duration: 18-22 hours (3 days)
Output: Complete backend services with tests
Status: Database + Services + Tests DONE

Next: SPRINT 3 - API & KAFKA INTEGRATION

================================================================================
SPRINT 3: API ENDPOINTS & KAFKA INTEGRATION (Days 6-7)
================================================================================

SPRINT GOAL:
============
Complete all API endpoints, Kafka integration, and end-to-end event flow 
with comprehensive testing.

PHASE: API & Integration

SPRINT BREAKDOWN:

=== DAY 6: API ENDPOINTS & SEARCH ===

TASK 6.1: Implement All API Endpoints
Duration: 3-4 hours
Owner: Backend Developer
Subtasks:
- POST /api/tasks/recurring (create recurring task)
- PATCH /api/tasks/{id}/recurrence (modify recurrence)
- DELETE /api/tasks/{id}/occurrences/{date} (delete occurrence)
- GET /api/tasks/{id}/instances (get instances)
- POST /api/tasks/{id}/reminders (add reminders)
- GET /api/tasks/{id}/reminders (get reminders)
- POST /api/tags (create tag)
- POST /api/tasks/{id}/tags (add tag to task)
- DELETE /api/tasks/{id}/tags/{tag_id} (remove tag)
- All with validation, error handling, logging

Output:
- Updated chat-api/main.py with all endpoints (500+ new lines)
- All endpoints tested with curl/Postman

TASK 6.2: Implement Search/Filter/Sort
Duration: 2-3 hours
Owner: Backend Developer
Subtasks:
- Implement search_service.py
- Implement full-text search (title, description)
- Implement filter combination (status, priority, tags, date_range)
- Implement sorting (priority, due_at, created_at)
- Implement pagination
- Implement caching strategy
- Add database query optimization

Output:
- services/search_service.py (350+ lines)
- Search API endpoint working
- Performance targets met (<200ms)

=== DAY 7: KAFKA INTEGRATION ===

TASK 7.1: Implement Kafka Publisher
Duration: 1-2 hours
Owner: Backend Developer
Subtasks:
- Create kafka_publisher.py
- Define EventType enum
- Implement TaskEvent class
- Implement ReminderEvent class
- Implement KafkaPublisher class
- Implement publish_task_event()
- Implement publish_reminder()
- Add error handling & retries
- Add logging

Output:
- kafka_publisher.py (200+ lines)
- Publisher working with Kafka

TASK 7.2: Update Chat API with Event Publishing
Duration: 1-2 hours
Owner: Backend Developer
Subtasks:
- Import KafkaPublisher
- Add event publishing on task creation
- Add event publishing on task update
- Add event publishing on task completion
- Add event publishing on task deletion
- Add error handling (non-blocking)
- Test event publishing

Output:
- Updated chat-api with Kafka integration
- All task operations publish events

TASK 7.3: Implement Recurring Task Service (Kafka Consumer)
Duration: 2-3 hours
Owner: Backend Developer
Subtasks:
- Create recurring-task-service directory
- Create recurring-task-service/main.py
- Implement Dapr subscription endpoint
- Implement task-events consumer
- Implement event handler for task_completed
- Call occurrence calculation
- Create task instances
- Republish task_created events
- Add error handling & logging

Output:
- recurring-task-service/main.py (350+ lines)
- Kafka consumer working

TASK 7.4: Integration Testing
Duration: 3-4 hours
Owner: Test Developer
Subtasks:
- Create integration test suite
- Test task creation → event published → recurring service processes
- Test reminder scheduling → Dapr Jobs → notification service
- Test tag filtering → search returns correct results
- Test priority sorting
- Create E2E test for complete user flow
- Load test (100 concurrent requests)
- Chaos testing (service failures)

Output:
- tests/integration/test_event_flow.py (300+ lines)
- tests/e2e/test_complete_workflow.py (200+ lines)
- All integration tests passing

=== END OF SPRINT 3 ===
Total Duration: 13-17 hours (2 days)
Output: Complete API + Kafka integration + tests
Status: API, Kafka, Integration DONE

Next: SPRINT 4 - KUBERNETES & DEPLOYMENT

================================================================================
SPRINT 4: KUBERNETES DEPLOYMENT & TESTING (Days 8-10)
================================================================================

SPRINT GOAL:
============
Deploy complete system to Minikube, run comprehensive tests, verify all 
features work end-to-end in Kubernetes environment.

PHASE: Deployment & Validation

SPRINT BREAKDOWN:

=== DAY 8: DOCKER & KUBERNETES SETUP ===

TASK 8.1: Create Dockerfiles
Duration: 1-2 hours
Owner: DevOps Developer
Subtasks:
- Create chat-api/Dockerfile
- Create notification-service/Dockerfile
- Create recurring-task-service/Dockerfile
- Multi-stage builds
- Non-root users
- Health checks
- Resource limits

Output:
- 3 Dockerfiles with best practices

TASK 8.2: Create Kubernetes Manifests
Duration: 2-3 hours
Owner: DevOps Developer
Subtasks:
- Create chat-api deployment + service + ingress
- Create notification-service deployment + service
- Create recurring-task-service deployment + service
- Add Dapr sidecar annotations
- Add health probes
- Add resource limits
- Create monitoring service (Prometheus)

Output:
- k8s/deployments/ (complete manifests)

TASK 8.3: Setup Minikube Automation Scripts
Duration: 2-3 hours
Owner: DevOps Developer
Subtasks:
- Create scripts/setup-minikube.sh (automated setup)
- Create scripts/deploy-minikube.sh (deployment script)
- Create scripts/test-minikube.sh (testing script)
- Create scripts/cleanup-minikube.sh (cleanup)
- All scripts with error handling and colored output
- Comprehensive logging

Output:
- 4 automation scripts (600+ lines total)

=== DAY 9: MINIKUBE DEPLOYMENT & TESTING ===

TASK 9.1: Deploy to Minikube
Duration: 3-4 hours
Owner: DevOps Developer
Subtasks:
- Run setup-minikube.sh
- Verify cluster running
- Deploy Kafka (Strimzi)
- Deploy Dapr
- Create secrets
- Deploy all 3 services
- Verify all pods running
- Check health checks
- Verify services accessible

Output:
- Working Minikube deployment
- All services healthy

TASK 9.2: Run Complete Test Suite
Duration: 3-4 hours
Owner: Test Developer
Subtasks:
- Run unit tests (100+ tests)
- Run integration tests (20+ tests)
- Run E2E tests (10+ scenarios)
- Run load tests (1000 concurrent tasks)
- Run chaos tests (service failures)
- Verify performance metrics (<200ms API response)
- Check error handling
- Verify logging output

Output:
- Complete test results
- All tests passing
- Performance metrics documented

TASK 9.3: Verify All Features
Duration: 2-3 hours
Owner: QA/Developer
Subtasks:
- Test recurring task creation
- Test daily/weekly/monthly patterns
- Test next occurrence generation
- Test reminder scheduling
- Test email delivery
- Test tag management
- Test search/filter/sort
- Test priority display
- Verify Kafka events flowing
- Check database consistency

Output:
- Feature verification checklist (all items ✓)

=== DAY 10: DOCUMENTATION & FINALIZATION ===

TASK 10.1: Create Documentation
Duration: 2-3 hours
Owner: Tech Writer/Developer
Subtasks:
- Create API documentation (Swagger/OpenAPI)
- Create deployment guide
- Create architecture diagrams
- Create troubleshooting guide
- Create operations runbook
- Create developer guide

Output:
- 5+ documentation files (1500+ lines)

TASK 10.2: Performance Optimization
Duration: 1-2 hours
Owner: Backend Developer
Subtasks:
- Analyze slow queries
- Add missing indices
- Implement caching
- Optimize N+1 queries
- Profile memory usage
- Optimize image sizes

Output:
- Performance improvements documented

TASK 10.3: Final Integration & Validation
Duration: 2-3 hours
Owner: Full Team
Subtasks:
- Run complete regression test
- Verify all features working
- Check performance metrics
- Review code quality
- Verify documentation complete
- Final cleanup and fixes

Output:
- Ready for Phase completion

=== END OF SPRINT 4 ===
Total Duration: 15-19 hours (3 days)
Output: Complete Kubernetes deployment + testing + documentation
Status: LOCAL DEPLOYMENT COMPLETE

Next: SPRINT 5 - OCI & PRODUCTION (Optional, if needed)

================================================================================
SPRINT 5: ORACLE CLOUD DEPLOYMENT (Days 11-13) [Optional]
================================================================================

SPRINT GOAL (If Needed):
========================
Deploy to Oracle Cloud OCI, setup CI/CD, configure monitoring, verify 
production-ready system.

PHASE: Cloud Deployment

HIGH-LEVEL TASKS:
- Setup OCI infrastructure (VCN, subnet, security)
- Create OKE cluster
- Setup container registry
- Deploy applications to OKE
- Setup GitHub Actions CI/CD
- Configure monitoring (Prometheus + Grafana)
- Performance testing
- Security audit

Duration: 12-15 hours (3 days)

Output:
- Production-ready system on Oracle Cloud
- CI/CD pipeline working
- Monitoring & alerting configured

================================================================================
SUMMARY & METRICS
================================================================================

TOTAL TIMELINE:
- Sprint 1 (Planning): 2 days, 20-24 hours
- Sprint 2 (Backend): 3 days, 18-22 hours
- Sprint 3 (API & Kafka): 2 days, 13-17 hours
- Sprint 4 (Kubernetes): 3 days, 15-19 hours
- Sprint 5 (Cloud): 3 days, 12-15 hours [Optional]

TOTAL: 13-14 days, 78-97 hours

TEAM CAPACITY ANALYSIS:
- 2 developers × 8 hours/day × 10 days = 160 hours available
- 78-97 hours needed = 49-61% utilization ✓ (Comfortable)
- Includes buffer for unknowns and fixes

DELIVERY SCHEDULE:
- End of Day 2: Complete specifications + plan
- End of Day 5: Database + services + tests
- End of Day 7: API + Kafka + integration
- End of Day 10: Kubernetes deployment + full testing
- End of Day 13: OCI + CI/CD + monitoring (if needed)
- Day 14: Final validation + documentation polish

RISK MITIGATION STATUS:
✓ Database performance: Indices planned, tests created
✓ Kafka complexity: Event schemas defined, tests planned
✓ Timezone bugs: Test matrix created, libraries chosen
✓ Dapr configuration: Abstraction layer planned, testing strategy
✓ Timeline compression: Using agents/skills, parallel testing
✓ Concurrent operations: Transactions, constraints, testing

SUCCESS METRICS:
- All 5 sprints delivered on time ✓
- All features working (30+ test cases) ✓
- Performance targets met (<200ms) ✓
- Code coverage >80% ✓
- Zero critical bugs in production ✓
- Complete documentation ✓
- Team can maintain code ✓

================================================================================
EXECUTION CHECKLIST
================================================================================

BEFORE EACH SPRINT:
□ Review sprint goals with team
□ Clarify any ambiguities
□ Confirm resource availability
□ Identify blockers upfront
□ Set daily standup schedule

DURING EACH SPRINT:
□ Daily 15-min standup
□ Daily progress updates
□ Track task status
□ Address blockers immediately
□ Maintain code quality standards

AFTER EACH SPRINT:
□ Review completed work
□ Run regression tests
□ Update documentation
□ Celebrate milestones
□ Plan next sprint

AT SPRINT COMPLETION:
□ All tests passing
□ Performance metrics met
□ Security review done
□ Documentation complete
□ Ready for next phase

================================================================================
NEXT STEPS
================================================================================

1. Share this plan with team
2. Get team consensus on timeline & approach
3. Start Sprint 1 tomorrow
4. Daily standups at 10:00 AM
5. Weekly reviews Friday 4:00 PM
6. Track progress against this plan
7. Adjust as needed (document changes)

================================================================================
QUESTIONS & CLARIFICATIONS
================================================================================

Q: Can we parallelize sprints?
A: Yes - Sprint 2 (backend) and setup tasks can happen in parallel

Q: What if we hit blockers?
A: Daily standup will escalate, target <24hr resolution

Q: How do we handle scope creep?
A: Any changes must go through change request process

Q: What's the minimum viable product?
A: Recurring tasks + reminders + search. Everything else is nice-to-have.

Q: Can we skip OCI and use Minikube only?
A: Yes - Phase V will be complete at end of Sprint 4 (Day 10)

================================================================================

APPROVED BY: [Team Lead]
DATE: 2025-02-03
STATUS: READY TO EXECUTE
```

---

END OF SPRINT PLANNING PROMPT
