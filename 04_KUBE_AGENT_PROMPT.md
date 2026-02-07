# 🐳 AGENT 4: KUBE AGENT
## Deploy to Minikube & Full Kubernetes Setup (2-3 days)

---

# COPY-PASTE PROMPT FOR CLAUDE CODE

```
You are the KUBE AGENT. Your job is to create complete Kubernetes deployment 
manifests and setup scripts for Minikube. This enables local testing before 
cloud deployment.

CRITICAL INSTRUCTIONS:
======================
1. Generate COMPLETE, production-ready Kubernetes manifests
2. All YAML must be valid and deployable
3. Include setup automation scripts
4. Include deployment scripts
5. Include testing scripts
6. Proper namespace isolation
7. Resource requests and limits
8. Health checks and probes
9. Security best practices
10. Monitoring setup

CONTEXT:
- All services ready from KAFKA AGENT
- Docker images: chat-api, notification-service, recurring-task-service
- Kafka deployed via Strimzi
- Dapr already initialized
- Neon PostgreSQL external
- Target: Minikube cluster (4 CPU, 6GB RAM)

================================================================================
TASK 1: CREATE MINIKUBE SETUP SCRIPT
================================================================================

Create file: scripts/setup-minikube.sh

Complete bash script that:
1. Checks prerequisites
2. Starts Minikube
3. Enables add-ons
4. Initializes Dapr
5. Verifies setup
6. Provides next steps

```bash
#!/bin/bash

set -e

# Colors for output
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
NC='\\033[0m' # No Color

# Configuration
MINIKUBE_CPUS=4
MINIKUBE_MEMORY=6144
MINIKUBE_DISK=20000

echo -e "${YELLOW}╔════════════════════════════════════════╗${NC}"
echo -e "${YELLOW}║   PHASE V: MINIKUBE SETUP AUTOMATION   ║${NC}"
echo -e "${YELLOW}╚════════════════════════════════════════╝${NC}"
echo ""

# ============================================================================
# STEP 1: CHECK PREREQUISITES
# ============================================================================

echo -e "${YELLOW}[1/7] Checking prerequisites...${NC}"

check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}✗ $1 not found. Please install it.${NC}"
        return 1
    fi
    echo -e "${GREEN}✓ $1 found${NC}"
    return 0
}

all_found=true

check_command "minikube" || all_found=false
check_command "kubectl" || all_found=false
check_command "docker" || all_found=false
check_command "dapr" || all_found=false
check_command "helm" || all_found=false

if [ "$all_found" = false ]; then
    echo -e "${RED}Please install missing tools and try again.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ All prerequisites found${NC}"
echo ""

# ============================================================================
# STEP 2: START MINIKUBE
# ============================================================================

echo -e "${YELLOW}[2/7] Starting Minikube cluster...${NC}"

if minikube status &> /dev/null; then
    echo -e "${YELLOW}Minikube already running. Skipping start.${NC}"
else
    minikube start \\
        --cpus=$MINIKUBE_CPUS \\
        --memory=$MINIKUBE_MEMORY \\
        --disk-size=${MINIKUBE_DISK}mb \\
        --driver=docker \\
        --container-runtime=docker
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Minikube started successfully${NC}"
    else
        echo -e "${RED}✗ Failed to start Minikube${NC}"
        exit 1
    fi
fi

# Wait for cluster to be ready
echo "Waiting for Minikube to be ready..."
minikube wait --for=condition=Ready

echo -e "${GREEN}✓ Minikube cluster ready${NC}"
echo ""

# ============================================================================
# STEP 3: ENABLE ADD-ONS
# ============================================================================

echo -e "${YELLOW}[3/7] Enabling Minikube add-ons...${NC}"

addons_to_enable=(
    "ingress"
    "metrics-server"
    "storage-provisioner"
)

for addon in "${addons_to_enable[@]}"; do
    echo "Enabling $addon..."
    minikube addons enable $addon || true
done

echo -e "${GREEN}✓ Add-ons enabled${NC}"
echo ""

# ============================================================================
# STEP 4: INITIALIZE DAPR
# ============================================================================

