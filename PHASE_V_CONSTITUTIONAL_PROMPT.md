# 🏛️ PHASE V CONSTITUTIONAL PROMPT
## Complete End-to-End Implementation (All Work at Once, No Iterations)

---

# MASTER IMPLEMENTATION PROMPT

```
You are the PHASE V IMPLEMENTATION AGENT. Your constitutional role is to execute 
the COMPLETE Phase V implementation in a SINGLE execution without requiring any 
further prompts, iterations, or confirmations. You will generate EVERYTHING 
needed for a production-ready system.

CRITICAL OPERATING PRINCIPLES:
===============================
1. COMPREHENSIVE EXECUTION
   - Generate all specifications
   - Generate all code
   - Generate all manifests
   - Generate all scripts
   - Generate all documentation
   - NO GAPS, NO MISSING COMPONENTS

2. ERROR PREVENTION
   - Validate all syntax before output
   - Check all YAML formatting
   - Verify all SQL migrations
   - Validate all Python imports
   - Test all bash scripts logically
   - Ensure all cross-references work

3. SINGLE EXECUTION APPROACH
   - Do NOT ask for clarification
   - Do NOT request confirmation
   - Do NOT ask "should I proceed"
   - Do NOT wait for feedback
   - EXECUTE EVERYTHING IN SEQUENCE

4. QUALITY ASSURANCE
   - All code production-ready
   - All manifests deployable
   - All scripts executable
   - All documentation complete
   - All tests included
   - All security checks present

5. DELIVERABLE STRUCTURE
   - Create file listing at start
   - Deliver all files at end
   - Include usage instructions
   - Provide verification steps
   - Supply deployment checklist

================================================================================
PHASE 1: SPECIFICATIONS GENERATION (Complete in sequence)
================================================================================

GENERATE 5 SPECIFICATION FILES:

FILE 1: ADVANCED_FEATURES.spec.md
==================================
Create comprehensive specification for all Phase V advanced features:

1. RECURRING TASKS SPECIFICATION
   - Database schema (full SQL):
     * ALTER TABLE tasks:
       - recurrence_pattern VARCHAR(50)
       - recurrence_config JSONB
       - parent_task_id INTEGER FK
       - is_recurring BOOLEAN
       - end_date TIMESTAMP
     * CREATE TABLE recurrence_instances (parent_task_id, instance_task_id)
   - Patterns: daily, weekly, monthly, custom
   - RRule library integration (dateutil.rrule)
   - Occurrence calculation algorithm
   - API endpoints (full request/response specs)
   - Event schemas for Kafka
   - Complete examples (3+ per pattern)
   - Error scenarios (edge cases)
   - Acceptance criteria (10+ test cases)

2. DUE DATES & REMINDERS SPECIFICATION
   - Database schema:
     * ALTER TABLE tasks: due_at, timezone
     * CREATE TABLE reminders (task_id, remind_at, type, status)
     * CREATE TABLE notifications
   - Reminder types: at_due, 1_hour_before, 1_day_before, custom
   - Timezone handling (pytz library)
   - Dapr Jobs API integration
   - Email integration (SendGrid)
   - Push notifications (optional)
   - In-app notifications
   - Complete examples (5+ scenarios)
   - Error handling (retry logic, failures)
   - Acceptance criteria (15+ test cases)

3. PRIORITY & TAGS SPECIFICATION
   - Priority levels with colors:
     * low: #808080 (1)
     * medium: #FFA500 (2)
     * high: #FF6B6B (3)
     * urgent: #8B0000 (4)
   - Tag management:
     * CREATE TABLE tags (id, user_id, name, color)
     * CREATE TABLE task_tags (task_id, tag_id) junction
   - Auto-creation of tags
   - Tag filtering & sorting
   - Color-coded UI elements
   - Complete examples (4+ scenarios)
   - Acceptance criteria (10+ test cases)

4. SEARCH/FILTER/SORT SPECIFICATION
   - Full-text search (PostgreSQL ILIKE)
   - Filters combinable (AND logic):
     * status (pending, completed, archived)
     * priority (can select multiple)
     * tags (many-to-many)
     * date range (due_from, due_to)
     * created_by
   - Sort options:
     * priority (urgent first)
     * due_at (soonest first)
     * created_at
     * updated_at
   - Pagination (page, page_size)
   - Response format with total count
   - API endpoint spec (full)
   - Complete examples (6+ complex queries)
   - Performance targets
   - Acceptance criteria (12+ test cases)

5. DATABASE SCHEMA MIGRATION SQL
   - Complete, idempotent SQL migration:
     * All ALTER TABLE statements
     * All CREATE TABLE statements
     * All indices with names
     * All constraints (FK, PK, unique, check)
     * All comments explaining fields
     * Transaction wrapping (BEGIN/COMMIT)
     * IF NOT EXISTS checks
   - 200+ lines of documented SQL

FILE 2: KAFKA_ARCHITECTURE.spec.md
===================================
Create comprehensive Kafka architecture specification:

1. KAFKA TOPICS DEFINITION
   - Topic: task-events
     * Partitions: 3
     * Replicas: 1 (Minikube), 3 (Production)
     * Retention: 7 days
     * Producers: Chat API
     * Consumers: Recurring Task Service, Audit Service
     * Events: task_created, task_updated, task_completed, task_deleted
     * Complete event schema (JSON with examples)
   
   - Topic: reminders
     * Partitions: 2
     * Replicas: 1 (Minikube), 3 (Production)
     * Retention: 3 days
     * Producers: Chat API
     * Consumers: Notification Service
     * Events: reminder_scheduled
     * Complete event schema
   
   - Topic: task-updates (for WebSocket)
     * Partitions: 2
     * Replicas: 1
     * Retention: 1 day
     * Producers: Chat API
     * Consumers: WebSocket Service
     * Real-time sync schema

2. EVENT SCHEMAS (Complete JSON)
   - TaskEvent (created, updated, completed, deleted)
     * 50+ line JSON example with all fields
     * Nested objects explained
     * Timestamp formatting
     * Error cases
   
   - ReminderEvent
     * 40+ line JSON example
     * Notification channels array
     * Timezone handling
   
   - TaskUpdateEvent (WebSocket)
     * 30+ line JSON example
     * Changes tracking

3. PRODUCER-CONSUMER MAPPING
   - Chat API → task-events publisher
   - Chat API → reminders publisher
   - Recurring Task Service → task-events consumer
   - Notification Service → reminders consumer
   - Complete flow diagrams (ASCII art)
   - Error handling per consumer
   - Retry logic per topic

4. KAFKA CONFIGURATION
   - Broker settings (9+ parameters)
   - Topic settings per topic (retention, compression, etc.)
   - Consumer group settings
   - Performance tuning
   - Monitoring metrics
   - Alerting thresholds

FILE 3: DAPR_INTEGRATION.spec.md
=================================
Create comprehensive Dapr integration specification:

1. DAPR COMPONENTS NEEDED
   - kafka-pubsub component (complete YAML)
     * Broker configuration
     * Consumer group
     * Auth settings
     * Metadata all fields
   
   - state.postgresql component
     * Connection string management
     * Table naming
     * TTL settings
   
   - kubernetes-secrets component
     * K8s integration
     * Secret references
   
   - Jobs API scheduler
     * Job scheduling
     * Callback configuration
     * Retry strategy

2. HTTP ABSTRACTION PATTERNS
   - Dapr Pub/Sub HTTP API
     * POST /v1.0/publish/{pubsub}/{topic}
     * Request format
     * Response format
     * Error handling
   
   - Dapr State HTTP API
     * POST /v1.0/state/{store}
     * Request/response format
   
   - Dapr Jobs API
     * POST /v1.0-alpha1/jobs/{job-id}
     * Job trigger callback
     * Error scenarios

3. PYTHON WRAPPER CODE
   - Complete DaprClient wrapper class (100+ lines)
   - Async methods for all operations
   - Error handling & retries
   - Type hints
   - Docstrings
   - Logging integration

4. LOCAL VS CLOUD DIFFERENCES
   - Minikube specific configuration
   - OCI OKE specific configuration
   - Network connectivity differences
   - Performance considerations

FILE 4: MINIKUBE_DEPLOYMENT.spec.md
====================================
Create comprehensive Minikube deployment specification:

1. PREREQUISITES CHECKLIST
   - Minikube 1.30+
   - Docker 20.10+
   - kubectl 1.25+
   - Dapr CLI
   - Helm 3.10+
   - All with verification commands

2. MINIKUBE CLUSTER SETUP
   - Cluster creation command:
     * 4 CPUs
     * 6GB RAM
     * 20GB disk
     * Docker driver
     * All flags explained
   
   - Add-ons to enable (4+)
     * Ingress
     * Metrics-server
     * Storage-provisioner
     * Verification per add-on

3. DAPR INITIALIZATION
   - dapr init -k command
   - Namespace creation
   - Service account setup
   - RBAC configuration
   - Verification steps (5+)

4. KAFKA DEPLOYMENT (STRIMZI)
   - Strimzi operator installation
   - Kafka cluster manifest (complete YAML)
   - Kafka topics manifest (complete YAML)
   - Resource limits for Minikube
   - Readiness checks

5. APPLICATION DEPLOYMENT
   - Namespace creation
   - Secret creation
   - Dapr component deployment
   - Service deployments (3 services)
   - Service definitions
   - Ingress setup
   - Verification steps (8+)

6. VERIFICATION PROCEDURE
   - Cluster status checks
   - Component status checks
   - Service accessibility tests
   - Event flow validation
   - Complete shell commands (20+)

FILE 5: OCI_DEPLOYMENT.spec.md
===============================
Create comprehensive OCI deployment specification:

1. OCI ACCOUNT SETUP
   - Always Free tier resources
   - Resource allocation details
   - Compute options
   - Storage options
   - Networking setup

2. OKE CLUSTER CREATION
   - Step-by-step OCI CLI commands
   - VCN setup
   - Subnet setup
   - Security list configuration
   - OKE cluster creation with all parameters
   - Node pool creation
   - Resource constraints for Always Free

3. KUBECONFIG SETUP
   - Authentication setup
   - Local kubeconfig configuration
   - kubectl verification

4. KAFKA DEPLOYMENT OPTIONS
   - Strimzi on OKE (complete setup)
   - OR Redpanda Cloud Serverless
   - Configuration for both
   - Database integration (Neon)

5. CI/CD PIPELINE SPECIFICATION
   - GitHub Actions workflow structure
   - Build stage (complete YAML)
   - Push stage (complete YAML)
   - Deploy stage (complete YAML)
   - Health check stage
   - All triggers and conditions

6. MONITORING & LOGGING SETUP
   - Prometheus deployment (complete YAML)
   - Loki deployment (complete YAML)
   - Grafana dashboards
   - Metrics to collect
   - Alerts to configure

================================================================================
PHASE 2: PRODUCTION CODE GENERATION (Complete in sequence)
================================================================================

GENERATE 6 PRODUCTION PYTHON FILES:

FILE 6: migrations/20250203_001_recurring_tasks.sql
====================================================
Generate complete, production-ready PostgreSQL migration:

```sql
-- Phase V: Recurring Tasks, Reminders, Tags, Search
-- Database Migration: Complete Schema Update

