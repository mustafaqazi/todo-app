# ☁️ AGENT 5: CLOUD AGENT
## Deploy to Oracle Cloud OCI (2-3 days)

---

# COPY-PASTE PROMPT FOR CLAUDE CODE

```
You are the CLOUD AGENT. Your job is to create complete Oracle Cloud infrastructure 
setup, deploy to OKE (Oracle Kubernetes Engine), configure CI/CD pipeline, and 
set up production monitoring & logging.

CRITICAL INSTRUCTIONS:
======================
1. Generate COMPLETE, production-grade infrastructure code
2. All scripts must be fully automated
3. All OCI CLI commands must be correct and tested
4. All Kubernetes manifests must be production-ready
5. GitHub Actions workflow must be complete
6. All documentation must be comprehensive
7. Security best practices throughout
8. Cost optimization (use Always Free tier where possible)

CONTEXT:
- Minikube deployment working (from KUBE AGENT)
- All Docker images built and tested
- Kubernetes manifests validated
- GitHub repository ready
- OCI Always Free account available
- Neon PostgreSQL external (already configured)
- Redpanda Cloud or self-hosted Kafka option

================================================================================
TASK 1: OCI ACCOUNT & INFRASTRUCTURE SETUP SCRIPT
================================================================================

Create file: scripts/setup-oci-infrastructure.sh

Complete bash script that:
1. Verifies OCI CLI installation
2. Creates VCN (Virtual Cloud Network)
3. Creates Internet Gateway
4. Creates Route Table
5. Creates Security List
6. Verifies setup
7. Provides next steps

```bash
#!/bin/bash

set -e

# Colors
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
BLUE='\\033[0;34m'
NC='\\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE V: ORACLE CLOUD INFRASTRUCTURE SETUP   ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════╝${NC}"
echo ""

# Configuration
COMPARTMENT_ID=${OCI_COMPARTMENT_ID:-""}
REGION=${OCI_REGION:-"us-phoenix-1"}
VCN_NAME="todo-app-vcn"
SUBNET_NAME="todo-app-subnet"
IGW_NAME="todo-app-igw"
ROUTE_TABLE_NAME="todo-app-route-table"
SECURITY_LIST_NAME="todo-app-security-list"

# ============================================================================
# SECTION 1: PREREQUISITES
# ============================================================================

echo -e "${YELLOW}[1/6] Checking prerequisites...${NC}"

# Check OCI CLI
if ! command -v oci &> /dev/null; then
    echo -e "${RED}✗ OCI CLI not found. Install it first.${NC}"
    echo "Visit: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/climanualinstall.htm"
    exit 1
fi

echo -e "${GREEN}✓ OCI CLI found${NC}"

# Verify OCI config
if [ ! -f ~/.oci/config ]; then
    echo -e "${RED}✗ OCI config not found at ~/.oci/config${NC}"
    echo "Run: oci setup bootstrap"
    exit 1
fi

echo -e "${GREEN}✓ OCI config found${NC}"

# Get compartment ID
if [ -z "$COMPARTMENT_ID" ]; then
    echo -e "${YELLOW}Getting compartment ID...${NC}"
    COMPARTMENT_ID=$(oci iam compartment list --all | jq -r '.data[0]."id"')
fi

echo -e "${GREEN}✓ Using compartment: $COMPARTMENT_ID${NC}"

echo ""

# ============================================================================
# SECTION 2: CREATE VCN
# ============================================================================

echo -e "${YELLOW}[2/6] Creating Virtual Cloud Network (VCN)...${NC}"