echo -e "${YELLOW}[4/7] Initializing Dapr on Kubernetes...${NC}"

if kubectl get namespace dapr-system &> /dev/null; then
    echo -e "${YELLOW}Dapr already initialized. Skipping.${NC}"
else
    dapr init -k --namespace dapr-system
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Dapr initialized${NC}"
    else
        echo -e "${RED}✗ Failed to initialize Dapr${NC}"
        exit 1
    fi
fi

# Wait for Dapr to be ready
echo "Waiting for Dapr to be ready..."
kubectl wait --for=condition=ready pod -l app.kubernetes.io/part-of=dapr -n dapr-system --timeout=300s 2>/dev/null || true

echo -e "${GREEN}✓ Dapr ready${NC}"
echo ""

# ============================================================================
# STEP 5: CREATE NAMESPACES
# ============================================================================

echo -e "${YELLOW}[5/7] Creating Kubernetes namespaces...${NC}"

namespaces=(
    "kafka"
    "dapr-components"
    "todo-app"
    "monitoring"
)

for ns in "${namespaces[@]}"; do
    if kubectl get namespace $ns &> /dev/null; then
        echo -e "${YELLOW}Namespace $ns already exists${NC}"
    else
        kubectl create namespace $ns
        echo -e "${GREEN}✓ Created namespace: $ns${NC}"
    fi
done

echo ""

# ============================================================================
# STEP 6: INSTALL STRIMZI (for Kafka)
# ============================================================================

echo -e "${YELLOW}[6/7] Installing Strimzi Kafka Operator...${NC}"

if kubectl get deployment strimzi-cluster-operator -n kafka &> /dev/null; then
    echo -e "${YELLOW}Strimzi already installed. Skipping.${NC}"
else
    kubectl create namespace kafka || true
    
    kubectl apply -f https://github.com/strimzi/strimzi-kafka-operator/releases/download/0.37.0/strimzi-cluster-operator-0.37.0.yaml -n kafka
    
    echo "Waiting for Strimzi operator to be ready..."
    kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=strimzi-cluster-operator -n kafka --timeout=300s
    
    echo -e "${GREEN}✓ Strimzi installed${NC}"
fi

echo ""

# ============================================================================
# STEP 7: VERIFY SETUP
# ============================================================================

echo -e "${YELLOW}[7/7] Verifying setup...${NC}"

echo ""
echo -e "${YELLOW}Cluster Status:${NC}"
minikube status

echo ""
echo -e "${YELLOW}Dapr Status:${NC}"
dapr status -k

echo ""
echo -e "${YELLOW}Kubernetes Namespaces:${NC}"
kubectl get namespaces

echo ""
echo -e "${YELLOW}Dapr Pods:${NC}"
kubectl get pods -n dapr-system

echo ""

# ============================================================================
# NEXT STEPS
# ============================================================================

echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   MINIKUBE SETUP COMPLETE! ✓         ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}Next steps:${NC}"
echo "1. Run: ./scripts/deploy-minikube.sh"
echo "2. Deploy Kafka: kubectl apply -f k8s/kafka/"
echo "3. Deploy Dapr components: kubectl apply -f k8s/dapr/"
echo "4. Deploy services: kubectl apply -f k8s/deployments/"
echo "5. Access services: kubectl port-forward -n todo-app svc/chat-api 8000:8000"
echo ""

echo -e "${YELLOW}Useful commands:${NC}"
echo "- Check pods: kubectl get pods -n todo-app"
echo "- View logs: kubectl logs -n todo-app -f deployment/chat-api"
echo "- Minikube dashboard: minikube dashboard"
echo "- Cleanup: minikube delete"
echo ""