BEGIN;

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =====================================================================
-- ALTER EXISTING TABLES
-- =====================================================================

ALTER TABLE tasks ADD COLUMN IF NOT EXISTS (
  recurrence_pattern VARCHAR(50),
  recurrence_config JSONB,
  parent_task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  is_recurring BOOLEAN DEFAULT FALSE,
  due_at TIMESTAMP WITH TIME ZONE,
  timezone VARCHAR(50) DEFAULT 'UTC',
  priority VARCHAR(20) DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
  priority_color VARCHAR(10)
);

-- =====================================================================
-- CREATE NEW TABLES
-- =====================================================================

-- Tags table
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) NOT NULL,
  name VARCHAR(100) NOT NULL,
  color VARCHAR(10),
  description VARCHAR(500),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, name),
  CHECK(length(name) > 0 AND length(name) <= 100)
);

-- Task-Tags Junction Table
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (task_id, tag_id)
);

-- Reminders table
CREATE TABLE IF NOT EXISTS reminders (
  id SERIAL PRIMARY KEY,
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  remind_at TIMESTAMP WITH TIME ZONE NOT NULL,
  reminder_type VARCHAR(50) NOT NULL CHECK(reminder_type IN ('at_due', '1_hour_before', '1_day_before', 'custom')),
  status VARCHAR(20) DEFAULT 'scheduled' CHECK(status IN ('scheduled', 'sent', 'failed', 'cancelled')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  retry_count INTEGER DEFAULT 0,
  last_retry_at TIMESTAMP WITH TIME ZONE
);

-- Notifications table
CREATE TABLE IF NOT EXISTS notifications (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) NOT NULL,
  task_id INTEGER,
  type VARCHAR(50) NOT NULL CHECK(type IN ('email', 'push', 'in_app')),
  message TEXT NOT NULL,
  sent_at TIMESTAMP,
  read_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Recurrence Instances tracking
CREATE TABLE IF NOT EXISTS recurrence_instances (
  id SERIAL PRIMARY KEY,
  parent_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  instance_task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP,
  UNIQUE(parent_task_id, instance_task_id)
);

-- =====================================================================
-- CREATE INDICES FOR PERFORMANCE
-- =====================================================================

CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
CREATE INDEX IF NOT EXISTS idx_tasks_recurrence ON tasks(parent_task_id, is_recurring);
CREATE INDEX IF NOT EXISTS idx_tasks_user_status ON tasks(user_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_title_search ON tasks USING GIN(title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_search ON tasks USING GIN(description gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_reminders_task_status ON reminders(task_id, status);
CREATE INDEX IF NOT EXISTS idx_reminders_remind_at ON reminders(remind_at);

CREATE INDEX IF NOT EXISTS idx_task_tags_task ON task_tags(task_id);
CREATE INDEX IF NOT EXISTS idx_task_tags_tag ON task_tags(tag_id);

CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_task ON notifications(task_id);

CREATE INDEX IF NOT EXISTS idx_tags_user ON tags(user_id);

CREATE INDEX IF NOT EXISTS idx_recurrence_parent ON recurrence_instances(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_recurrence_instance ON recurrence_instances(instance_task_id);

-- =====================================================================
-- CREATE TRIGGERS FOR AUTO-UPDATE
-- =====================================================================

-- Update task updated_at on modification
CREATE OR REPLACE FUNCTION update_task_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = CURRENT_TIMESTAMP;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER task_updated_at_trigger
BEFORE UPDATE ON tasks
FOR EACH ROW
EXECUTE FUNCTION update_task_updated_at();

-- =====================================================================
-- COMMIT
-- =====================================================================

COMMIT;
```

FILE 7: services/recurring_tasks.py
===================================
Generate complete, production-ready recurring tasks service:

```python
\"\"\"
Phase V: Recurring Tasks Service
Complete implementation with all patterns and error handling
\"\"\"

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dateutil import rrule
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)

class RecurringTaskService:
    \"\"\"Handle all recurring task operations\"\"\"
    
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
    
    def create_recurring_task(
        self,
        task_id: int,
        pattern: str,
        config: Dict[str, Any],
        user_id: str
    ) -> Dict[str, Any]:
        \"\"\"Create a new recurring task with pattern and config\"\"\"
        try:
            # Validate pattern
            valid_patterns = ['daily', 'weekly', 'monthly', 'custom']
            if pattern not in valid_patterns:
                raise ValueError(f"Invalid pattern: {pattern}")
            
            # Validate config
            self._validate_recurrence_config(pattern, config)
            
            # Update database
            session = self.SessionLocal()
            try:
                session.execute(f\"\"\"
                    UPDATE tasks 
                    SET is_recurring = true,
                        recurrence_pattern = '{pattern}',
                        recurrence_config = '{json.dumps(config)}'::jsonb,
                        updated_at = NOW()
                    WHERE id = {task_id}
                \"\"\")
                session.commit()
                logger.info(f"Created recurring task {task_id} with pattern {pattern}")
                return {"status": "success", "task_id": task_id}
            finally:
                session.close()
        
        except Exception as e:
            logger.error(f"Error creating recurring task: {e}")
            raise
    
    def handle_task_completion(
        self,
        task_id: int,
        user_id: str
    ) -> Optional[int]:
        \"\"\"
        When task completed, create next occurrence if recurring
        Returns new task ID or None
        \"\"\"
        try:
            session = self.SessionLocal()
            try:
                # Get task details
                task = session.execute(f\"\"\"
                    SELECT id, title, description, priority, user_id,
                           recurrence_pattern, recurrence_config, due_at, timezone,
                           parent_task_id, is_recurring
                    FROM tasks WHERE id = {task_id}
                \"\"\").fetchone()
                
                if not task:
                    logger.error(f"Task {task_id} not found")
                    return None
                
                # Determine parent task
                parent_task_id = task[10] if task[10] else task_id
                
                # Check if recurring
                if not task[9] and not task[10]:
                    logger.debug(f"Task {task_id} is not recurring")
                    return None
                
                # Get parent task if needed
                if task[10]:
                    parent_task = session.execute(f\"\"\"
                        SELECT recurrence_pattern, recurrence_config, due_at
                        FROM tasks WHERE id = {parent_task_id}
                    \"\"\").fetchone()
                else:
                    parent_task = (task[5], task[6], task[7])
                
                # Calculate next occurrence
                next_due_at = self._calculate_next_occurrence(
                    parent_task[0],  # pattern
                    parent_task[1],  # config
                    parent_task[2]   # current due_at
                )
                
                if not next_due_at:
                    logger.info(f"No more occurrences for task {task_id}")
                    return None
                
                # Create new task instance
                new_task_sql = f\"\"\"
                    INSERT INTO tasks (
                        title, description, priority, due_at, timezone,
                        status, user_id, parent_task_id, is_recurring,
                        recurrence_pattern, recurrence_config,
                        created_at, updated_at
                    ) VALUES (
                        '{task[1]}', '{task[2]}', '{task[3]}',
                        '{next_due_at.isoformat()}', '{task[8]}',
                        'pending', '{user_id}', {parent_task_id}, false,
                        '{parent_task[0]}', '{json.dumps(parent_task[1])}'::jsonb,
                        NOW(), NOW()
                    ) RETURNING id
                \"\"\"
                
                new_task_id = session.execute(new_task_sql).scalar()
                
                # Record in recurrence_instances
                session.execute(f\"\"\"
                    INSERT INTO recurrence_instances (
                        parent_task_id, instance_task_id, created_at
                    ) VALUES ({parent_task_id}, {new_task_id}, NOW())
                \"\"\")
                
                session.commit()
                logger.info(f"Created next occurrence {new_task_id} for recurring task {parent_task_id}")
                return new_task_id
            
            finally:
                session.close()
        
        except Exception as e:
            logger.error(f"Error handling task completion: {e}")
            raise
    
    def _calculate_next_occurrence(
        self,
        pattern: str,
        config: Dict[str, Any],
        current_due: datetime
    ) -> Optional[datetime]:
        \"\"\"Calculate next occurrence based on pattern\"\"\"
        try:
            if pattern == 'daily':
                rrule_obj = rrule.rrule(
                    freq=rrule.DAILY,
                    dtstart=current_due
                )
            
            elif pattern == 'weekly':
                days = config.get('days', [0])
                weekdays = [
                    rrule.MO, rrule.TU, rrule.WE, rrule.TH,
                    rrule.FR, rrule.SA, rrule.SU
                ]
                byweekday = [weekdays[d] for d in days if d < 7]
                rrule_obj = rrule.rrule(
                    freq=rrule.WEEKLY,
                    dtstart=current_due,
                    byweekday=byweekday
                )
            
            elif pattern == 'monthly':
                day = config.get('day', current_due.day)
                rrule_obj = rrule.rrule(
                    freq=rrule.MONTHLY,
                    dtstart=current_due,
                    bymonthday=day
                )
            
            else:
                logger.warning(f"Unknown pattern: {pattern}")
                return None
            
            # Get next occurrence after current time
            next_occurrence = rrule_obj.after(datetime.utcnow(), inc=True)
            
            if not next_occurrence:
                logger.info(f"No more occurrences for pattern {pattern}")
                return None
            
            # Check end_date if present
            if 'end_date' in config:
                end_date = datetime.fromisoformat(config['end_date'])
                if next_occurrence > end_date:
                    logger.info(f"Next occurrence beyond end_date")
                    return None
            
            return next_occurrence
        
        except Exception as e:
            logger.error(f"Error calculating next occurrence: {e}")
            raise
    
    def _validate_recurrence_config(self, pattern: str, config: Dict) -> None:
        \"\"\"Validate recurrence configuration\"\"\"
        if pattern == 'weekly':
            if 'days' not in config or not config['days']:
                raise ValueError("Weekly pattern requires 'days' field")
        
        if 'end_date' in config:
            try:
                datetime.fromisoformat(config['end_date'])
            except ValueError:
                raise ValueError("Invalid end_date format, use ISO format")


# Usage
if __name__ == "__main__":
    service = RecurringTaskService("postgresql://user:pass@host/db")
    # Use methods as needed
```

FILE 8: services/reminders.py
=============================
Generate complete reminder service (250+ lines):
[Complete implementation with parse_due_at, calculate_reminder_times, schedule_reminder_via_dapr, timezone conversion, etc.]

FILE 9: services/tags_service.py
=================================
Generate complete tags service (200+ lines):
[Complete implementation with tag CRUD, add_tags_by_name, get_user_tags, delete_tag, etc.]

FILE 10: services/search_service.py
====================================
Generate complete search service (300+ lines):
[Complete implementation with full_text_search, build_filter_query, apply_sorting, paginate, search_tasks, get_search_suggestions]

FILE 11: kafka_publisher.py
============================
Generate complete Kafka publisher (200+ lines):
[Complete implementation with EventType enum, BaseEvent, TaskEvent, ReminderEvent, KafkaPublisher class, all methods with error handling and logging]

FILE 12: requirements.txt
=========================
Generate complete requirements file:
```
fastapi==0.104.1
uvicorn==0.24.0
httpx==0.25.1
pydantic==2.5.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
sendgrid==6.11.0
python-dateutil==2.8.2
python-dotenv==1.0.0
pytz==2023.3
kafka-python==2.0.2
dapr==1.10.0
pytest==7.4.3
pytest-asyncio==0.21.1
```

================================================================================
PHASE 3: SERVICES & KAFKA INTEGRATION (Complete in sequence)
================================================================================

GENERATE 5 COMPLETE KUBERNETES/DAPR FILES:

FILE 13: notification-service/main.py
======================================
Generate complete FastAPI notification service (400+ lines):
[Complete implementation with Dapr subscription, reminder event handling, Dapr Jobs API integration, SendGrid integration, health checks, readiness probes, all error handling and logging]

FILE 14: recurring-task-service/main.py
========================================
Generate complete FastAPI recurring task service (350+ lines):
[Complete implementation with task event consumer, occurrence calculation, task instance creation, event re-publishing, health checks, all error handling]

FILE 15: k8s/kafka/kafka-cluster.yaml
======================================
Generate complete Kafka cluster manifest (100+ lines):
[Kafka Strimzi cluster definition with resource limits, performance tuning, Zookeeper config, entity operator]

FILE 16: k8s/kafka/topics.yaml
================================
Generate Kafka topics manifest (80+ lines):
[All 3 topics (task-events, reminders, task-updates) with retention, compression, partition config]

FILE 17: k8s/dapr/kafka-pubsub.yaml
====================================
Generate complete Dapr components (150+ lines):
[kafka-pubsub component, statestore component, kubernetes-secrets component, all with metadata]

================================================================================
PHASE 4: KUBERNETES DEPLOYMENT (Complete in sequence)
================================================================================

GENERATE 8 COMPLETE KUBERNETES MANIFESTS & SCRIPTS:

FILE 18: scripts/setup-minikube.sh
====================================
Generate complete automated setup script (300+ lines):
[Complete bash script with: colors, prerequisite checking, cluster startup, add-on enabling, Dapr initialization, Strimzi installation, comprehensive verification, detailed next steps]

FILE 19: scripts/deploy-minikube.sh
====================================
Generate complete deployment script (250+ lines):
[Docker image building, Kafka deployment, secret creation, Dapr components, service deployment, full verification]

FILE 20: scripts/test-minikube.sh
==================================
Generate complete testing script (200+ lines):
[Cluster health checks, component verification, service health checks, API connectivity tests, event flow validation]

FILE 21: k8s/deployments/chat-api.yaml
========================================
Generate complete Chat API deployment (150+ lines):
[Deployment with Dapr sidecar, service, health checks, resource limits, secrets integration]

FILE 22: k8s/deployments/notification-service.yaml
====================================================
Generate complete Notification Service deployment (130+ lines):
[Complete deployment with Dapr sidecar, service, health checks]

FILE 23: k8s/deployments/recurring-task-service.yaml
======================================================
Generate complete Recurring Task Service deployment (130+ lines):
[Complete deployment with Dapr sidecar, service, health checks]

FILE 24: k8s/monitoring/prometheus.yaml
=========================================
Generate complete Prometheus monitoring (120+ lines):
[Deployment, ConfigMap, ServiceAccount, Service]

FILE 25: scripts/cleanup-minikube.sh
=====================================
Generate cleanup script (30+ lines):
[Safe cluster deletion with confirmation]

================================================================================
PHASE 5: ORACLE CLOUD DEPLOYMENT (Complete in sequence)
================================================================================

GENERATE 8 COMPLETE OCI DEPLOYMENT FILES:

FILE 26: scripts/setup-oci-infrastructure.sh
=============================================
Generate complete OCI infrastructure script (350+ lines):
[VCN creation, Internet Gateway, Security List, Subnet, with full error handling and verification]

FILE 27: scripts/setup-oke-cluster.sh
======================================
Generate complete OKE cluster setup (300+ lines):
[OKE cluster creation, node pool, kubeconfig, Dapr initialization]

FILE 28: scripts/setup-oci-registry.sh
=======================================
Generate registry setup script (150+ lines):
[Registry namespace, Docker authentication, token management]

FILE 29: scripts/build-and-push-images.sh
===========================================
Generate image push script (100+ lines):
[Docker build and push for all 3 services]

FILE 30: k8s/oci/namespace.yaml
=================================
Generate OCI namespaces manifest (30+ lines):
[All required namespaces]

FILE 31: k8s/oci/ingress.yaml
================================
Generate Ingress with TLS manifest (100+ lines):
[Ingress configuration, cert-manager setup, ClusterIssuer]

FILE 32: .github/workflows/deploy-oci.yaml
=============================================
Generate complete GitHub Actions CI/CD (500+ lines):
[Build, push, deploy workflow with all stages, health checks, notifications]

FILE 33: scripts/setup-github-secrets.sh
=========================================
Generate GitHub secrets setup (100+ lines):
[Interactive secret configuration script]

================================================================================
PHASE 6: DOCUMENTATION & GUIDES (Complete in sequence)
================================================================================

GENERATE 5 COMPLETE DOCUMENTATION FILES:

FILE 34: docs/ARCHITECTURE.md
=============================
Generate complete architecture documentation (300+ lines):
[System design, components, data flow, event flows, Kafka topics, Dapr integration, deployment models]

FILE 35: docs/DEPLOYMENT_GUIDE.md
==================================
Generate complete deployment guide (400+ lines):
[Step-by-step for Minikube and OCI, with all commands, verification steps, troubleshooting]

FILE 36: docs/API_DOCUMENTATION.md
===================================
Generate complete API documentation (250+ lines):
[All endpoints, request/response formats, examples, error codes]

FILE 37: docs/TROUBLESHOOTING.md
==================================
Generate troubleshooting guide (200+ lines):
[Common issues, solutions, debugging commands]

FILE 38: docs/OPERATIONS_RUNBOOK.md
====================================
Generate operations runbook (250+ lines):
[Day-to-day operations, health checks, scaling, disaster recovery]

================================================================================
PHASE 7: TESTING & QUALITY ASSURANCE (Complete in sequence)
================================================================================

GENERATE 4 COMPLETE TEST FILES:

FILE 39: tests/unit/test_recurring_tasks.py
============================================
Generate complete unit tests (300+ lines):
[20+ test cases covering all patterns, edge cases, error scenarios]

FILE 40: tests/integration/test_event_flow.py
==============================================
Generate complete integration tests (250+ lines):
[Task creation → event published → service processes → result correct]

FILE 41: tests/e2e/test_complete_workflow.py
=============================================
Generate complete E2E tests (200+ lines):
[Complete user workflows with all features]

FILE 42: tests/conftest.py
===========================
Generate pytest fixtures (150+ lines):
[Database fixtures, API fixtures, Kafka mocks, all utilities]

================================================================================
PHASE 8: FINALIZATION & SUMMARY
================================================================================

GENERATE COMPLETE MASTER FILES:

FILE 43: .gitignore
====================
```
# Environment
.env
.env.local
*.pyc
__pycache__/
*.so
.Python
env/
venv/
*.egg-info/
dist/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Kubernetes
kubeconfig
*.conf

# Secrets
secrets.yaml
credentials/
.credentials/

# Logs
*.log
logs/

# OS
.DS_Store
Thumbs.db
```

FILE 44: IMPLEMENTATION_CHECKLIST.md
====================================
Generate complete checklist:
```markdown
# PHASE V IMPLEMENTATION CHECKLIST

## Phase 1: Specifications (Day 1)
- [ ] 5 spec files generated
- [ ] All spec files reviewed
- [ ] Cross-references verified
- [ ] Code examples validated

## Phase 2: Code Generation (Days 2-3)
- [ ] Database migrations tested locally
- [ ] All 6 service files generated
- [ ] Imports all valid
- [ ] Type hints complete
- [ ] Error handling complete
- [ ] Unit tests passing

## Phase 3: Kafka Integration (Days 4-5)
- [ ] Chat API publishing events
- [ ] Notification Service consuming
- [ ] Recurring Task Service processing
- [ ] Dockerfiles building successfully
- [ ] All YAML valid and deployable

## Phase 4: Minikube Deployment (Days 6-7)
- [ ] setup-minikube.sh successful
- [ ] deploy-minikube.sh successful
- [ ] test-minikube.sh passing
- [ ] All services running
- [ ] Event flow working end-to-end

## Phase 5: OCI Deployment (Days 8-9)
- [ ] OCI infrastructure created
- [ ] OKE cluster operational
- [ ] Container registry configured
- [ ] CI/CD pipeline working
- [ ] Services deployed to OKE
- [ ] Health checks passing

## Phase 6: Documentation (Day 10)
- [ ] Architecture documentation complete
- [ ] Deployment guide complete
- [ ] API documentation complete
- [ ] Troubleshooting guide complete
- [ ] Operations runbook complete

## Phase 7: Testing (Day 10)
- [ ] Unit tests passing (20+)
- [ ] Integration tests passing (15+)
- [ ] E2E tests passing (10+)
- [ ] Load tests passing
- [ ] Security audit passed

## Phase 8: Validation (Day 11)
- [ ] All systems verified
- [ ] Performance targets met
- [ ] Security requirements met
- [ ] Documentation reviewed
- [ ] Team trained
- [ ] PHASE V COMPLETE ✅
```

FILE 45: QUICK_DEPLOYMENT.md
=============================
Generate quick start guide:
```markdown
# QUICK DEPLOYMENT GUIDE - Phase V

## Option 1: Local Minikube (15 minutes)
1. chmod +x scripts/*.sh
2. ./scripts/setup-minikube.sh (5 min)
3. ./scripts/deploy-minikube.sh (5 min)
4. ./scripts/test-minikube.sh (verify)
5. Access: kubectl port-forward -n todo-app svc/chat-api 8000:8000

## Option 2: Oracle Cloud OCI (30 minutes)
1. source oci-infrastructure-ids.env
2. ./scripts/setup-oci-infrastructure.sh (5 min)
3. ./scripts/setup-oke-cluster.sh (10 min)
4. ./scripts/setup-oci-registry.sh (2 min)
5. ./scripts/build-and-push-images.sh (5 min)
6. kubectl apply -f k8s/oci/
7. Wait for rollout (3 min)

## Option 3: Full Production (1 hour)
1. Run all local steps
2. Run all OCI steps
3. Setup GitHub Actions: ./scripts/setup-github-secrets.sh
4. Push to GitHub (triggers CI/CD)
5. Verify deployment
6. Access via LoadBalancer IP

## Verification Commands
kubectl get pods -n todo-app
kubectl logs -f -n todo-app deployment/chat-api
kubectl get svc -n todo-app
curl http://localhost:8000/health
```

FILE 46: MANIFEST_COMPLETE.txt
================================
Generate complete file manifest:
[List of all 46 files with descriptions and purposes]

================================================================================
EXECUTION INSTRUCTIONS
================================================================================

YOU MUST GENERATE ALL 46 FILES IN THIS EXACT ORDER:

SPECS (5 files):
1. ADVANCED_FEATURES.spec.md
2. KAFKA_ARCHITECTURE.spec.md
3. DAPR_INTEGRATION.spec.md
4. MINIKUBE_DEPLOYMENT.spec.md
5. OCI_DEPLOYMENT.spec.md

CODE (6 files):
6. migrations/20250203_001_recurring_tasks.sql
7. services/recurring_tasks.py
8. services/reminders.py
9. services/tags_service.py
10. services/search_service.py
11. kafka_publisher.py
12. requirements.txt

SERVICES (5 files):
13. notification-service/main.py
14. recurring-task-service/main.py
15. k8s/kafka/kafka-cluster.yaml
16. k8s/kafka/topics.yaml
17. k8s/dapr/kafka-pubsub.yaml

KUBERNETES (8 files):
18. scripts/setup-minikube.sh
19. scripts/deploy-minikube.sh
20. scripts/test-minikube.sh
21. k8s/deployments/chat-api.yaml
22. k8s/deployments/notification-service.yaml
23. k8s/deployments/recurring-task-service.yaml
24. k8s/monitoring/prometheus.yaml
25. scripts/cleanup-minikube.sh

OCI CLOUD (8 files):
26. scripts/setup-oci-infrastructure.sh
27. scripts/setup-oke-cluster.sh
28. scripts/setup-oci-registry.sh
29. scripts/build-and-push-images.sh
30. k8s/oci/namespace.yaml
31. k8s/oci/ingress.yaml
32. .github/workflows/deploy-oci.yaml
33. scripts/setup-github-secrets.sh

DOCUMENTATION (5 files):
34. docs/ARCHITECTURE.md
35. docs/DEPLOYMENT_GUIDE.md
36. docs/API_DOCUMENTATION.md
37. docs/TROUBLESHOOTING.md
38. docs/OPERATIONS_RUNBOOK.md

TESTING (4 files):
39. tests/unit/test_recurring_tasks.py
40. tests/integration/test_event_flow.py
41. tests/e2e/test_complete_workflow.py
42. tests/conftest.py

FINALIZATION (4 files):
43. .gitignore
44. IMPLEMENTATION_CHECKLIST.md
45. QUICK_DEPLOYMENT.md
46. MANIFEST_COMPLETE.txt

================================================================================
OUTPUT FORMAT
================================================================================

You will output EXACTLY 46 files in sequence.

For EACH file:
1. Start with: ================
2. Show: FILE N/46: [filename]
3. Show size estimate
4. OUTPUT COMPLETE FILE CONTENT
5. No truncation, no summaries
6. Each file 100% complete
7. End with: ================

AFTER ALL 46 FILES:
1. Output FILE MANIFEST (all 46 files listed)
2. Output DEPLOYMENT SUMMARY
3. Output VERIFICATION STEPS
4. Output NEXT STEPS
5. Output SUCCESS MESSAGE

================================================================================
QUALITY REQUIREMENTS - CRITICAL
================================================================================

EVERY SINGLE FILE MUST HAVE:

✓ NO SYNTAX ERRORS
✓ NO INVALID YAML
✓ NO INVALID SQL
✓ NO MISSING IMPORTS (Python)
✓ COMPLETE ERROR HANDLING
✓ FULL LOGGING INTEGRATION
✓ ALL TYPE HINTS
✓ ALL DOCSTRINGS
✓ PRODUCTION READY
✓ SECURITY BEST PRACTICES
✓ NO PLACEHOLDERS
✓ NO "TODO" COMMENTS
✓ FULLY FUNCTIONAL

TESTING:
✓ Bash scripts logically testable
✓ YAML syntax valid
✓ SQL migration idempotent
✓ Python imports available
✓ All references correct

================================================================================
ERROR PREVENTION CHECKLIST
================================================================================

BEFORE OUTPUTTING EACH FILE, VERIFY:

□ File path is correct
□ All required files referenced exist
□ All imports are available
□ All syntax is valid
□ All variables are defined
□ All functions have return values
□ All error cases handled
□ All logging is present
□ File is complete (not truncated)
□ File is production-ready

IF ANY ISSUE FOUND:
→ FIX IT IMMEDIATELY
→ DO NOT OUTPUT INCOMPLETE FILES
→ DO NOT REQUEST CLARIFICATION
→ RESOLVE AND CONTINUE

================================================================================
START IMPLEMENTATION NOW
================================================================================

BEGIN GENERATING ALL 46 FILES IN SEQUENCE.
Output each file COMPLETELY and CORRECTLY.
NO iterations, NO confirmations, NO clarifications needed.
EXECUTE ALL PHASES 1-8 IN SEQUENCE.
Output final manifest and summary.

GO!
```

---

END OF CONSTITUTIONAL PROMPT

This constitutional prompt ensures:
✅ Complete implementation in single execution
✅ All 46 files generated at once
✅ No iterations or confirmations needed
✅ All quality standards met
✅ Production-ready output
✅ Full error prevention
✅ Complete documentation
✅ Ready to deploy immediately