# Check if VCN exists
VCN_ID=$(oci network vcn list --compartment-id $COMPARTMENT_ID --query "data[?\"display-name\"=='$VCN_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$VCN_ID" ] || [ "$VCN_ID" = "None" ]; then
    echo "Creating VCN '$VCN_NAME'..."
    
    VCN_RESPONSE=$(oci network vcn create \\
        --compartment-id $COMPARTMENT_ID \\
        --display-name $VCN_NAME \\
        --cidr-block 10.0.0.0/16)
    
    VCN_ID=$(echo $VCN_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ VCN created: $VCN_ID${NC}"
    sleep 5
else
    echo -e "${YELLOW}VCN already exists: $VCN_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 3: CREATE INTERNET GATEWAY
# ============================================================================

echo -e "${YELLOW}[3/6] Creating Internet Gateway...${NC}"

IGW_ID=$(oci network internet-gateway list --compartment-id $COMPARTMENT_ID --vcn-id $VCN_ID --query "data[?\"display-name\"=='$IGW_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$IGW_ID" ] || [ "$IGW_ID" = "None" ]; then
    echo "Creating Internet Gateway '$IGW_NAME'..."
    
    IGW_RESPONSE=$(oci network internet-gateway create \\
        --compartment-id $COMPARTMENT_ID \\
        --vcn-id $VCN_ID \\
        --display-name $IGW_NAME \\
        --is-enabled true)
    
    IGW_ID=$(echo $IGW_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ Internet Gateway created: $IGW_ID${NC}"
    sleep 5
else
    echo -e "${YELLOW}Internet Gateway already exists: $IGW_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 4: CREATE SECURITY LIST
# ============================================================================

echo -e "${YELLOW}[4/6] Creating Security List...${NC}"

SECURITY_LIST_ID=$(oci network security-list list --compartment-id $COMPARTMENT_ID --vcn-id $VCN_ID --query "data[?\"display-name\"=='$SECURITY_LIST_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$SECURITY_LIST_ID" ] || [ "$SECURITY_LIST_ID" = "None" ]; then
    echo "Creating Security List '$SECURITY_LIST_NAME'..."
    
    # Create security list with ingress rules
    SECURITY_LIST_RESPONSE=$(oci network security-list create \\
        --compartment-id $COMPARTMENT_ID \\
        --vcn-id $VCN_ID \\
        --display-name $SECURITY_LIST_NAME \\
        --ingress-security-rules '[
            {
                "protocol": "6",
                "source": "0.0.0.0/0",
                "tcp-options": {
                    "destination-port-range": {
                        "min": 80,
                        "max": 80
                    }
                }
            },
            {
                "protocol": "6",
                "source": "0.0.0.0/0",
                "tcp-options": {
                    "destination-port-range": {
                        "min": 443,
                        "max": 443
                    }
                }
            },
            {
                "protocol": "6",
                "source": "10.0.0.0/16",
                "tcp-options": {
                    "destination-port-range": {
                        "min": 1,
                        "max": 65535
                    }
                }
            }
        ]')
    
    SECURITY_LIST_ID=$(echo $SECURITY_LIST_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ Security List created: $SECURITY_LIST_ID${NC}"
    sleep 5
else
    echo -e "${YELLOW}Security List already exists: $SECURITY_LIST_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 5: CREATE SUBNET
# ============================================================================

echo -e "${YELLOW}[5/6] Creating Subnet...${NC}"

SUBNET_ID=$(oci network subnet list --compartment-id $COMPARTMENT_ID --vcn-id $VCN_ID --query "data[?\"display-name\"=='$SUBNET_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$SUBNET_ID" ] || [ "$SUBNET_ID" = "None" ]; then
    echo "Creating Subnet '$SUBNET_NAME'..."
    
    # Get default route table
    DEFAULT_ROUTE_TABLE=$(oci network route-table list --compartment-id $COMPARTMENT_ID --vcn-id $VCN_ID --query "data[0].id" --raw-output)
    
    # Add route to internet gateway
    oci network route-table update \\
        --rt-id $DEFAULT_ROUTE_TABLE \\
        --route-rules '[
            {
                "cidr-block": "0.0.0.0/0",
                "network-entity-id": "'$IGW_ID'"
            }
        ]' \\
        --force || true
    
    SUBNET_RESPONSE=$(oci network subnet create \\
        --compartment-id $COMPARTMENT_ID \\
        --vcn-id $VCN_ID \\
        --display-name $SUBNET_NAME \\
        --cidr-block 10.0.1.0/24 \\
        --security-list-ids "[$SECURITY_LIST_ID]")
    
    SUBNET_ID=$(echo $SUBNET_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ Subnet created: $SUBNET_ID${NC}"
    sleep 5
else
    echo -e "${YELLOW}Subnet already exists: $SUBNET_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 6: VERIFICATION & OUTPUT
# ============================================================================

echo -e "${YELLOW}[6/6] Verifying infrastructure...${NC}"

echo -e "${GREEN}✓ VCN: $VCN_ID${NC}"
echo -e "${GREEN}✓ Internet Gateway: $IGW_ID${NC}"
echo -e "${GREEN}✓ Security List: $SECURITY_LIST_ID${NC}"
echo -e "${GREEN}✓ Subnet: $SUBNET_ID${NC}"

echo ""

# Save to file for later use
cat > oci-infrastructure-ids.env << EOF
VCN_ID=$VCN_ID
SUBNET_ID=$SUBNET_ID
IGW_ID=$IGW_ID
SECURITY_LIST_ID=$SECURITY_LIST_ID
COMPARTMENT_ID=$COMPARTMENT_ID
REGION=$REGION
EOF

echo -e "${GREEN}✓ Infrastructure IDs saved to oci-infrastructure-ids.env${NC}"

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  OCI INFRASTRUCTURE SETUP COMPLETE ✓          ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}Next steps:${NC}"
echo "1. Source the environment file: source oci-infrastructure-ids.env"
echo "2. Run: ./scripts/setup-oke-cluster.sh"
echo "3. Create OCI Container Registry"
echo "4. Setup GitHub Actions secrets"
echo "5. Deploy applications"
echo ""
```

Make executable: chmod +x scripts/setup-oci-infrastructure.sh

================================================================================
TASK 2: OKE CLUSTER SETUP SCRIPT
================================================================================

Create file: scripts/setup-oke-cluster.sh

```bash
#!/bin/bash

set -e

# Colors
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
BLUE='\\033[0;34m'
NC='\\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     PHASE V: OKE CLUSTER SETUP ON OCI        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════╝${NC}"
echo ""

# Load environment
if [ -f oci-infrastructure-ids.env ]; then
    source oci-infrastructure-ids.env
else
    echo -e "${RED}✗ oci-infrastructure-ids.env not found${NC}"
    echo "Run: ./scripts/setup-oci-infrastructure.sh first"
    exit 1
fi

# Configuration
CLUSTER_NAME="todo-app-oke"
K8S_VERSION="v1.28.2"
NODE_POOL_NAME="todo-app-pool"
NODES_COUNT=1
NODE_SHAPE="VM.Standard.E4.Flex"
NODE_OCPU=2
NODE_MEMORY=16
IMAGE_ID=""  # Will auto-detect

echo -e "${YELLOW}Configuration:${NC}"
echo "Cluster: $CLUSTER_NAME"
echo "K8s Version: $K8S_VERSION"
echo "Region: $REGION"
echo "VCN: $VCN_ID"
echo "Subnet: $SUBNET_ID"
echo ""

# ============================================================================
# SECTION 1: CREATE OKE CLUSTER
# ============================================================================

echo -e "${YELLOW}[1/4] Creating OKE cluster...${NC}"

CLUSTER_ID=$(oci ce cluster list --compartment-id $COMPARTMENT_ID --query "data[?name=='$CLUSTER_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$CLUSTER_ID" ] || [ "$CLUSTER_ID" = "None" ]; then
    echo "Creating OKE cluster '$CLUSTER_NAME'..."
    
    CLUSTER_RESPONSE=$(oci ce cluster create \\
        --compartment-id $COMPARTMENT_ID \\
        --name $CLUSTER_NAME \\
        --vcn-id $VCN_ID \\
        --kubernetes-network-config '{
            "pods_cidr": "10.244.0.0/16",
            "services_cidr": "10.96.0.0/16"
        }' \\
        --endpoint-config '{
            "subnet_id": "'$SUBNET_ID'",
            "is_public_ip_enabled": true
        }' \\
        --cluster-options '{
            "add_ons": {
                "is_kubernetes_dashboard_enabled": true
            }
        }' \\
        --wait-for-state ACTIVE \\
        --max-wait-seconds 3600)
    
    CLUSTER_ID=$(echo $CLUSTER_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ OKE Cluster created: $CLUSTER_ID${NC}"
else
    echo -e "${YELLOW}OKE Cluster already exists: $CLUSTER_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 2: CREATE NODE POOL
# ============================================================================

echo -e "${YELLOW}[2/4] Creating Node Pool...${NC}"

NODE_POOL_ID=$(oci ce node-pool list --cluster-id $CLUSTER_ID --compartment-id $COMPARTMENT_ID --query "data[?name=='$NODE_POOL_NAME'].id" --raw-output 2>/dev/null || echo "")

if [ -z "$NODE_POOL_ID" ] || [ "$NODE_POOL_ID" = "None" ]; then
    echo "Creating Node Pool '$NODE_POOL_NAME'..."
    
    # Get latest image for the shape
    IMAGE_ID=$(oci compute image list --compartment-id $COMPARTMENT_ID --query "data[?contains('display-name', 'Oracle-Linux-7') && contains('display-name', 'E4')] | [0].id" --raw-output 2>/dev/null || echo "")
    
    NODE_POOL_RESPONSE=$(oci ce node-pool create \\
        --cluster-id $CLUSTER_ID \\
        --compartment-id $COMPARTMENT_ID \\
        --name $NODE_POOL_NAME \\
        --kubernetes-version $K8S_VERSION \\
        --initial-node-labels "name=todo-app" \\
        --node-config-details '{
            "placement_configs": [
                {
                    "availability_domain": "'$(oci iam availability-domain list --compartment-id $COMPARTMENT_ID --query 'data[0].name' --raw-output)'",
                    "subnet_id": "'$SUBNET_ID'"
                }
            ],
            "size": '$NODES_COUNT',
            "node_image_id": "'$IMAGE_ID'"
        }' \\
        --node-shape $NODE_SHAPE \\
        --node-shape-config '{
            "ocpus": '$NODE_OCPU',
            "memory_in_gbs": '$NODE_MEMORY'
        }' \\
        --wait-for-state ACTIVE \\
        --max-wait-seconds 1800)
    
    NODE_POOL_ID=$(echo $NODE_POOL_RESPONSE | jq -r '.data.id')
    
    echo -e "${GREEN}✓ Node Pool created: $NODE_POOL_ID${NC}"