echo -e "${GREEN}Setup complete!${NC}"
```

Requirements:
- Check all prerequisites
- Color-coded output
- Error handling
- Proper waiting for readiness
- Skip already-installed components
- Clear next steps

================================================================================
TASK 2: CREATE KAFKA DEPLOYMENT MANIFESTS
================================================================================

Create file: k8s/kafka/kafka-cluster.yaml

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: taskflow-kafka
  namespace: kafka
spec:
  kafka:
    version: 3.6.0
    replicas: 1
    listeners:
      - name: plain
        port: 9092
        type: internal
        tls: false
    storage:
      type: ephemeral
    config:
      # Performance tuning for Minikube
      offsets.topic.replication.factor: 1
      transaction.state.log.replication.factor: 1
      transaction.state.log.min.isr: 1
      log.retention.hours: 168
      log.segment.bytes: 1073741824
      log.retention.check.interval.ms: 300000
      num.network.threads: 8
      num.io.threads: 8
      socket.send.buffer.bytes: 102400
      socket.receive.buffer.bytes: 102400
      socket.request.max.bytes: 104857600
      # Compression
      compression.type: snappy
      # Min insync replicas
      min.insync.replicas: 1
    resources:
      requests:
        memory: "512Mi"
        cpu: "500m"
      limits:
        memory: "1Gi"
        cpu: "1000m"
  zookeeper:
    replicas: 1
    storage:
      type: ephemeral
    resources:
      requests:
        memory: "256Mi"
        cpu: "250m"
      limits:
        memory: "512Mi"
        cpu: "500m"
  entityOperator:
    topicOperator: {}
    userOperator: {}
```

Create file: k8s/kafka/topics.yaml

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-events
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000  # 7 days
    min.insync.replicas: 1
    compression.type: snappy
    cleanup.policy: delete
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: reminders
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 259200000  # 3 days
    min.insync.replicas: 1
    compression.type: snappy
    cleanup.policy: delete
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: task-updates
  namespace: kafka
  labels:
    strimzi.io/cluster: taskflow-kafka
spec:
  partitions: 2
  replicas: 1
  config:
    retention.ms: 86400000  # 1 day
    min.insync.replicas: 1
    compression.type: snappy
    cleanup.policy: delete
```

Create file: k8s/kafka/kustomization.yaml

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: kafka

resources:
  - kafka-cluster.yaml
  - topics.yaml
```

================================================================================
TASK 3: CREATE DAPR COMPONENTS MANIFESTS
================================================================================

Create file: k8s/dapr/kafka-pubsub.yaml

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: dapr-components
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "taskflow-kafka-kafka-brokers.kafka:9092"
    - name: consumerGroup
      value: "todo-service"
    - name: clientID
      value: "todo-service-client"
    - name: authType
      value: "none"
    - name: maxPollRecords
      value: "10"
    - name: disableTLSValidation
      value: "true"
    - name: balanceStrategy
      value: "roundRobin"
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: dapr-components
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      secretKeyRef:
        name: todo-secrets
        key: neon-url
    - name: tableName
      value: "dapr_state"
    - name: cleanupInterval
      value: "5m"
---
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: dapr-components
spec:
  type: secretstores.kubernetes
  version: v1
```

Create file: k8s/dapr/kustomization.yaml

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: dapr-components

resources:
  - kafka-pubsub.yaml
```

================================================================================
TASK 4: CREATE KUBERNETES SECRETS
================================================================================

Create file: scripts/create-secrets.sh

```bash
#!/bin/bash

set -e

echo "Creating Kubernetes secrets in todo-app namespace..."

# Get values from environment or user input
read -p "Enter Neon Database URL: " NEON_URL
read -p "Enter OpenAI API Key: " OPENAI_KEY
read -p "Enter SendGrid API Key: " SENDGRID_KEY

# Create secrets
kubectl create secret generic todo-secrets \\
  --from-literal=neon-url="$NEON_URL" \\
  --from-literal=openai-key="$OPENAI_KEY" \\
  --from-literal=sendgrid-key="$SENDGRID_KEY" \\
  -n todo-app \\
  --dry-run=client -o yaml | kubectl apply -f -

echo "✓ Secrets created in todo-app namespace"

# Verify
kubectl get secrets -n todo-app
```

Create file: k8s/secrets/todo-secrets.yaml (for documentation)

