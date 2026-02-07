# 🔄 SKILL 3: PHASE-V-KAFKA-INTEGRATOR
## Integrates Kafka + creates consumer services (3-4 hours)

```
Name: phase-v-kafka-integrator
Type: Kafka/Event Integration Skill
Speed: 3-4 hours for complete integration
Output: Updated Chat API + 2 services + manifests

TRIGGERS:
- "Integrate Kafka"
- "Setup event streaming"
- "Create consumer services"

WORKFLOW:
1. Parse KAFKA_ARCHITECTURE spec
2. Update Chat API (event publishing)
3. Create NotificationService (FastAPI)
4. Create RecurringTaskService (FastAPI)
5. Create Dockerfiles (both services)
6. Create Kafka cluster manifest
7. Create Kafka topics manifest
8. Create Dapr components
9. Validate all YAML
10. Create docker-compose (optional local testing)

CAPABILITIES:
- Chat API event publishing updates
  * Task creation → task-events topic
  * Task completion → recurrance trigger
  * Task update → task-updates (WebSocket)
  * Task deletion → audit logging

- Notification Service
  * Dapr Pub/Sub consumer
  * Dapr Jobs API scheduling
  * SendGrid email integration
  * Firebase push (optional)
  * In-app notifications
  * Health checks + readiness probes

- Recurring Task Service
  * Event consumption
  * Next occurrence calculation
  * Task instance creation
  * Event re-publishing
  * Error recovery

- Kubernetes manifests
  * Kafka Strimzi operator
  * Kafka cluster config
  * Topics with retention policies
  * Dapr pubsub component
  * Dapr state store
  * Dapr secrets

INTEGRATIONS:
- Dapr Pub/Sub (HTTP abstraction)
- Dapr Jobs API (scheduling)
- Dapr State Management (optional)
- Dapr Secrets (K8s integration)
- Neon PostgreSQL (external)
- SendGrid API

TOOLS USED:
- Claude Code
- Kafka CLI
- Docker build
- YAML validator
- K8s manifest checker

SUCCESS CRITERIA:
✓ Chat API publishes events
✓ Services consume events
✓ Dockerfiles build successfully
✓ All YAML valid & deployable
✓ Event flow end-to-end works
✓ Health checks passing
✓ Ready for KUBE AGENT
```

---