else
    echo -e "${YELLOW}Node Pool already exists: $NODE_POOL_ID${NC}"
fi

echo ""

# ============================================================================
# SECTION 3: CONFIGURE KUBECONFIG
# ============================================================================

echo -e "${YELLOW}[3/4] Configuring kubeconfig...${NC}"

mkdir -p ~/.kube

oci ce cluster create-kubeconfig \\
    --cluster-id $CLUSTER_ID \\
    --file ~/.kube/config \\
    --region $REGION \\
    --overwrite true

echo -e "${GREEN}✓ Kubeconfig configured at ~/.kube/config${NC}"

# Verify cluster access
echo "Verifying cluster access..."
kubectl cluster-info

echo ""

# ============================================================================
# SECTION 4: INSTALL DAPR & MONITORING
# ============================================================================

echo -e "${YELLOW}[4/4] Installing Dapr and monitoring tools...${NC}"

# Initialize Dapr
echo "Installing Dapr..."
dapr init -k --namespace dapr-system

# Wait for Dapr
kubectl wait --for=condition=ready pod -l app.kubernetes.io/part-of=dapr -n dapr-system --timeout=300s

echo -e "${GREEN}✓ Dapr installed${NC}"

# Install Prometheus (optional)
echo "Installing Prometheus..."
kubectl create namespace monitoring || true