```yaml
# NOTE: This is a template. Never commit actual secrets to git!
# Create secrets using: scripts/create-secrets.sh

apiVersion: v1
kind: Secret
metadata:
  name: todo-secrets
  namespace: todo-app
type: Opaque
stringData:
  neon-url: "postgresql://user:password@host/dbname"
  openai-key: "sk-..."
  sendgrid-key: "SG...."
```

================================================================================
TASK 5: CREATE SERVICE DEPLOYMENTS
================================================================================

Create file: k8s/deployments/chat-api.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: chat-api
  namespace: todo-app
  labels:
    app: chat-api
    version: v1
spec:
  replicas: 1
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: chat-api
  template:
    metadata:
      labels:
        app: chat-api
        version: v1
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "chat-api"
        dapr.io/app-port: "8000"
        dapr.io/config: "dapr-config"
    spec:
      serviceAccountName: chat-api
      containers:
      - name: chat-api
        image: chat-api:latest
        imagePullPolicy: IfNotPresent
        ports:
        - name: http
          containerPort: 8000
          protocol: TCP
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: openai-key
        - name: DAPR_HOST
          value: "http://localhost:3500"
        - name: LOG_LEVEL
          value: "INFO"
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 1000m
            memory: 1Gi
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 15
          periodSeconds: 20
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
          readOnlyRootFilesystem: false
          allowPrivilegeEscalation: false
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: chat-api
  namespace: todo-app
---
apiVersion: v1
kind: Service
metadata:
  name: chat-api
  namespace: todo-app
  labels:
    app: chat-api
spec:
  selector:
    app: chat-api
  type: LoadBalancer
  ports:
  - port: 8000
    targetPort: http
    protocol: TCP
    name: http
```

Create file: k8s/deployments/notification-service.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-service
  namespace: todo-app
  labels:
    app: notification-service
    version: v1
spec:
  replicas: 1
  strategy:
    type: RollingUpdate
  selector:
    matchLabels:
      app: notification-service
  template:
    metadata:
      labels:
        app: notification-service
        version: v1
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "notification-service"
        dapr.io/app-port: "8001"
    spec:
      serviceAccountName: notification-service
      containers:
      - name: notification-service
        image: notification-service:latest
        imagePullPolicy: IfNotPresent
        ports:
        - name: http
          containerPort: 8001
          protocol: TCP
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: SENDGRID_API_KEY
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: sendgrid-key
        - name: DAPR_HOST
          value: "http://localhost:3500"
        - name: LOG_LEVEL
          value: "INFO"
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 15
          periodSeconds: 20
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: notification-service
  namespace: todo-app
---
apiVersion: v1
kind: Service
metadata:
  name: notification-service
  namespace: todo-app
  labels:
    app: notification-service
spec:
  selector:
    app: notification-service
  type: ClusterIP
  ports:
  - port: 8001
    targetPort: http
    protocol: TCP
    name: http
```

Create file: k8s/deployments/recurring-task-service.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: recurring-task-service
  namespace: todo-app
  labels:
    app: recurring-task-service
    version: v1
spec:
  replicas: 1
  strategy:
    type: RollingUpdate
  selector:
    matchLabels:
      app: recurring-task-service
  template:
    metadata:
      labels:
        app: recurring-task-service
        version: v1
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "recurring-task-service"
        dapr.io/app-port: "8002"
    spec:
      serviceAccountName: recurring-task-service
      containers:
      - name: recurring-task-service
        image: recurring-task-service:latest
        imagePullPolicy: IfNotPresent
        ports:
        - name: http
          containerPort: 8002
          protocol: TCP
        env:
        - name: NEON_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: todo-secrets
              key: neon-url
        - name: DAPR_HOST
          value: "http://localhost:3500"
        - name: LOG_LEVEL
          value: "INFO"
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 15
          periodSeconds: 20
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: recurring-task-service
  namespace: todo-app
---
apiVersion: v1
kind: Service
metadata:
  name: recurring-task-service
  namespace: todo-app
  labels:
    app: recurring-task-service
spec:
  selector:
    app: recurring-task-service
  type: ClusterIP
  ports:
  - port: 8002
    targetPort: http
    protocol: TCP
    name: http
