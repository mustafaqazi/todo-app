# SKILL 3: DAPR-ABSTRACTION
## Setup Dapr components in 2 minutes

```
NAME: dapr-abstraction
DOMAIN: infrastructure
DESCRIPTION: Rapid Dapr component generation and integration
COMPLEXITY: Intermediate
SPEED: ⚡⚡⚡⚡ (All components in 2 minutes)

CAPABILITIES:
1. Generate all Dapr component YAML
2. Create HTTP abstraction wrappers
3. Setup state management
4. Configure pub/sub
5. Setup secrets integration
6. Service-to-service communication

TOOLS PROVIDED:
- Component manifest generator
- HTTP wrapper builder
- State store configurator
- Secret referencer
- Service mesh configurator

EXAMPLE USAGE:
Request: "dapr-abstraction:setup kafka postgresql kubernetes"
Response:
  ✓ kafka-pubsub.yaml
  ✓ statestore.yaml
  ✓ kubernetes-secrets.yaml
  ✓ Python HTTP wrappers
  ✓ Usage examples

REQUEST FORMATS:
- dapr-abstraction:setup [components]
- dapr-abstraction:http-wrapper [component-type]
- dapr-abstraction:state-management [backend]
- dapr-abstraction:secrets [provider]
- dapr-abstraction:service-invoke

OUTPUT:
✓ YAML manifests (all Dapr components)
✓ Python/Node wrappers
✓ Configuration examples
✓ Testing utilities
```

---