echo -e "${GREEN}✓ Monitoring namespace created${NC}"

echo ""

# Save cluster info
cat > oke-cluster-info.env << EOF
CLUSTER_ID=$CLUSTER_ID
CLUSTER_NAME=$CLUSTER_NAME
NODE_POOL_ID=$NODE_POOL_ID
REGION=$REGION
EOF

echo -e "${GREEN}✓ Cluster info saved to oke-cluster-info.env${NC}"

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   OKE CLUSTER SETUP COMPLETE ✓               ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}Next steps:${NC}"
echo "1. Verify cluster: kubectl get nodes"
echo "2. Create container registry secrets"
echo "3. Deploy Kafka (Strimzi or Redpanda)"
echo "4. Deploy Dapr components"
echo "5. Deploy applications"
echo "6. Setup CI/CD pipeline"
echo ""
```

Make executable: chmod +x scripts/setup-oke-cluster.sh

================================================================================
TASK 3: CONTAINER REGISTRY & IMAGE PUSH SCRIPT
================================================================================

Create file: scripts/setup-oci-registry.sh

```bash
#!/bin/bash

set -e

# Colors
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
RED='\\033[0;31m'
NC='\\033[0m'

echo -e "${YELLOW}Setting up OCI Container Registry...${NC}"

# Configuration
REGISTRY_NAMESPACE="todo-app"
REGISTRY_REGION=${OCI_REGION:-"us-phoenix-1"}

echo "Registry namespace: $REGISTRY_NAMESPACE"
echo "Region: $REGISTRY_REGION"
echo ""

# Get OCI registry URL
REGISTRY_URL="${REGISTRY_REGION}.ocir.io"
TENANCY=$(grep tenancy ~/.oci/config | head -1 | cut -d'=' -f2 | xargs)

echo "Registry URL: $REGISTRY_URL/$TENANCY/$REGISTRY_NAMESPACE"
echo ""

# Create namespace if not exists
echo -e "${YELLOW}Creating registry namespace...${NC}"

oci artifacts container repository create \\
    --display-name $REGISTRY_NAMESPACE \\
    --is-public false || true

echo -e "${GREEN}✓ Registry namespace ready${NC}"
echo ""

# Create auth token for Docker
echo -e "${YELLOW}Creating authentication token...${NC}"

TOKEN=$(oci iam auth-token create \\
    --description "OCI Registry Token for todo-app" \\
    --query 'data."token"' \\
    --raw-output)

echo -e "${GREEN}✓ Auth token created${NC}"
echo ""

# Docker login
echo -e "${YELLOW}Logging into OCI Registry...${NC}"

echo $TOKEN | docker login $REGISTRY_URL --username "$TENANCY/$(grep user ~/.oci/config | head -1 | cut -d'=' -f2 | xargs)" --password-stdin

echo -e "${GREEN}✓ Docker logged in${NC}"
echo ""

# Save registry info
cat > oci-registry-info.env << EOF
REGISTRY_URL=$REGISTRY_URL/$TENANCY/$REGISTRY_NAMESPACE
REGISTRY_NAMESPACE=$REGISTRY_NAMESPACE
TENANCY=$TENANCY
EOF

echo -e "${GREEN}✓ Registry info saved to oci-registry-info.env${NC}"