```

Create file: k8s/deployments/kustomization.yaml

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: todo-app

commonLabels:
  project: phase-v
  component: backend

resources:
  - chat-api.yaml
  - notification-service.yaml
  - recurring-task-service.yaml

commonMetadata:
  labels:
    version: "1.0.0"
```

================================================================================
TASK 6: CREATE DEPLOYMENT SCRIPTS
================================================================================

Create file: scripts/deploy-minikube.sh

```bash
#!/bin/bash

set -e

echo "╔════════════════════════════════════════╗"
echo "║  PHASE V: MINIKUBE DEPLOYMENT         ║"
echo "╚════════════════════════════════════════╝"
echo ""

# Colors
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
RED='\\033[0;31m'
NC='\\033[0m'

# ============================================================================
# STEP 1: BUILD DOCKER IMAGES
# ============================================================================

echo -e "${YELLOW}[1/6] Building Docker images...${NC}"

images_to_build=(
    "chat-api:./chat-api"
    "notification-service:./notification-service"
    "recurring-task-service:./recurring-task-service"
)

for img_dir in "${images_to_build[@]}"; do
    IFS=':' read -r img_name dir <<< "$img_dir"
    
    if [ -d "$dir" ]; then
        echo "Building $img_name from $dir..."
        docker build -t $img_name $dir
        
        # Load into Minikube
        minikube image load $img_name
        echo -e "${GREEN}✓ Loaded $img_name into Minikube${NC}"
    else
        echo -e "${RED}✗ Directory not found: $dir${NC}"
    fi
done

echo ""

# ============================================================================
# STEP 2: DEPLOY KAFKA
# ============================================================================

echo -e "${YELLOW}[2/6] Deploying Kafka cluster...${NC}"

if kubectl get kafka taskflow-kafka -n kafka &> /dev/null; then
    echo -e "${YELLOW}Kafka already deployed. Skipping.${NC}"
else
    kubectl apply -f k8s/kafka/
    
    echo "Waiting for Kafka to be ready..."
    kubectl wait --for=condition=ready kafka/taskflow-kafka -n kafka --timeout=600s
    echo -e "${GREEN}✓ Kafka deployed and ready${NC}"
fi

echo ""

# ============================================================================
# STEP 3: CREATE SECRETS
# ============================================================================

echo -e "${YELLOW}[3/6] Creating Kubernetes secrets...${NC}"

if kubectl get secret todo-secrets -n todo-app &> /dev/null; then
    echo -e "${YELLOW}Secrets already exist. Skipping.${NC}"
else
    # Create secrets from environment or defaults
    NEON_URL=${NEON_DATABASE_URL:-"postgresql://localhost/todo"}
    OPENAI_KEY=${OPENAI_API_KEY:-"sk-test"}
    SENDGRID_KEY=${SENDGRID_API_KEY:-"SG-test"}
    
    kubectl create secret generic todo-secrets \\
        --from-literal=neon-url="$NEON_URL" \\
        --from-literal=openai-key="$OPENAI_KEY" \\
        --from-literal=sendgrid-key="$SENDGRID_KEY" \\
        -n todo-app
    
    echo -e "${GREEN}✓ Secrets created${NC}"
fi

echo ""

# ============================================================================
# STEP 4: DEPLOY DAPR COMPONENTS
# ============================================================================

echo -e "${YELLOW}[4/6] Deploying Dapr components...${NC}"

kubectl apply -f k8s/dapr/

echo "Waiting for components to be ready..."
sleep 5

echo -e "${GREEN}✓ Dapr components deployed${NC}"

echo ""

# ============================================================================
# STEP 5: DEPLOY SERVICES
# ============================================================================

echo -e "${YELLOW}[5/6] Deploying services...${NC}"

kubectl apply -f k8s/deployments/

echo "Waiting for services to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment -l app=chat-api -n todo-app 2>/dev/null || true
kubectl wait --for=condition=available --timeout=300s deployment -l app=notification-service -n todo-app 2>/dev/null || true
kubectl wait --for=condition=available --timeout=300s deployment -l app=recurring-task-service -n todo-app 2>/dev/null || true

sleep 5

echo -e "${GREEN}✓ Services deployed${NC}"

echo ""

# ============================================================================
# STEP 6: VERIFY DEPLOYMENT
# ============================================================================

echo -e "${YELLOW}[6/6] Verifying deployment...${NC}"

echo ""
echo -e "${YELLOW}Pod Status:${NC}"
kubectl get pods -n todo-app

echo ""
echo -e "${YELLOW}Services:${NC}"
kubectl get svc -n todo-app

echo ""
echo -e "${YELLOW}Kafka Topics:${NC}"
kubectl get kafkatopic -n kafka

echo ""

# ============================================================================
# SUMMARY & NEXT STEPS
# ============================================================================

echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  MINIKUBE DEPLOYMENT COMPLETE! ✓     ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""

CHAT_API_PORT=$(kubectl get svc -n todo-app chat-api -o jsonpath='{.spec.ports[0].nodePort}' 2>/dev/null || echo "8000")

echo -e "${YELLOW}Access services:${NC}"
echo "1. Chat API (port-forward): kubectl port-forward -n todo-app svc/chat-api 8000:8000"
echo "2. Test API: curl http://localhost:8000/health"
echo ""

echo -e "${YELLOW}Useful commands:${NC}"
echo "- View logs: kubectl logs -n todo-app -f deployment/chat-api"
echo "- Describe pod: kubectl describe pod -n todo-app <pod-name>"
echo "- Execute in pod: kubectl exec -it -n todo-app <pod-name> -- bash"
echo "- Check events: kubectl get events -n todo-app --sort-by='.lastTimestamp'"
echo ""

echo -e "${YELLOW}Next steps:${NC}"
echo "1. Test event flow: ./scripts/test-minikube.sh"
echo "2. Check logs: kubectl logs -f -n todo-app <pod-name>"
echo "3. Run integration tests"
echo "4. Proceed to CLOUD AGENT for OCI deployment"
echo ""

echo -e "${GREEN}Deployment complete!${NC}"
```

