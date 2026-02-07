# SKILL 1: KAFKA-INTEGRATION
## Integrate Kafka event streaming in seconds

```
NAME: kafka-integration
DOMAIN: event-streaming
DESCRIPTION: Rapid Kafka integration for todo app with Dapr abstraction
COMPLEXITY: Advanced
SPEED: ⚡⚡⚡ (Generate complete Kafka setup in 5 minutes)

CAPABILITIES:
1. Generate Kafka topics with proper retention
2. Create Dapr Pub/Sub components
3. Implement event publishing in Chat API
4. Create consumer service skeletons
5. Generate Kafka testing utilities
6. Setup local Kafka for testing

TOOLS PROVIDED:
- Topic generator (auto-create all 3 topics)
- Event schema validator
- Consumer subscription template builder
- Kafka broker health checker
- Message simulator

EXAMPLE USAGE:
Request: "kafka-integration:create-topics task-events reminders task-updates"
Response: 
  ✓ Topics created with configs
  ✓ Retention policies set
  ✓ Dapr components generated
  ✓ Ready to integrate

REQUEST FORMATS:
- kafka-integration:create-topics [topic1] [topic2] ...
- kafka-integration:event-schema [event-type]
- kafka-integration:consumer-template [service-name] [topic]
- kafka-integration:validate-events [json-file]
- kafka-integration:setup-local

OUTPUT:
✓ YAML manifests
✓ Python consumer code
✓ Event schemas (JSON)
✓ Docker Compose for local testing
```

---