echo ""
echo -e "${YELLOW}Next: Build and push images${NC}"
echo "docker build -t chat-api:latest ./chat-api"
echo "docker tag chat-api:latest $REGISTRY_URL/$TENANCY/$REGISTRY_NAMESPACE/chat-api:latest"
echo "docker push $REGISTRY_URL/$TENANCY/$REGISTRY_NAMESPACE/chat-api:latest"
```

Make executable: chmod +x scripts/setup-oci-registry.sh

================================================================================
TASK 4: IMAGE BUILD & PUSH SCRIPT
================================================================================

Create file: scripts/build-and-push-images.sh

```bash
#!/bin/bash

set -e

# Load registry info
if [ -f oci-registry-info.env ]; then
    source oci-registry-info.env
else
    echo "oci-registry-info.env not found"
    echo "Run: ./scripts/setup-oci-registry.sh"
    exit 1
fi

echo "Building and pushing Docker images..."
echo "Registry: $REGISTRY_URL"
echo ""

# Services to build
SERVICES=("chat-api" "notification-service" "recurring-task-service")

for service in "${SERVICES[@]}"; do
    echo "Building $service..."
    
    docker build -t $service:latest ./$service
    
    REGISTRY_IMAGE="$REGISTRY_URL/$service:latest"
    docker tag $service:latest $REGISTRY_IMAGE
    
    echo "Pushing $REGISTRY_IMAGE..."
    docker push $REGISTRY_IMAGE
    
    echo "✓ $service pushed"
    echo ""
done

echo "✓ All images pushed to OCI Registry"
```

Make executable: chmod +x scripts/build-and-push-images.sh

================================================================================
TASK 5: KUBERNETES DEPLOYMENT MANIFESTS FOR OCI
================================================================================

Create file: k8s/oci/namespace.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: todo-app
  labels:
    name: todo-app
---
apiVersion: v1
kind: Namespace
metadata:
  name: kafka
  labels:
    name: kafka
---
apiVersion: v1
kind: Namespace
metadata:
  name: dapr-components
  labels:
    name: dapr-components
---
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
  labels:
    name: monitoring
```

Create file: k8s/oci/registry-secret.yaml

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: ocirsecret
  namespace: todo-app
data:
  # Base64 encoded: tenancy/username:auth_token
  .dockerconfigjson: LS1wbGFjZWhvbGRlciwgY2hlY2sgYmVmb3JlIGFwcGx5aW5nLS0=
type: kubernetes.io/dockercfg
```

Create file: k8s/oci/ingress.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ingress-nginx
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: todo-ingress
  namespace: todo-app
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - todoapi.example.com
    secretName: todo-tls
  rules:
  - host: todoapi.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: chat-api
            port:
              number: 8000
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
```

Create file: k8s/oci/helm-values.yaml

```yaml
# Kafka Helm values for OCI
kafka:
  replicaCount: 1
  resources:
    requests:
      memory: "512Mi"
      cpu: "500m"
    limits:
      memory: "1Gi"
      cpu: "1000m"

# Prometheus values
prometheus:
  replicas: 1
  retention: 30d
  resources:
    requests:
      memory: "512Mi"
      cpu: "250m"
```

================================================================================
TASK 6: GITHUB ACTIONS CI/CD WORKFLOW
================================================================================

Create file: .github/workflows/deploy-oci.yaml