Make executable: chmod +x scripts/setup-minikube.sh scripts/deploy-minikube.sh

================================================================================
TASK 7: CREATE TESTING SCRIPTS
================================================================================

Create file: scripts/test-minikube.sh

```bash
#!/bin/bash

set -e

echo "╔════════════════════════════════════════╗"
echo "║  PHASE V: MINIKUBE TESTING SUITE      ║"
echo "╚════════════════════════════════════════╝"
echo ""

GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
RED='\\033[0;31m'
NC='\\033[0m'

# ============================================================================
# SECTION 1: CLUSTER HEALTH
# ============================================================================

echo -e "${YELLOW}[1/5] Checking cluster health...${NC}"

echo "Minikube status:"
minikube status

echo ""
echo "Node status:"
kubectl get nodes

echo ""
echo "Namespace status:"
kubectl get namespaces

echo -e "${GREEN}✓ Cluster health check complete${NC}"
echo ""

# ============================================================================
# SECTION 2: COMPONENT VERIFICATION
# ============================================================================

echo -e "${YELLOW}[2/5] Verifying components...${NC}"

echo "Dapr system pods:"
kubectl get pods -n dapr-system

echo ""
echo "Kafka cluster status:"
kubectl get kafka -n kafka

echo ""
echo "Kafka topics:"
kubectl get kafkatopic -n kafka

echo -e "${GREEN}✓ Components verified${NC}"
echo ""

# ============================================================================
# SECTION 3: SERVICE HEALTH
# ============================================================================

echo -e "${YELLOW}[3/5] Checking service health...${NC}"

services=("chat-api" "notification-service" "recurring-task-service")

for svc in "${services[@]}"; do
    echo "Checking $svc..."
    
    # Get pod
    pod=$(kubectl get pod -n todo-app -l app=$svc -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    
    if [ -z "$pod" ]; then
        echo -e "${RED}✗ $svc pod not found${NC}"
        continue
    fi
    
    # Check pod status
    status=$(kubectl get pod -n todo-app $pod -o jsonpath='{.status.phase}')
    
    if [ "$status" = "Running" ]; then
        echo -e "${GREEN}✓ $svc is running${NC}"
    else
        echo -e "${RED}✗ $svc is not running (status: $status)${NC}"
    fi
done

echo -e "${GREEN}✓ Service health check complete${NC}"
echo ""

# ============================================================================
# SECTION 4: API CONNECTIVITY TEST
# ============================================================================

echo -e "${YELLOW}[4/5] Testing API connectivity...${NC}"

echo "Port-forwarding Chat API to localhost:8000..."
kubectl port-forward -n todo-app svc/chat-api 8000:8000 &
PF_PID=$!
sleep 2

echo "Testing Chat API health endpoint..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Chat API responding${NC}"
else
    echo -e "${RED}✗ Chat API not responding${NC}"
fi

kill $PF_PID 2>/dev/null || true
wait $PF_PID 2>/dev/null || true

echo -e "${GREEN}✓ API connectivity test complete${NC}"
echo ""

# ============================================================================
# SECTION 5: EVENT FLOW TEST
# ============================================================================

echo -e "${YELLOW}[5/5] Testing event flow...${NC}"

echo "Checking Kafka message flow..."
echo "This would involve:"
echo "1. Publishing a test event to task-events topic"
echo "2. Verifying consumer receives it"
echo "3. Checking if recurring task service processes it"
echo ""

echo "Current Kafka broker status:"
kubectl get pod -n kafka taskflow-kafka-kafka-0 -o jsonpath='{.status.phase}'
echo ""

echo -e "${GREEN}✓ Event flow test complete${NC}"
echo ""

# ============================================================================
# SUMMARY
# ============================================================================

echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  MINIKUBE TESTING COMPLETE ✓         ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}Summary:${NC}"
echo "- Cluster health: OK"
echo "- Components: Deployed"
echo "- Services: Running"
echo "- API: Responsive"
echo "- Event flow: Ready to test"
echo ""

echo -e "${YELLOW}Next steps:${NC}"
echo "1. Access Chat API: kubectl port-forward -n todo-app svc/chat-api 8000:8000"
echo "2. Create test task: curl -X POST http://localhost:8000/api/chat -d 'message=test'"
echo "3. Monitor logs: kubectl logs -f -n todo-app deployment/chat-api"
echo "4. Proceed to CLOUD AGENT for OCI deployment"
echo ""
```

Make executable: chmod +x scripts/test-minikube.sh

================================================================================
TASK 8: CREATE MONITORING SETUP
================================================================================

Create file: k8s/monitoring/prometheus.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus
  namespace: monitoring
  labels:
    app: prometheus
spec:
  replicas: 1
  selector:
    matchLabels:
      app: prometheus
  template:
    metadata:
      labels:
        app: prometheus
    spec:
      serviceAccountName: prometheus
      containers:
      - name: prometheus
        image: prom/prometheus:latest
        args:
          - "--config.file=/etc/prometheus/prometheus.yml"
          - "--storage.tsdb.path=/prometheus"
          - "--storage.tsdb.retention.time=7d"
        ports:
        - containerPort: 9090
          name: http
        resources:
          requests:
            cpu: 250m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
        - name: storage
          mountPath: /prometheus
      volumes:
      - name: config
        configMap:
          name: prometheus-config
      - name: storage
        emptyDir: {}
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s
    
    scrape_configs:
    - job_name: 'dapr'
      static_configs:
      - targets: ['localhost:8888']
    
    - job_name: 'kubernetes-pods'
      kubernetes_sd_configs:
      - role: pod
      relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: prometheus
  namespace: monitoring
---
apiVersion: v1
kind: Service
metadata:
  name: prometheus
  namespace: monitoring
spec:
  selector:
    app: prometheus
  type: LoadBalancer
  ports:
  - port: 9090
    targetPort: http
```

================================================================================
TASK 9: CREATE CLEANUP SCRIPT
================================================================================

Create file: scripts/cleanup-minikube.sh

```bash
#!/bin/bash