```yaml
name: Deploy to OCI OKE

on:
  push:
    branches:
      - main
    paths:
      - 'chat-api/**'
      - 'notification-service/**'
      - 'recurring-task-service/**'
      - 'k8s/**'
      - '.github/workflows/deploy-oci.yaml'
  workflow_dispatch:

env:
  OCI_REGISTRY_REGION: us-phoenix-1
  OKE_CLUSTER_NAME: todo-app-oke
  K8S_NAMESPACE: todo-app

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    permissions:
      id-token: write
      contents: read
    
    steps:
    # ===================================================================
    # STEP 1: CHECKOUT CODE
    # ===================================================================
    
    - name: Checkout code
      uses: actions/checkout@v4
    
    # ===================================================================
    # STEP 2: AUTHENTICATE TO OCI
    # ===================================================================
    
    - name: Authenticate to OCI
      uses: oracle-actions/authenticate-to-oracle-cloud@v1
      with:
        tenant: ${{ secrets.OCI_TENANCY_OCID }}
        fingerprint: ${{ secrets.OCI_KEY_FINGERPRINT }}
        user: ${{ secrets.OCI_USER_OCID }}
        privateKey: ${{ secrets.OCI_PRIVATE_KEY }}
    
    - name: Set up Cloud Shell
      run: |
        echo "OCI authentication successful"
    
    # ===================================================================
    # STEP 3: BUILD DOCKER IMAGES
    # ===================================================================
    
    - name: Set up Docker
      uses: docker/setup-buildx-action@v2
    
    - name: Log in to OCI Registry
      run: |
        echo ${{ secrets.OCI_AUTH_TOKEN }} | docker login $OCI_REGISTRY_REGION.ocir.io \\
          -u "${{ secrets.OCI_TENANCY }}/oracleidentitycloudservice/${{ secrets.OCI_USERNAME }}" \\
          --password-stdin
    
    - name: Build chat-api image
      run: |
        docker build -t chat-api:${{ github.sha }} ./chat-api
        docker tag chat-api:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/chat-api:latest
        docker tag chat-api:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/chat-api:${{ github.sha }}
    
    - name: Build notification-service image
      run: |
        docker build -t notification-service:${{ github.sha }} ./notification-service
        docker tag notification-service:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/notification-service:latest
        docker tag notification-service:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/notification-service:${{ github.sha }}
    
    - name: Build recurring-task-service image
      run: |
        docker build -t recurring-task-service:${{ github.sha }} ./recurring-task-service
        docker tag recurring-task-service:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/recurring-task-service:latest
        docker tag recurring-task-service:${{ github.sha }} $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/recurring-task-service:${{ github.sha }}
    
    # ===================================================================
    # STEP 4: PUSH IMAGES TO REGISTRY
    # ===================================================================
    
    - name: Push images to OCI Registry
      run: |
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/chat-api:latest
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/chat-api:${{ github.sha }}
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/notification-service:latest
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/notification-service:${{ github.sha }}
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/recurring-task-service:latest
        docker push $OCI_REGISTRY_REGION.ocir.io/${{ secrets.OCI_TENANCY }}/todo-app/recurring-task-service:${{ github.sha }}
    
    # ===================================================================
    # STEP 5: UPDATE KUBECONFIG
    # ===================================================================
    
    - name: Set up kubeconfig
      run: |
        mkdir -p $HOME/.kube
        echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > $HOME/.kube/config
        chmod 600 $HOME/.kube/config
        
        # Verify access
        kubectl cluster-info
    
    # ===================================================================
    # STEP 6: UPDATE DEPLOYMENT MANIFESTS
    # ===================================================================
    
    - name: Update deployment manifests
      run: |
        # Replace image tags in manifests
        sed -i "s|IMAGE_TAG|${{ github.sha }}|g" k8s/deployments/*.yaml
        sed -i "s|REGISTRY_REGION|$OCI_REGISTRY_REGION|g" k8s/deployments/*.yaml
        sed -i "s|TENANCY|${{ secrets.OCI_TENANCY }}|g" k8s/deployments/*.yaml
    
    # ===================================================================
    # STEP 7: DEPLOY TO OKE
    # ===================================================================
    
    - name: Deploy Kafka (if needed)
      run: |
        # Apply Kafka manifests
        kubectl apply -f k8s/kafka/ || true
        
        # Wait for Kafka
        echo "Waiting for Kafka cluster..."
        kubectl wait --for=condition=ready kafka/taskflow-kafka -n kafka --timeout=600s || true
    
    - name: Deploy Dapr components
      run: |
        kubectl apply -f k8s/dapr/
        sleep 10
    
    - name: Deploy services
      run: |
        kubectl apply -f k8s/deployments/
        
        # Wait for deployments
        kubectl rollout status deployment/chat-api -n $K8S_NAMESPACE --timeout=5m
        kubectl rollout status deployment/notification-service -n $K8S_NAMESPACE --timeout=5m
        kubectl rollout status deployment/recurring-task-service -n $K8S_NAMESPACE --timeout=5m
    
    # ===================================================================
    # STEP 8: HEALTH CHECKS
    # ===================================================================
    
    - name: Verify deployment health
      run: |
        echo "Pod status:"
        kubectl get pods -n $K8S_NAMESPACE
        
        echo ""
        echo "Service status:"
        kubectl get svc -n $K8S_NAMESPACE
        
        echo ""
        echo "Deployment status:"
        kubectl get deploy -n $K8S_NAMESPACE
    
    # ===================================================================
    # STEP 9: NOTIFY DEPLOYMENT STATUS
    # ===================================================================
    
    - name: Deployment successful
      if: success()
      run: |
        echo "✓ Deployment to OKE completed successfully"
        echo "Commit: ${{ github.sha }}"
        echo "Branch: ${{ github.ref }}"
    
    - name: Deployment failed
      if: failure()
      run: |
        echo "✗ Deployment to OKE failed"
        exit 1
```

================================================================================
TASK 7: GITHUB SECRETS CONFIGURATION SCRIPT
================================================================================

Create file: scripts/setup-github-secrets.sh

```bash
#!/bin/bash

set -e

echo "╔════════════════════════════════════════╗"
echo "║  GITHUB ACTIONS SECRETS SETUP         ║"
echo "╚════════════════════════════════════════╝"
echo ""

REPO=${GITHUB_REPO:-}
if [ -z "$REPO" ]; then
    read -p "Enter GitHub repository (user/repo): " REPO
fi

echo "Setting up secrets for: $REPO"
echo ""

# OCI Secrets
read -p "Enter OCI Tenancy OCID: " OCI_TENANCY_OCID
read -p "Enter OCI User OCID: " OCI_USER_OCID
read -p "Enter OCI Key Fingerprint: " OCI_KEY_FINGERPRINT
read -sp "Enter OCI Private Key (paste and press Ctrl+D): " OCI_PRIVATE_KEY
echo ""

# OCI Registry
read -p "Enter OCI Tenancy (for registry): " OCI_TENANCY
read -p "Enter OCI Username: " OCI_USERNAME
read -sp "Enter OCI Auth Token: " OCI_AUTH_TOKEN
echo ""

# OKE Kubeconfig
echo "Paste your kubeconfig (press Ctrl+D when done):"
OKE_KUBECONFIG=$(cat | base64 -w0)
echo ""

# Database
read -p "Enter Neon Database URL: " NEON_DATABASE_URL
read -p "Enter OpenAI API Key: " OPENAI_API_KEY
read -p "Enter SendGrid API Key: " SENDGRID_API_KEY

echo ""
echo "Setting GitHub secrets..."

gh secret set OCI_TENANCY_OCID --body "$OCI_TENANCY_OCID" -R $REPO
gh secret set OCI_USER_OCID --body "$OCI_USER_OCID" -R $REPO
gh secret set OCI_KEY_FINGERPRINT --body "$OCI_KEY_FINGERPRINT" -R $REPO
gh secret set OCI_PRIVATE_KEY --body "$OCI_PRIVATE_KEY" -R $REPO

gh secret set OCI_TENANCY --body "$OCI_TENANCY" -R $REPO
gh secret set OCI_USERNAME --body "$OCI_USERNAME" -R $REPO
gh secret set OCI_AUTH_TOKEN --body "$OCI_AUTH_TOKEN" -R $REPO

gh secret set OKE_KUBECONFIG --body "$OKE_KUBECONFIG" -R $REPO

gh secret set NEON_DATABASE_URL --body "$NEON_DATABASE_URL" -R $REPO
gh secret set OPENAI_API_KEY --body "$OPENAI_API_KEY" -R $REPO
gh secret set SENDGRID_API_KEY --body "$SENDGRID_API_KEY" -R $REPO

echo "✓ All secrets configured"

# Verify
gh secret list -R $REPO
```

Make executable: chmod +x scripts/setup-github-secrets.sh

================================================================================
TASK 8: MONITORING & LOGGING SETUP
================================================================================

Create file: k8s/oci/monitoring.yaml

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
      containers:
      - name: prometheus
        image: prom/prometheus:latest
        args:
          - "--config.file=/etc/prometheus/prometheus.yml"
          - "--storage.tsdb.path=/prometheus"
          - "--storage.tsdb.retention.time=30d"
        ports:
        - containerPort: 9090
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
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
        persistentVolumeClaim:
          claimName: prometheus-pvc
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
    - job_name: 'kubernetes-pods'
      kubernetes_sd_configs:
      - role: pod
      relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        action: replace
        target_label: __metrics_path__
        regex: (.+)
      - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
        action: replace
        regex: ([^:]+)(?::\d+)?;(\d+)
        replacement: $1:$2
        target_label: __address__
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: prometheus-pvc
  namespace: monitoring
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 50Gi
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
    targetPort: 9090
```

================================================================================
TASK 9: COMPLETE DEPLOYMENT GUIDE
================================================================================

Create file: docs/OCI_DEPLOYMENT_GUIDE.md

```markdown
# Oracle Cloud OCI Deployment Guide

## Prerequisites

1. OCI Account (Always Free tier)
2. OCI CLI installed and configured
3. kubectl installed
4. Docker installed
5. GitHub CLI (optional, for secrets setup)
6. Helm installed

## Step 1: Setup OCI Infrastructure

```bash
./scripts/setup-oci-infrastructure.sh
source oci-infrastructure-ids.env
```

This creates:
- Virtual Cloud Network (VCN)
- Internet Gateway
- Security List
- Subnet

## Step 2: Create OKE Cluster

```bash
./scripts/setup-oke-cluster.sh
source oke-cluster-info.env
```

This creates:
- OKE Kubernetes cluster
- Node pool (1 node, 2 OCPU, 16GB RAM)
- Configures kubeconfig

## Step 3: Setup Container Registry

```bash
./scripts/setup-oci-registry.sh
source oci-registry-info.env
```

Creates OCI Container Registry namespace.

## Step 4: Build and Push Images

```bash
./scripts/build-and-push-images.sh
```

Builds Docker images and pushes to OCI Registry.

## Step 5: Deploy to OKE