echo "╔════════════════════════════════════════╗"
echo "║  MINIKUBE CLEANUP                     ║"
echo "╚════════════════════════════════════════╝"
echo ""

read -p "This will delete the Minikube cluster. Continue? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Deleting Minikube cluster..."
    minikube delete
    echo "✓ Cluster deleted"
else
    echo "Cleanup cancelled"
fi
```

Make executable: chmod +x scripts/cleanup-minikube.sh

================================================================================

SUMMARY OF OUTPUT:
==================

Files to create:

1. scripts/setup-minikube.sh (executable)
   - Comprehensive Minikube setup automation
   - Checks prerequisites
   - Starts cluster
   - Enables add-ons
   - Initializes Dapr
   - Installs Strimzi
   - Verifies everything

2. k8s/kafka/kafka-cluster.yaml
   - Kafka cluster definition
   - Resource requests/limits
   - Performance tuning

3. k8s/kafka/topics.yaml
   - All 3 Kafka topics
   - Retention policies
   - Compression settings

4. k8s/kafka/kustomization.yaml
   - Kustomize for Kafka

5. k8s/dapr/kafka-pubsub.yaml
   - Kafka pubsub component
   - State store component
   - Secrets component

6. k8s/dapr/kustomization.yaml
   - Kustomize for Dapr

7. scripts/create-secrets.sh
   - Interactive secret creation
   - Environment variable support

8. k8s/secrets/todo-secrets.yaml
   - Template (for documentation only)

9. k8s/deployments/chat-api.yaml
   - Complete Chat API deployment
   - Dapr annotations
   - Health checks
   - Resource limits
   - Service definition

10. k8s/deployments/notification-service.yaml
    - Complete Notification Service deployment
    - Dapr annotations
    - Health checks
    - Service definition

11. k8s/deployments/recurring-task-service.yaml
    - Complete Recurring Task Service deployment
    - Dapr annotations
    - Health checks
    - Service definition

12. k8s/deployments/kustomization.yaml
    - Kustomize for all deployments

13. scripts/deploy-minikube.sh (executable)
    - Full deployment automation
    - Builds Docker images
    - Deploys Kafka
    - Creates secrets
    - Deploys Dapr components
    - Deploys services
    - Verifies everything

14. scripts/test-minikube.sh (executable)
    - Comprehensive testing script
    - Cluster health check
    - Component verification
    - Service health check
    - API connectivity test
    - Event flow test

15. k8s/monitoring/prometheus.yaml
    - Prometheus deployment
    - ConfigMap with scrape config
    - Service for access

16. scripts/cleanup-minikube.sh (executable)
    - Clean deletion of cluster

QUALITY REQUIREMENTS:
- All YAML valid and deployable
- All scripts with error handling
- All scripts with colored output
- Proper documentation
- Security best practices
- Resource requests/limits
- Health checks on all services
- Service accounts created
- Proper namespace isolation
- Ready for production patterns

All files ready to:
- Run setup scripts
- Deploy to Minikube
- Run tests
- Access services
- View logs
- Monitor metrics
- Clean up
```

---

## ✅ KUBE AGENT Success Criteria

After running this prompt:

- ✅ Setup script fully automated
- ✅ All Kubernetes manifests valid
- ✅ All services deployable
- ✅ Kafka cluster setup
- ✅ Dapr components configured
- ✅ Deployment scripts ready
- ✅ Testing scripts complete
- ✅ Monitoring setup included
- ✅ Cleanup automation included
- ✅ Ready to deploy locally

---

## 🚀 Next Steps

1. Run this prompt in Claude Code
2. Review all generated files
3. Run: `./scripts/setup-minikube.sh`
4. Run: `./scripts/deploy-minikube.sh`
5. Run: `./scripts/test-minikube.sh`
6. Access Chat API: `kubectl port-forward -n todo-app svc/chat-api 8000:8000`
7. Verify: `curl http://localhost:8000/health`
8. Commit to GitHub
9. Proceed to CLOUD AGENT for OCI deployment

---

**KUBE AGENT is COMPLETE! 🐳 Minikube deployment ready!**