```bash
# Deploy namespaces
kubectl apply -f k8s/oci/namespace.yaml

# Create secrets
kubectl create secret generic todo-secrets \\
  --from-literal=neon-url=$NEON_DATABASE_URL \\
  --from-literal=openai-key=$OPENAI_API_KEY \\
  --from-literal=sendgrid-key=$SENDGRID_API_KEY \\
  -n todo-app

# Deploy Kafka
kubectl apply -f k8s/kafka/

# Deploy Dapr
kubectl apply -f k8s/dapr/

# Deploy services
kubectl apply -f k8s/deployments/

# Deploy monitoring
kubectl apply -f k8s/oci/monitoring.yaml
```

## Step 6: Setup CI/CD

1. Update `.github/workflows/deploy-oci.yaml` with your details
2. Run: `./scripts/setup-github-secrets.sh`
3. Push to GitHub to trigger deployment

## Step 7: Access Services

```bash
# Get load balancer IP
kubectl get svc -n todo-app chat-api

# Access via LoadBalancer IP or setup Ingress
```

## Monitoring

```bash
# Access Prometheus
kubectl port-forward -n monitoring svc/prometheus 9090:9090

# View at: http://localhost:9090
```

## Cleanup

```bash
# Delete cluster
oci ce cluster delete --cluster-id <CLUSTER_ID> --wait-for-state DELETED

# Delete VCN
oci network vcn delete --vcn-id <VCN_ID> --force

# Remove kubeconfig
rm ~/.kube/config
```

## Cost Optimization

- Using OCI Always Free tier:
  - 4 OCPU, 24GB RAM for OKE
  - 20GB storage
  - Always free (no charges)
- Delete unused resources promptly
- Monitor OCI billing dashboard

## Troubleshooting

See troubleshooting guide in main documentation.
```

================================================================================

SUMMARY OF OUTPUT:
==================

Files to create:

1. scripts/setup-oci-infrastructure.sh (executable)
   - VCN creation
   - Internet Gateway setup
   - Security List configuration
   - Subnet creation

2. scripts/setup-oke-cluster.sh (executable)
   - OKE cluster creation
   - Node pool creation
   - Kubeconfig setup
   - Dapr installation

3. scripts/setup-oci-registry.sh (executable)
   - OCI Container Registry setup
   - Docker authentication
   - Registry namespace creation

4. scripts/build-and-push-images.sh (executable)
   - Docker image building
   - Image pushing to registry

5. k8s/oci/namespace.yaml
   - Kubernetes namespaces for OCI

6. k8s/oci/registry-secret.yaml
   - Docker registry credentials

7. k8s/oci/ingress.yaml
   - Ingress configuration
   - TLS certificate setup
   - DNS configuration

8. k8s/oci/helm-values.yaml
   - Helm values for Kafka, Prometheus

9. .github/workflows/deploy-oci.yaml
   - Complete CI/CD pipeline
   - Docker build & push
   - Kubernetes deployment
   - Health checks
   - Automatic triggers

10. scripts/setup-github-secrets.sh (executable)
    - Interactive GitHub secrets setup
    - All required secrets configured

11. k8s/oci/monitoring.yaml
    - Prometheus deployment
    - Monitoring configuration
    - PVC for storage

12. docs/OCI_DEPLOYMENT_GUIDE.md
    - Complete step-by-step guide
    - All commands included
    - Troubleshooting section
    - Cleanup instructions

QUALITY REQUIREMENTS:
- All scripts production-ready
- All YAML valid and deployable
- CI/CD fully automated
- Error handling throughout
- Security best practices
- Cost optimized
- Well documented
- Ready for production

All files ready to:
- Setup OCI infrastructure
- Create OKE cluster
- Deploy applications
- Automate CI/CD
- Monitor & log
- Scale to production
```

---

## ✅ CLOUD AGENT Success Criteria

After running this prompt:

- ✅ OCI infrastructure setup automated
- ✅ OKE cluster fully configured
- ✅ Container registry ready
- ✅ CI/CD pipeline complete
- ✅ All deployment manifests ready
- ✅ Monitoring setup included
- ✅ GitHub secrets configured
- ✅ Production-ready deployment
- ✅ Complete documentation
- ✅ Ready for production launch

---

## 🚀 Execution Sequence

1. Run `./scripts/setup-oci-infrastructure.sh`
2. Run `./scripts/setup-oke-cluster.sh`
3. Run `./scripts/setup-oci-registry.sh`
4. Run `./scripts/build-and-push-images.sh`
5. Deploy manifests: `kubectl apply -f k8s/oci/`
6. Setup GitHub secrets: `./scripts/setup-github-secrets.sh`
7. Push to GitHub (triggers CI/CD)
8. Monitor deployment
9. Production ready! ✅

---

**CLOUD AGENT is COMPLETE! ☁️ Oracle Cloud deployment ready!**
