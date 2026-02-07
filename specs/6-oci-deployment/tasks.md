# OCI Deployment Tasks (Phase 6)

**Status**: Ready for Execution
**Version**: 1.0
**Date**: 2026-02-07

## Task Structure

Tasks are organized by phase and include:
- Task ID: Unique identifier (T6-XXX)
- Title: Actionable task name
- Description: What needs to be done
- Success Criteria: How to verify completion
- Estimated Effort: Time to complete
- Dependencies: What must be done first

---

## Phase 1: OCI Foundation

### T6-101: Gather OCI Credentials and Access Information

**Title**: Collect OCI account details and API credentials

**Description**:
Gather all required OCI account information for CLI authentication. This is a prerequisite for all infrastructure operations.

**Steps**:
1. Log in to OCI Console (cloud.oracle.com)
2. Navigate to Profile → User Settings
3. Record the following:
   - Tenancy OCID (Profile → Tenancy)
   - User OCID (Profile → User)
   - Region (Profile → Default Region)
4. Generate API signing key:
   - Profile → API Keys → Add API Key
   - Download private key file
   - Note the fingerprint
5. Create auth token for Docker/registry access:
   - Profile → Auth Tokens → Generate Token
   - Save token value (displayed once)

**Success Criteria**:
- [ ] OCI tenancy OCID recorded
- [ ] OCI user OCID recorded
- [ ] API signing key downloaded and fingerprint noted
- [ ] Auth token created and saved
- [ ] All credentials stored securely

**Effort**: 30 minutes
**Dependencies**: None

---

### T6-102: Install and Configure OCI CLI

**Title**: Set up OCI CLI authentication and configuration

**Description**:
Configure the OCI CLI with API credentials for programmatic access to OCI resources.

**Steps**:
1. Verify OCI CLI is installed:
   ```bash
   oci --version  # Should be 3.0+
   ```

2. Configure OCI CLI:
   ```bash
   oci setup config
   ```

   When prompted, enter:
   - Tenancy OCID: From T6-101
   - User OCID: From T6-101
   - API Key fingerprint: From T6-101
   - API private key file path: Path to downloaded key
   - Default region: us-phoenix-1 (or your chosen region)

3. Verify configuration:
   ```bash
   oci iam user get --user-id <USER_OCID>
   ```

4. Save configuration to environment file:
   ```bash
   cat > .env.oci << 'EOF'
   export OCI_TENANCY_OCID="<tenancy-ocid>"
   export OCI_USER_OCID="<user-ocid>"
   export OCI_FINGERPRINT="<api-key-fingerprint>"
   export OCI_KEY_FILE="~/.oci/oci_api_key.pem"
   export OCI_REGION="us-phoenix-1"
   EOF
   ```

**Success Criteria**:
- [ ] `oci --version` returns 3.0+
- [ ] `oci iam user get` succeeds without authentication errors
- [ ] `.env.oci` file created with all credentials
- [ ] Subsequent `oci` commands authenticate successfully

**Effort**: 20 minutes
**Dependencies**: T6-101

---

### T6-103: Create OCI Compartment and Resource Groups

**Title**: Set up compartment for organizing todo-app resources

**Description**:
Create a dedicated OCI Compartment to group all todo-app resources for easier management and billing tracking.

**Steps**:
1. Source OCI credentials:
   ```bash
   source .env.oci
   ```

2. Create compartment:
   ```bash
   COMPARTMENT_RESULT=$(oci iam compartment create \
     --name "todo-app-prod" \
     --description "Production todo-app infrastructure" \
     --compartment-id "$OCI_TENANCY_OCID")

   COMPARTMENT_ID=$(echo $COMPARTMENT_RESULT | jq -r '.data.id')
   echo "COMPARTMENT_ID=$COMPARTMENT_ID" >> .env.oci
   ```

3. Verify compartment creation:
   ```bash
   oci iam compartment list \
     --compartment-id "$OCI_TENANCY_OCID" \
     --query "data[?name=='todo-app-prod']"
   ```

4. Wait for compartment to be ACTIVE:
   ```bash
   while [[ $(oci iam compartment get --compartment-id "$COMPARTMENT_ID" \
     --query "data.lifecycle-state" --raw-output) != "ACTIVE" ]]; do
     echo "Waiting for compartment to be ACTIVE..."
     sleep 10
   done
   ```

**Success Criteria**:
- [ ] Compartment created with name "todo-app-prod"
- [ ] Compartment ID retrieved and stored in .env.oci
- [ ] Compartment is in ACTIVE state
- [ ] Compartment visible in OCI Console

**Effort**: 15 minutes
**Dependencies**: T6-102

---

### T6-104: Create VCN and Network Infrastructure

**Title**: Provision Virtual Cloud Network with subnets and gateways

**Description**:
Create the foundational network infrastructure including VCN, subnets, Internet Gateway, and NAT Gateway for pod and load balancer networking.

**Steps**:
1. Source credentials:
   ```bash
   source .env.oci
   ```

2. Create VCN (10.0.0.0/16):
   ```bash
   VCN_RESULT=$(oci network vcn create \
     --compartment-id "$COMPARTMENT_ID" \
     --cidr-block "10.0.0.0/16" \
     --display-name "todo-app-vcn" \
     --dns-label "todoappdns")

   VCN_ID=$(echo $VCN_RESULT | jq -r '.data.id')
   echo "VCN_ID=$VCN_ID" >> .env.oci
   ```

3. Create Public Subnet (10.0.1.0/24):
   ```bash
   PUBLIC_SUBNET_RESULT=$(oci network subnet create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --cidr-block "10.0.1.0/24" \
     --display-name "todo-app-public-subnet" \
     --dns-label "public")

   PUBLIC_SUBNET_ID=$(echo $PUBLIC_SUBNET_RESULT | jq -r '.data.id')
   echo "PUBLIC_SUBNET_ID=$PUBLIC_SUBNET_ID" >> .env.oci
   ```

4. Create Private Subnet (10.0.2.0/24):
   ```bash
   PRIVATE_SUBNET_RESULT=$(oci network subnet create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --cidr-block "10.0.2.0/24" \
     --display-name "todo-app-private-subnet" \
     --dns-label "private")

   PRIVATE_SUBNET_ID=$(echo $PRIVATE_SUBNET_RESULT | jq -r '.data.id')
   echo "PRIVATE_SUBNET_ID=$PRIVATE_SUBNET_ID" >> .env.oci
   ```

5. Create Internet Gateway:
   ```bash
   IGW_RESULT=$(oci network internet-gateway create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --display-name "todo-app-igw")

   IGW_ID=$(echo $IGW_RESULT | jq -r '.data.id')
   echo "IGW_ID=$IGW_ID" >> .env.oci
   ```

6. Create NAT Gateway:
   ```bash
   NAT_RESULT=$(oci network nat-gateway create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --display-name "todo-app-nat")

   NAT_ID=$(echo $NAT_RESULT | jq -r '.data.id')
   echo "NAT_ID=$NAT_ID" >> .env.oci
   ```

7. Create route table for public subnet:
   ```bash
   PUBLIC_RT_RESULT=$(oci network route-table create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --route-rules \
     "destination=0.0.0.0/0,targetType=INTERNET_GATEWAY,networkEntityId=$IGW_ID" \
     --display-name "public-route-table")

   PUBLIC_RT_ID=$(echo $PUBLIC_RT_RESULT | jq -r '.data.id')
   ```

8. Update public subnet route table:
   ```bash
   oci network subnet update \
     --subnet-id "$PUBLIC_SUBNET_ID" \
     --route-table-id "$PUBLIC_RT_ID"
   ```

9. Create route table for private subnet:
   ```bash
   PRIVATE_RT_RESULT=$(oci network route-table create \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --route-rules \
     "destination=0.0.0.0/0,targetType=NAT_GATEWAY,networkEntityId=$NAT_ID" \
     --display-name "private-route-table")

   PRIVATE_RT_ID=$(echo $PRIVATE_RT_RESULT | jq -r '.data.id')
   ```

10. Update private subnet route table:
    ```bash
    oci network subnet update \
      --subnet-id "$PRIVATE_SUBNET_ID" \
      --route-table-id "$PRIVATE_RT_ID"
    ```

**Success Criteria**:
- [ ] VCN created with CIDR 10.0.0.0/16
- [ ] Public subnet created (10.0.1.0/24)
- [ ] Private subnet created (10.0.2.0/24)
- [ ] Internet Gateway created and attached
- [ ] NAT Gateway created
- [ ] Route tables configured
- [ ] All resource IDs saved to .env.oci

**Effort**: 45 minutes
**Dependencies**: T6-103

---

### T6-105: Configure Security Lists (Firewall Rules)

**Title**: Set up network security groups for ingress/egress traffic

**Description**:
Create security lists to control traffic to and from the OKE cluster, load balancer, and database.

**Steps**:
1. Source credentials:
   ```bash
   source .env.oci
   ```

2. Get default security list for VCN:
   ```bash
   DEFAULT_SL=$(oci network security-list list \
     --compartment-id "$COMPARTMENT_ID" \
     --vcn-id "$VCN_ID" \
     --query "data[0].id" --raw-output)
   ```

3. Update security list - add ingress rules:
   ```bash
   oci network security-list update \
     --security-list-id "$DEFAULT_SL" \
     --ingress-security-rules \
     '[
       {
         "isStateless": false,
         "protocol": "6",
         "source": "0.0.0.0/0",
         "tcpOptions": {
           "destinationPortRange": {
             "min": 80,
             "max": 80
           }
         },
         "description": "Allow HTTP"
       },
       {
         "isStateless": false,
         "protocol": "6",
         "source": "0.0.0.0/0",
         "tcpOptions": {
           "destinationPortRange": {
             "min": 443,
             "max": 443
           }
         },
         "description": "Allow HTTPS"
       },
       {
         "isStateless": false,
         "protocol": "6",
         "source": "10.0.0.0/16",
         "description": "Allow internal VCN traffic"
       }
     ]'
   ```

4. Add egress rules for outbound traffic:
   ```bash
   oci network security-list update \
     --security-list-id "$DEFAULT_SL" \
     --egress-security-rules \
     '[
       {
         "isStateless": false,
         "protocol": "all",
         "destination": "0.0.0.0/0",
         "description": "Allow all outbound"
       }
     ]'
   ```

**Success Criteria**:
- [ ] Security list includes HTTP (80) ingress
- [ ] Security list includes HTTPS (443) ingress
- [ ] Security list includes internal traffic (10.0.0.0/16)
- [ ] Security list includes outbound to 0.0.0.0/0
- [ ] Rules verified in OCI Console

**Effort**: 30 minutes
**Dependencies**: T6-104

---

### T6-106: Provision OKE Cluster

**Title**: Create managed Kubernetes cluster on OCI

**Description**:
Provision the OKE cluster with proper configuration for the todo-app. This is the main Kubernetes control plane.

**Steps**:
1. Source credentials:
   ```bash
   source .env.oci
   ```

2. Create OKE cluster:
   ```bash
   CLUSTER_RESULT=$(oci ce cluster create \
     --name "todo-app-prod" \
     --kubernetes-version "v1.28.0" \
     --vcn-id "$VCN_ID" \
     --compartment-id "$COMPARTMENT_ID" \
     --skip-vcn-delete false \
     --wait-for-state ACTIVE)

   CLUSTER_ID=$(echo $CLUSTER_RESULT | jq -r '.data.id')
   echo "CLUSTER_ID=$CLUSTER_ID" >> .env.oci
   ```

3. Wait for cluster to reach ACTIVE state (~5-10 minutes):
   ```bash
   while [[ $(oci ce cluster get --cluster-id "$CLUSTER_ID" \
     --query "data.lifecycle-state" --raw-output) != "ACTIVE" ]]; do
     echo "Cluster status: $(oci ce cluster get --cluster-id "$CLUSTER_ID" \
       --query "data.lifecycle-state" --raw-output)"
     sleep 30
   done
   echo "Cluster is ACTIVE"
   ```

4. Create node pool (3 nodes, VM.Standard.E4.Flex):
   ```bash
   NODEPOOL_RESULT=$(oci ce node-pool create \
     --cluster-id "$CLUSTER_ID" \
     --compartment-id "$COMPARTMENT_ID" \
     --name "worker-pool-1" \
     --kubernetes-version "v1.28.0" \
     --initial-node-label-keys "type" \
     --initial-node-label-values "worker" \
     --subnet-ids "[$PRIVATE_SUBNET_ID]" \
     --node-shape "VM.Standard.E4.Flex" \
     --node-shape-config '{"ocpus":"2","memoryInGBs":"16"}' \
     --quantity-per-subnet 3)

   NODEPOOL_ID=$(echo $NODEPOOL_RESULT | jq -r '.data.id')
   echo "NODEPOOL_ID=$NODEPOOL_ID" >> .env.oci
   ```

5. Wait for node pool to be ACTIVE:
   ```bash
   while [[ $(oci ce node-pool get --node-pool-id "$NODEPOOL_ID" \
     --query "data.lifecycle-state" --raw-output) != "ACTIVE" ]]; do
     echo "Node pool status: $(oci ce node-pool get --node-pool-id "$NODEPOOL_ID" \
       --query "data.lifecycle-state" --raw-output)"
     sleep 30
   done
   echo "Node pool is ACTIVE"
   ```

6. Get cluster kubeconfig:
   ```bash
   oci ce cluster create-kubeconfig \
     --cluster-id "$CLUSTER_ID" \
     --file ~/.kube/config-oci \
     --region "$OCI_REGION"
   ```

7. Verify cluster connectivity:
   ```bash
   export KUBECONFIG=~/.kube/config-oci
   kubectl cluster-info
   kubectl get nodes -o wide
   ```

**Success Criteria**:
- [ ] OKE cluster created with name "todo-app-prod"
- [ ] Cluster is in ACTIVE state
- [ ] Node pool created with 3 worker nodes
- [ ] Node pool is ACTIVE
- [ ] All 3 nodes are READY
- [ ] kubeconfig downloaded and configured
- [ ] `kubectl get nodes` returns 3 nodes

**Effort**: 60 minutes (includes waiting time)
**Dependencies**: T6-105

---

## Phase 2: Storage and Container Registry

### T6-201: Set Up OCI Container Registry

**Title**: Configure OCIR for image storage and access

**Description**:
Set up the OCI Container Registry (OCIR) for storing Docker images and create credentials for Kubernetes to pull images.

**Steps**:
1. Source credentials:
   ```bash
   source .env.oci
   ```

2. Get registry namespace (same as tenancy name):
   ```bash
   REGISTRY_NAMESPACE=$(oci os ns get --query "data" --raw-output)
   echo "REGISTRY_NAMESPACE=$REGISTRY_NAMESPACE" >> .env.oci
   ```

3. Create auth token for registry access:
   ```bash
   TOKEN_RESULT=$(oci iam auth-token create \
     --user-id "$OCI_USER_OCID" \
     --description "todo-app-oci-registry-token")

   AUTH_TOKEN=$(echo $TOKEN_RESULT | jq -r '.data.token')
   echo "Save this token for later (displayed only once):"
   echo "$AUTH_TOKEN"
   ```

4. Create registry credentials secret in Kubernetes:
   ```bash
   export KUBECONFIG=~/.kube/config-oci

   kubectl create secret docker-registry ocir-secret \
     --docker-server="phx.ocir.io" \
     --docker-username="$REGISTRY_NAMESPACE/$OCI_USER" \
     --docker-password="$AUTH_TOKEN" \
     --docker-email="no-reply@oracle.com" \
     --namespace default
   ```

5. Create secret in all namespaces that need image pulls:
   ```bash
   for ns in monitoring kafka default; do
     kubectl create namespace "$ns" 2>/dev/null || true
     kubectl create secret docker-registry ocir-secret \
       --docker-server="phx.ocir.io" \
       --docker-username="$REGISTRY_NAMESPACE/$OCI_USER" \
       --docker-password="$AUTH_TOKEN" \
       --docker-email="no-reply@oracle.com" \
       --namespace "$ns"
   done
   ```

6. Verify registry access:
   ```bash
   docker login -u "$REGISTRY_NAMESPACE/$OCI_USER" \
     -p "$AUTH_TOKEN" phx.ocir.io

   docker pull phx.ocir.io/library/ubuntu:latest
   ```

**Success Criteria**:
- [ ] Auth token created and saved
- [ ] Registry namespace identified
- [ ] `ocir-secret` created in default namespace
- [ ] `ocir-secret` created in all required namespaces
- [ ] Docker login successful
- [ ] Test image pull successful

**Effort**: 30 minutes
**Dependencies**: T6-106

---

### T6-202: Create OCI Storage Classes and PVCs

**Title**: Configure persistent storage for stateful workloads

**Description**:
Set up OCI Block Volumes as Kubernetes StorageClass and create PersistentVolumeClaims for Kafka, Prometheus, and backups.

**Steps**:
1. Verify Kubernetes connection:
   ```bash
   export KUBECONFIG=~/.kube/config-oci
   kubectl get storageclasses
   ```

2. Create OCI storage classes manifest (k8s/oci/storage-class.yaml):
   ```yaml
   apiVersion: storage.k8s.io/v1
   kind: StorageClass
   metadata:
     name: oci-bv-standard
   provisioner: blockvolume.csi.oraclecloud.com
   parameters:
     vpusPerGB: "10"
   allowVolumeExpansion: true
   ---
   apiVersion: storage.k8s.io/v1
   kind: StorageClass
   metadata:
     name: oci-bv-high-perf
   provisioner: blockvolume.csi.oraclecloud.com
   parameters:
     vpusPerGB: "20"
   allowVolumeExpansion: true
   ```

3. Apply storage classes:
   ```bash
   kubectl apply -f k8s/oci/storage-class.yaml
   ```

4. Verify storage classes:
   ```bash
   kubectl get storageclasses | grep oci-bv
   ```

5. Create PersistentVolumeClaims for Kafka:
   ```bash
   # Create for each kafka broker
   for i in 0 1 2; do
     cat > /tmp/kafka-pvc-$i.yaml << EOF
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: kafka-broker-$i-pvc
     namespace: kafka
   spec:
     accessModes:
       - ReadWriteOnce
     storageClassName: oci-bv-standard
     resources:
       requests:
         storage: 100Gi
   EOF
     kubectl apply -f /tmp/kafka-pvc-$i.yaml
   done
   ```

6. Create PVC for Prometheus:
   ```bash
   cat > /tmp/prometheus-pvc.yaml << EOF
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: prometheus-pvc
     namespace: monitoring
   spec:
     accessModes:
       - ReadWriteOnce
     storageClassName: oci-bv-standard
     resources:
       requests:
         storage: 50Gi
   EOF
   kubectl apply -f /tmp/prometheus-pvc.yaml
   ```

7. Verify PVCs are bound:
   ```bash
   kubectl get pvc -A
   # All PVCs should be Bound
   ```

**Success Criteria**:
- [ ] Storage classes created: oci-bv-standard, oci-bv-high-perf
- [ ] PVCs created for Kafka brokers (3 PVCs × 100Gi)
- [ ] PVC created for Prometheus (50Gi)
- [ ] All PVCs are in Bound state
- [ ] Block Volumes visible in OCI Console

**Effort**: 45 minutes
**Dependencies**: T6-106

---

## Phase 3: Kubernetes Core Services

### T6-301: Create Kubernetes Namespaces

**Title**: Set up namespaces for resource isolation

**Description**:
Create dedicated Kubernetes namespaces for application services, monitoring, and infrastructure components.

**Steps**:
1. Create namespace manifest (k8s/oci/namespace.yaml):
   ```yaml
   apiVersion: v1
   kind: Namespace
   metadata:
     name: default
     labels:
       name: default
   ---
   apiVersion: v1
   kind: Namespace
   metadata:
     name: monitoring
     labels:
       name: monitoring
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
     name: ingress-nginx
     labels:
       name: ingress-nginx
   ```

2. Apply namespaces:
   ```bash
   export KUBECONFIG=~/.kube/config-oci
   kubectl apply -f k8s/oci/namespace.yaml
   ```

3. Verify namespaces:
   ```bash
   kubectl get namespaces
   # Should show: default, kube-system, monitoring, kafka, ingress-nginx
   ```

**Success Criteria**:
- [ ] All namespaces created
- [ ] Namespaces visible in `kubectl get namespaces`
- [ ] default, monitoring, kafka, ingress-nginx all present

**Effort**: 15 minutes
**Dependencies**: T6-106

---

### T6-302: Install NGINX Ingress Controller

**Title**: Deploy ingress controller for external traffic routing

**Description**:
Install NGINX ingress controller to handle HTTP/HTTPS traffic routing to backend services.

**Steps**:
1. Add Helm repository:
   ```bash
   helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
   helm repo update
   ```

2. Install ingress controller:
   ```bash
   helm install nginx-ingress ingress-nginx/ingress-nginx \
     --namespace ingress-nginx \
     --create-namespace \
     --set controller.service.type=LoadBalancer \
     --set controller.metrics.enabled=true \
     --set controller.podAnnotations."prometheus\.io/scrape"=true \
     --set controller.podAnnotations."prometheus\.io/port"=10254
   ```

3. Wait for load balancer to get external IP:
   ```bash
   kubectl get svc -n ingress-nginx
   # Wait for EXTERNAL-IP to be assigned (may take 1-2 minutes)
   ```

4. Save load balancer IP:
   ```bash
   LB_IP=$(kubectl get svc -n ingress-nginx nginx-ingress-ingress-nginx-controller \
     -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
   echo "LOAD_BALANCER_IP=$LB_IP" >> .env.oci
   ```

5. Verify ingress controller:
   ```bash
   kubectl get pods -n ingress-nginx
   kubectl get svc -n ingress-nginx
   ```

**Success Criteria**:
- [ ] Ingress NGINX installed
- [ ] Controller pod is Running
- [ ] LoadBalancer service has EXTERNAL-IP assigned
- [ ] Load balancer IP saved to .env.oci

**Effort**: 30 minutes
**Dependencies**: T6-301

---

### T6-303: Install Cert-Manager for TLS Certificates

**Title**: Deploy cert-manager for automatic HTTPS certificate management

**Description**:
Set up cert-manager with Let's Encrypt integration for automated TLS certificate provisioning and renewal.

**Steps**:
1. Add Helm repository:
   ```bash
   helm repo add jetstack https://charts.jetstack.io
   helm repo update
   ```

2. Install cert-manager:
   ```bash
   helm install cert-manager jetstack/cert-manager \
     --namespace cert-manager \
     --create-namespace \
     --set installCRDs=true \
     --set global.leaderElection.namespace=cert-manager
   ```

3. Wait for cert-manager to be ready:
   ```bash
   kubectl rollout status deployment/cert-manager -n cert-manager
   kubectl rollout status deployment/cert-manager-webhook -n cert-manager
   ```

4. Create ClusterIssuer for Let's Encrypt (k8s/oci/cert-issuer.yaml):
   ```yaml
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

5. Apply ClusterIssuer:
   ```bash
   kubectl apply -f k8s/oci/cert-issuer.yaml
   ```

6. Verify cert-manager:
   ```bash
   kubectl get pods -n cert-manager
   kubectl get clusterissuer
   ```

**Success Criteria**:
- [ ] cert-manager installed
- [ ] All cert-manager pods are Running
- [ ] ClusterIssuer created and Ready
- [ ] ClusterIssuer shows in `kubectl get clusterissuer`

**Effort**: 30 minutes
**Dependencies**: T6-301

---

### T6-304: Create RBAC and Service Accounts

**Title**: Configure Kubernetes role-based access control

**Description**:
Set up service accounts and RBAC rules for least-privilege access to cluster resources.

**Steps**:
1. Create service accounts manifest (k8s/oci/rbac.yaml):
   ```yaml
   apiVersion: v1
   kind: ServiceAccount
   metadata:
     name: backend-sa
     namespace: default
   ---
   apiVersion: v1
   kind: ServiceAccount
   metadata:
     name: frontend-sa
     namespace: default
   ---
   apiVersion: rbac.authorization.k8s.io/v1
   kind: Role
   metadata:
     name: backend-role
     namespace: default
   rules:
   - apiGroups: [""]
     resources: ["configmaps"]
     verbs: ["get", "list", "watch"]
   - apiGroups: [""]
     resources: ["secrets"]
     verbs: ["get"]
   ---
   apiVersion: rbac.authorization.k8s.io/v1
   kind: RoleBinding
   metadata:
     name: backend-rolebinding
     namespace: default
   roleRef:
     apiGroup: rbac.authorization.k8s.io
     kind: Role
     name: backend-role
   subjects:
   - kind: ServiceAccount
     name: backend-sa
     namespace: default
   ```

2. Apply RBAC:
   ```bash
   kubectl apply -f k8s/oci/rbac.yaml
   ```

3. Verify service accounts:
   ```bash
   kubectl get sa -A
   kubectl get roles -A
   kubectl get rolebindings -A
   ```

**Success Criteria**:
- [ ] Service accounts created (backend-sa, frontend-sa)
- [ ] Roles created with appropriate permissions
- [ ] RoleBindings created
- [ ] Service accounts visible in `kubectl get sa`

**Effort**: 30 minutes
**Dependencies**: T6-301

---

## Phase 4: Application Deployment

### T6-401: Deploy Kafka Cluster

**Title**: Deploy Apache Kafka StatefulSet with persistent storage

**Description**:
Deploy Kafka with 3 broker replicas and ZooKeeper coordination for event streaming.

**Steps**:
1. Create Kafka namespace (already done in T6-301)

2. Create Kafka StatefulSet (k8s/kafka/kafka-statefulset.yaml):
   ```yaml
   # See full manifest in k8s/kafka/kafka-statefulset.yaml
   apiVersion: apps/v1
   kind: StatefulSet
   metadata:
     name: kafka
     namespace: kafka
   spec:
     serviceName: kafka
     replicas: 3
     selector:
       matchLabels:
         app: kafka
     template:
       metadata:
         labels:
           app: kafka
       spec:
         containers:
         - name: kafka
           image: confluentinc/cp-kafka:7.4.0
           ports:
           - containerPort: 9092
             name: broker
           - containerPort: 9093
             name: controller
           env:
           - name: KAFKA_BROKER_ID
             valueFrom:
               fieldRef:
                 fieldPath: metadata.ordinal
           - name: KAFKA_ADVERTISED_LISTENERS
             value: PLAINTEXT://kafka-$(KAFKA_BROKER_ID).kafka:9092
           - name: KAFKA_LISTENER_SECURITY_PROTOCOL_MAP
             value: PLAINTEXT:PLAINTEXT
           - name: KAFKA_INTER_BROKER_LISTENER_NAME
             value: PLAINTEXT
           volumeMounts:
           - name: datadir
             mountPath: /var/lib/kafka/data
     volumeClaimTemplates:
     - metadata:
         name: datadir
       spec:
         accessModes: [ "ReadWriteOnce" ]
         storageClassName: "oci-bv-standard"
         resources:
           requests:
             storage: 100Gi
   ```

3. Deploy Kafka:
   ```bash
   kubectl apply -f k8s/kafka/kafka-statefulset.yaml
   ```

4. Wait for Kafka to be ready:
   ```bash
   kubectl rollout status statefulset/kafka -n kafka --timeout=5m
   ```

5. Create Kafka Service:
   ```bash
   cat > /tmp/kafka-service.yaml << EOF
   apiVersion: v1
   kind: Service
   metadata:
     name: kafka
     namespace: kafka
   spec:
     clusterIP: None
     selector:
       app: kafka
     ports:
     - port: 9092
       name: broker
   EOF
   kubectl apply -f /tmp/kafka-service.yaml
   ```

6. Verify Kafka brokers:
   ```bash
   kubectl get pods -n kafka
   # Should show kafka-0, kafka-1, kafka-2 all Running
   ```

**Success Criteria**:
- [ ] Kafka StatefulSet created
- [ ] All 3 Kafka brokers Running (0, 1, 2)
- [ ] Each broker has PVC mounted
- [ ] Kafka service created and accessible

**Effort**: 45 minutes
**Dependencies**: T6-202, T6-301

---

### T6-402: Deploy Backend Service

**Title**: Deploy backend API service with 3 replicas

**Description**:
Deploy the backend application service with proper environment variables, health checks, and service discovery.

**Steps**:
1. Build and push backend image to OCIR:
   ```bash
   source .env.oci
   docker build -f docker/backend.Dockerfile -t backend:latest backend/
   docker tag backend:latest phx.ocir.io/$REGISTRY_NAMESPACE/backend:latest
   docker push phx.ocir.io/$REGISTRY_NAMESPACE/backend:latest
   ```

2. Create backend deployment manifest (k8s/manifests/backend-deployment.yaml):
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: backend
     namespace: default
   spec:
     replicas: 3
     selector:
       matchLabels:
         app: backend
     template:
       metadata:
         labels:
           app: backend
       spec:
         serviceAccountName: backend-sa
         imagePullSecrets:
         - name: ocir-secret
         containers:
         - name: backend
           image: phx.ocir.io/<REGISTRY_NAMESPACE>/backend:latest
           imagePullPolicy: Always
           ports:
           - containerPort: 8000
             name: http
           env:
           - name: DATABASE_URL
             valueFrom:
               secretKeyRef:
                 name: app-secrets
                 key: database-url
           - name: KAFKA_BOOTSTRAP_SERVERS
             value: kafka-0.kafka:9092,kafka-1.kafka:9092,kafka-2.kafka:9092
           resources:
             requests:
               cpu: 200m
               memory: 256Mi
             limits:
               cpu: 1000m
               memory: 1Gi
           livenessProbe:
             httpGet:
               path: /health
               port: 8000
             initialDelaySeconds: 30
             periodSeconds: 10
           readinessProbe:
             httpGet:
               path: /ready
               port: 8000
             initialDelaySeconds: 10
             periodSeconds: 5
   ```

3. Create backend service:
   ```bash
   cat > /tmp/backend-service.yaml << EOF
   apiVersion: v1
   kind: Service
   metadata:
     name: backend
     namespace: default
   spec:
     type: ClusterIP
     selector:
       app: backend
     ports:
     - port: 8000
       name: http
   EOF
   kubectl apply -f /tmp/backend-service.yaml
   ```

4. Deploy backend:
   ```bash
   kubectl apply -f k8s/manifests/backend-deployment.yaml
   ```

5. Wait for deployment:
   ```bash
   kubectl rollout status deployment/backend -n default
   ```

6. Verify backend:
   ```bash
   kubectl get pods -n default -l app=backend
   # Should show 3/3 Running replicas
   ```

**Success Criteria**:
- [ ] Backend image built and pushed to OCIR
- [ ] Backend deployment created
- [ ] All 3 replicas Running and Ready
- [ ] Service created and endpoints available
- [ ] Health checks passing

**Effort**: 45 minutes
**Dependencies**: T6-201, T6-401

---

### T6-403: Deploy Frontend Service

**Title**: Deploy frontend web service with 3 replicas

**Description**:
Deploy the frontend application service with proper routing and health checks.

**Steps**:
1. Build and push frontend image:
   ```bash
   source .env.oci
   docker build -f docker/frontend.Dockerfile -t frontend:latest frontend/
   docker tag frontend:latest phx.ocir.io/$REGISTRY_NAMESPACE/frontend:latest
   docker push phx.ocir.io/$REGISTRY_NAMESPACE/frontend:latest
   ```

2. Create frontend deployment (k8s/manifests/frontend-deployment.yaml):
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: frontend
     namespace: default
   spec:
     replicas: 3
     selector:
       matchLabels:
         app: frontend
     template:
       metadata:
         labels:
           app: frontend
       spec:
         serviceAccountName: frontend-sa
         imagePullSecrets:
         - name: ocir-secret
         containers:
         - name: frontend
           image: phx.ocir.io/<REGISTRY_NAMESPACE>/frontend:latest
           imagePullPolicy: Always
           ports:
           - containerPort: 3000
             name: http
           env:
           - name: BACKEND_URL
             value: http://backend:8000
           resources:
             requests:
               cpu: 100m
               memory: 128Mi
             limits:
               cpu: 500m
               memory: 512Mi
           livenessProbe:
             httpGet:
               path: /
               port: 3000
             initialDelaySeconds: 30
             periodSeconds: 10
           readinessProbe:
             httpGet:
               path: /
               port: 3000
             initialDelaySeconds: 10
             periodSeconds: 5
   ```

3. Create frontend service:
   ```bash
   cat > /tmp/frontend-service.yaml << EOF
   apiVersion: v1
   kind: Service
   metadata:
     name: frontend
     namespace: default
   spec:
     type: ClusterIP
     selector:
       app: frontend
     ports:
     - port: 3000
       name: http
   EOF
   kubectl apply -f /tmp/frontend-service.yaml
   ```

4. Deploy frontend:
   ```bash
   kubectl apply -f k8s/manifests/frontend-deployment.yaml
   ```

5. Wait for deployment:
   ```bash
   kubectl rollout status deployment/frontend -n default
   ```

**Success Criteria**:
- [ ] Frontend image built and pushed
- [ ] Frontend deployment created
- [ ] All 3 replicas Running and Ready
- [ ] Service created
- [ ] Health checks passing

**Effort**: 45 minutes
**Dependencies**: T6-201, T6-402

---

### T6-404: Create Ingress Rules for External Access

**Title**: Configure ingress routing for frontend and backend APIs

**Description**:
Create Ingress resources to route external traffic to frontend and backend services with TLS.

**Steps**:
1. Create Ingress manifest (k8s/oci/ingress.yaml):
   ```yaml
   apiVersion: networking.k8s.io/v1
   kind: Ingress
   metadata:
     name: todo-app-ingress
     namespace: default
     annotations:
       cert-manager.io/cluster-issuer: "letsencrypt-prod"
       nginx.ingress.kubernetes.io/ssl-redirect: "true"
   spec:
     ingressClassName: nginx
     tls:
     - hosts:
       - example.com
       - api.example.com
       secretName: todo-app-tls
     rules:
     - host: example.com
       http:
         paths:
         - path: /
           pathType: Prefix
           backend:
             service:
               name: frontend
               port:
                 number: 3000
     - host: api.example.com
       http:
         paths:
         - path: /
           pathType: Prefix
           backend:
             service:
               name: backend
               port:
                 number: 8000
   ```

2. Apply ingress:
   ```bash
   # Replace example.com with your actual domain
   kubectl apply -f k8s/oci/ingress.yaml
   ```

3. Verify ingress:
   ```bash
   kubectl get ingress -n default
   kubectl describe ingress todo-app-ingress -n default
   ```

4. Check certificate provisioning:
   ```bash
   kubectl get certificate -n default
   # Certificate should be issued automatically
   ```

5. Test ingress access:
   ```bash
   # Update /etc/hosts or use the load balancer IP directly
   curl -k https://$(kubectl get svc -n ingress-nginx \
     nginx-ingress-ingress-nginx-controller -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
   ```

**Success Criteria**:
- [ ] Ingress resource created
- [ ] TLS certificate issued by Let's Encrypt
- [ ] Certificate is valid (not pending)
- [ ] Frontend accessible via HTTPS
- [ ] Backend API accessible via HTTPS

**Effort**: 30 minutes
**Dependencies**: T6-303, T6-402, T6-403

---

## Phase 5: Monitoring and Alerting

### T6-501: Deploy Prometheus for Metrics Collection

**Title**: Deploy Prometheus StatefulSet for metrics scraping and storage

**Description**:
Deploy Prometheus with persistent storage, service monitoring, and alert rule configuration.

**Steps**:
1. Create Prometheus ConfigMap with scrape configs:
   ```bash
   cat > /tmp/prometheus-config.yaml << 'EOF'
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
       alerting:
         alertmanagers:
         - static_configs:
           - targets: ["alertmanager:9093"]
       scrape_configs:
       - job_name: 'kubernetes-apiservers'
         kubernetes_sd_configs:
         - role: endpoints
       - job_name: 'kubernetes-nodes'
         kubernetes_sd_configs:
         - role: node
       - job_name: 'kubernetes-pods'
         kubernetes_sd_configs:
         - role: pod
       - job_name: 'kafka'
         static_configs:
         - targets: ['kafka-0.kafka:9092', 'kafka-1.kafka:9092', 'kafka-2.kafka:9092']
       - job_name: 'backend'
         kubernetes_sd_configs:
         - role: pod
           namespaces:
             names: ['default']
         relabel_configs:
         - source_labels: [__meta_kubernetes_pod_label_app]
           action: keep
           regex: backend
   EOF
   kubectl apply -f /tmp/prometheus-config.yaml
   ```

2. Create Prometheus StatefulSet:
   ```bash
   cat > /tmp/prometheus-statefulset.yaml << 'EOF'
   apiVersion: apps/v1
   kind: StatefulSet
   metadata:
     name: prometheus
     namespace: monitoring
   spec:
     serviceName: prometheus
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
             - "--storage.tsdb.retention.time=15d"
           ports:
           - containerPort: 9090
             name: web
           volumeMounts:
           - name: config
             mountPath: /etc/prometheus
           - name: storage
             mountPath: /prometheus
           resources:
             requests:
               cpu: 100m
               memory: 512Mi
             limits:
               cpu: 500m
               memory: 2Gi
         volumes:
         - name: config
           configMap:
             name: prometheus-config
     volumeClaimTemplates:
     - metadata:
         name: storage
       spec:
         accessModes: ["ReadWriteOnce"]
         storageClassName: "oci-bv-standard"
         resources:
           requests:
             storage: 50Gi
   EOF
   kubectl apply -f /tmp/prometheus-statefulset.yaml
   ```

3. Create Prometheus service:
   ```bash
   cat > /tmp/prometheus-service.yaml << 'EOF'
   apiVersion: v1
   kind: Service
   metadata:
     name: prometheus
     namespace: monitoring
   spec:
     type: ClusterIP
     selector:
       app: prometheus
     ports:
     - port: 9090
       name: web
   EOF
   kubectl apply -f /tmp/prometheus-service.yaml
   ```

4. Wait for Prometheus to be ready:
   ```bash
   kubectl rollout status statefulset/prometheus -n monitoring
   ```

5. Verify Prometheus:
   ```bash
   kubectl get pods -n monitoring -l app=prometheus
   kubectl get pvc -n monitoring
   ```

**Success Criteria**:
- [ ] Prometheus ConfigMap created with scrape configs
- [ ] Prometheus StatefulSet deployed and Running
- [ ] PVC bound and mounted
- [ ] Prometheus service created
- [ ] Prometheus web UI accessible (port 9090)

**Effort**: 45 minutes
**Dependencies**: T6-202, T6-301

---

### T6-502: Deploy Grafana for Dashboards

**Title**: Deploy Grafana for visualizing Prometheus metrics

**Description**:
Deploy Grafana with community dashboards and custom application dashboards.

**Steps**:
1. Add Grafana Helm repository:
   ```bash
   helm repo add grafana https://grafana.github.io/helm-charts
   helm repo update
   ```

2. Create Grafana values file:
   ```bash
   cat > /tmp/grafana-values.yaml << 'EOF'
   replicas: 1
   adminPassword: changeme  # Change this!
   persistence:
     enabled: true
     storageClassName: oci-bv-standard
     size: 10Gi
   datasources:
     datasources.yaml:
       apiVersion: 1
       datasources:
       - name: Prometheus
         type: prometheus
         url: http://prometheus:9090
         access: proxy
         isDefault: true
   dashboardProviders:
     dashboardproviders.yaml:
       apiVersion: 1
       providers:
       - name: 'default'
         orgId: 1
         folder: ''
         type: file
         disableDeletion: false
         updateIntervalSeconds: 10
         allowUiUpdates: true
         options:
           path: /var/lib/grafana/dashboards/default
   dashboards:
     default:
       kubernetes-cluster:
         gnetId: 7249
         revision: 1
       kafka:
         gnetId: 9513
         revision: 3
   EOF
   ```

3. Install Grafana:
   ```bash
   helm install grafana grafana/grafana \
     --namespace monitoring \
     --values /tmp/grafana-values.yaml
   ```

4. Wait for Grafana:
   ```bash
   kubectl rollout status deployment/grafana -n monitoring
   ```

5. Get Grafana admin password:
   ```bash
   kubectl get secret -n monitoring grafana -o jsonpath="{.data.admin-password}" | base64 --decode
   ```

6. Forward port to access Grafana:
   ```bash
   kubectl port-forward -n monitoring svc/grafana 3000:80 &
   # Access: http://localhost:3000 (admin / password)
   ```

**Success Criteria**:
- [ ] Grafana deployed and Running
- [ ] Persistent storage mounted
- [ ] Prometheus datasource configured
- [ ] Community dashboards imported
- [ ] Grafana web UI accessible

**Effort**: 30 minutes
**Dependencies**: T6-501

---

### T6-503: Configure Alert Rules in AlertManager

**Title**: Set up alerting rules and notification channels

**Description**:
Deploy AlertManager with alert rules for monitoring application health and cluster status.

**Steps**:
1. Create alert rules ConfigMap:
   ```bash
   cat > /tmp/alert-rules.yaml << 'EOF'
   apiVersion: v1
   kind: ConfigMap
   metadata:
     name: alert-rules
     namespace: monitoring
   data:
     alert-rules.yml: |
       groups:
       - name: kubernetes_alerts
         interval: 30s
         rules:
         - alert: PodRestartingTooOften
           expr: rate(kube_pod_container_status_restarts_total[1h]) > 0.05
           for: 5m
           annotations:
             summary: "Pod {{ $labels.pod }} restarting too often"
             description: "Pod {{ $labels.namespace }}/{{ $labels.pod }} has restarted {{ $value | humanize }} times in the last hour"
         - alert: HighAPILatency
           expr: histogram_quantile(0.95, http_request_duration_seconds_bucket) > 0.5
           for: 5m
           annotations:
             summary: "API latency p95 > 500ms"
             description: "API p95 latency is {{ $value | humanize }}s"
         - alert: HighErrorRate
           expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
           for: 5m
           annotations:
             summary: "API error rate > 5%"
             description: "Error rate is {{ $value | humanizePercentage }}"
       - name: kafka_alerts
         interval: 30s
         rules:
         - alert: KafkaConsumerLag
           expr: kafka_consumer_lag > 60
           for: 5m
           annotations:
             summary: "Kafka consumer lag > 60 seconds"
             description: "Consumer {{ $labels.consumer }} lag is {{ $value | humanize }}s"
   EOF
   kubectl apply -f /tmp/alert-rules.yaml
   ```

2. Update Prometheus ConfigMap to include alert rules:
   ```bash
   kubectl patch configmap prometheus-config -n monitoring \
     --type merge -p '{"data":{"alert-rules.yml":"$(cat /tmp/alert-rules.yaml | grep alert-rules.yml -A 100)"}}'
   ```

3. Create AlertManager deployment:
   ```bash
   cat > /tmp/alertmanager.yaml << 'EOF'
   apiVersion: v1
   kind: ConfigMap
   metadata:
     name: alertmanager-config
     namespace: monitoring
   data:
     config.yml: |
       global:
         resolve_timeout: 5m
       route:
         receiver: 'default'
       receivers:
       - name: 'default'
         # Add Slack/email webhooks here
   ---
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: alertmanager
     namespace: monitoring
   spec:
     replicas: 1
     selector:
       matchLabels:
         app: alertmanager
     template:
       metadata:
         labels:
           app: alertmanager
       spec:
         containers:
         - name: alertmanager
           image: prom/alertmanager:latest
           args:
             - "--config.file=/etc/alertmanager/config.yml"
             - "--storage.path=/alertmanager"
           ports:
           - containerPort: 9093
           volumeMounts:
           - name: config
             mountPath: /etc/alertmanager
         volumes:
         - name: config
           configMap:
             name: alertmanager-config
   ---
   apiVersion: v1
   kind: Service
   metadata:
     name: alertmanager
     namespace: monitoring
   spec:
     type: ClusterIP
     selector:
       app: alertmanager
     ports:
     - port: 9093
       name: web
   EOF
   kubectl apply -f /tmp/alertmanager.yaml
   ```

4. Verify AlertManager:
   ```bash
   kubectl get pods -n monitoring -l app=alertmanager
   kubectl get svc -n monitoring alertmanager
   ```

**Success Criteria**:
- [ ] Alert rules ConfigMap created
- [ ] AlertManager deployment running
- [ ] AlertManager service created
- [ ] Prometheus configured to use AlertManager
- [ ] Test alert fires and routes correctly

**Effort**: 45 minutes
**Dependencies**: T6-501

---

## Phase 6: Security Hardening

### T6-601: Deploy Network Policies

**Title**: Configure Kubernetes network policies for traffic isolation

**Description**:
Apply network policies to restrict traffic between namespaces and pods.

**Steps**:
1. Create network policy manifest (k8s/oci/network-policies.yaml):
   ```yaml
   # Deny all by default
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: default-deny-all
     namespace: default
   spec:
     podSelector: {}
     policyTypes:
     - Ingress
     - Egress
   ---
   # Allow ingress controller to backend
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: allow-ingress-to-backend
     namespace: default
   spec:
     podSelector:
       matchLabels:
         app: backend
     policyTypes:
     - Ingress
     ingress:
     - from:
       - namespaceSelector:
           matchLabels:
             name: ingress-nginx
       ports:
       - protocol: TCP
         port: 8000
   ---
   # Allow backend to Kafka
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: allow-backend-to-kafka
     namespace: default
   spec:
     podSelector:
       matchLabels:
         app: backend
     policyTypes:
     - Egress
     egress:
     - to:
       - namespaceSelector:
           matchLabels:
             name: kafka
       ports:
       - protocol: TCP
         port: 9092
   ```

2. Apply network policies:
   ```bash
   kubectl apply -f k8s/oci/network-policies.yaml
   ```

3. Verify network policies:
   ```bash
   kubectl get networkpolicy -A
   ```

**Success Criteria**:
- [ ] Network policies created
- [ ] Policies restrict traffic as intended
- [ ] Applications still communicate correctly
- [ ] External traffic blocked as expected

**Effort**: 30 minutes
**Dependencies**: T6-402, T6-403

---

### T6-602: Enable OCI Vault Integration

**Title**: Store secrets in OCI Vault and integrate with Kubernetes

**Description**:
Use OCI Vault for sensitive credentials instead of Kubernetes Secrets.

**Steps**:
1. Create vault in OCI:
   ```bash
   source .env.oci
   VAULT_RESULT=$(oci kms management vault create \
     --compartment-id "$COMPARTMENT_ID" \
     --display-name "todo-app-vault")

   VAULT_ID=$(echo $VAULT_RESULT | jq -r '.data.id')
   echo "VAULT_ID=$VAULT_ID" >> .env.oci
   ```

2. Store database URL in vault:
   ```bash
   oci kms management secret create-base64 \
     --vault-id "$VAULT_ID" \
     --compartment-id "$COMPARTMENT_ID" \
     --secret-name "database-url" \
     --secret-content "postgresql://user:pass@host:5432/todo_db"
   ```

3. Store API keys in vault:
   ```bash
   oci kms management secret create-base64 \
     --vault-id "$VAULT_ID" \
     --compartment-id "$COMPARTMENT_ID" \
     --secret-name "api-key" \
     --secret-content "your-api-key-here"
   ```

4. Create Kubernetes secret for vault access:
   ```bash
   kubectl create secret generic vault-credentials \
     --from-literal=vault-id="$VAULT_ID" \
     -n default
   ```

5. Verify vault secrets:
   ```bash
   oci kms management secret list \
     --compartment-id "$COMPARTMENT_ID"
   ```

**Success Criteria**:
- [ ] OCI Vault created
- [ ] Secrets stored in vault (database URL, API keys)
- [ ] Kubernetes can access vault
- [ ] Secrets retrieved successfully

**Effort**: 30 minutes
**Dependencies**: T6-103

---

### T6-603: Verify TLS Certificates and HTTPS

**Title**: Validate TLS certificate provisioning and HTTPS access

**Description**:
Ensure Let's Encrypt certificates are properly issued and HTTPS is working correctly.

**Steps**:
1. Check certificate status:
   ```bash
   kubectl get certificate -n default
   kubectl describe certificate todo-app-tls -n default
   ```

2. Verify certificate is valid:
   ```bash
   kubectl get secret todo-app-tls -n default -o jsonpath='{.data.tls\.crt}' | \
     base64 -d | openssl x509 -text -noout
   ```

3. Test HTTPS access:
   ```bash
   LB_IP=$(kubectl get svc -n ingress-nginx \
     nginx-ingress-ingress-nginx-controller -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

   curl -k https://$LB_IP
   ```

4. Check certificate expiry:
   ```bash
   kubectl get certificate -n default -o jsonpath='{.items[*].status.renewalTime}'
   ```

**Success Criteria**:
- [ ] Certificate is Issued (not Pending)
- [ ] Certificate valid for 90 days
- [ ] HTTPS access works
- [ ] Certificate renewal is scheduled

**Effort**: 20 minutes
**Dependencies**: T6-303, T6-404

---

## Phase 7: Validation and Testing

### T6-701: Run Health Check Script

**Title**: Comprehensive validation of all deployed components

**Description**:
Execute health check script to verify all infrastructure and services are operational.

**Steps**:
1. Create health check script (scripts/oci-validate.sh):
   ```bash
   #!/bin/bash
   set -e

   echo "=== OCI Deployment Health Check ==="

   # Check OCI CLI
   echo "1. Checking OCI CLI..."
   oci --version

   # Check Kubernetes cluster
   echo "2. Checking Kubernetes cluster..."
   kubectl cluster-info
   kubectl get nodes -o wide

   # Check namespaces
   echo "3. Checking namespaces..."
   kubectl get namespaces

   # Check services
   echo "4. Checking services..."
   kubectl get svc -A

   # Check pods
   echo "5. Checking pods..."
   kubectl get pods -A | grep -v Running || echo "WARNING: Some pods not running"

   # Check ingress
   echo "6. Checking ingress..."
   kubectl get ingress -A

   # Check storage
   echo "7. Checking storage..."
   kubectl get pvc -A

   # Check Prometheus
   echo "8. Checking Prometheus..."
   kubectl get pods -n monitoring -l app=prometheus

   # Check Grafana
   echo "9. Checking Grafana..."
   kubectl get pods -n monitoring -l app=grafana

   # Check Kafka
   echo "10. Checking Kafka..."
   kubectl get statefulset -n kafka

   echo "=== Health Check Complete ==="
   ```

2. Make script executable and run:
   ```bash
   chmod +x scripts/oci-validate.sh
   ./scripts/oci-validate.sh
   ```

**Success Criteria**:
- [ ] All pods Running and Ready
- [ ] All services have endpoints
- [ ] Ingress rules configured
- [ ] PVCs are Bound
- [ ] No errors in health check output

**Effort**: 30 minutes
**Dependencies**: All phase tasks

---

### T6-702: Load Testing and Performance Validation

**Title**: Test application performance under load

**Description**:
Run load tests to validate performance meets SLOs (p95 < 500ms, error rate < 1%).

**Steps**:
1. Install k6 load testing tool:
   ```bash
   # Install k6 or use locust
   ```

2. Create load test script:
   ```bash
   cat > /tmp/load-test.js << 'EOF'
   import http from 'k6/http';
   import { check, sleep } from 'k6';

   export let options = {
     stages: [
       { duration: '30s', target: 50 },
       { duration: '1m30s', target: 100 },
       { duration: '30s', target: 0 }
     ]
   };

   export default function() {
     let res = http.get('http://frontend:3000');
     check(res, {
       'status is 200': (r) => r.status === 200,
       'response time < 500ms': (r) => r.timings.duration < 500
     });
     sleep(1);
   }
   EOF
   ```

3. Run load test:
   ```bash
   k6 run /tmp/load-test.js
   ```

4. Analyze results:
   ```bash
   # Check metrics in Prometheus
   # p95 latency, error rate, throughput
   ```

**Success Criteria**:
- [ ] Load test completes successfully
- [ ] p95 latency < 500ms
- [ ] Error rate < 1%
- [ ] No pod crashes during load test

**Effort**: 45 minutes
**Dependencies**: T6-402, T6-403

---

### T6-703: Security Audit and Compliance Check

**Title**: Verify security policies and compliance

**Description**:
Audit security configuration, RBAC, network policies, and encryption.

**Steps**:
1. Check RBAC:
   ```bash
   kubectl auth can-i list pods --as=system:serviceaccount:default:backend-sa
   kubectl auth can-i list secrets --as=system:serviceaccount:default:backend-sa
   ```

2. Check network policies:
   ```bash
   kubectl get networkpolicy -A
   # Attempt traffic between restricted pods
   ```

3. Check TLS:
   ```bash
   kubectl get certificate -A
   # Verify all certs are issued
   ```

4. Check secrets:
   ```bash
   # Ensure no secrets in logs
   kubectl logs -n default deployment/backend | grep -i password || echo "OK"
   ```

5. Check audit logging:
   ```bash
   # Verify audit logging is enabled
   ```

**Success Criteria**:
- [ ] RBAC properly restricts access
- [ ] Network policies enforce segmentation
- [ ] TLS certificates valid and enforced
- [ ] No secrets exposed in logs
- [ ] Audit logging enabled

**Effort**: 45 minutes
**Dependencies**: T6-601, T6-602, T6-603

---

### T6-704: Disaster Recovery Drill

**Title**: Test backup and recovery procedures

**Description**:
Simulate failure scenarios and validate recovery procedures.

**Steps**:
1. Test pod failure recovery:
   ```bash
   # Delete a pod
   kubectl delete pod -n default deployment/backend-<id>
   # Verify new pod created
   kubectl get pods -n default -l app=backend
   ```

2. Test storage snapshot:
   ```bash
   # Create OCI Block Volume snapshot
   oci bv volume create-snapshot --volume-id <VOLUME_ID>
   ```

3. Test Kafka recovery:
   ```bash
   # Delete a Kafka broker pod
   kubectl delete pod -n kafka kafka-2
   # Verify broker recovers
   kubectl get pods -n kafka
   ```

4. Test cluster upgrade compatibility:
   ```bash
   # Dry-run update of deployments
   ```

**Success Criteria**:
- [ ] Failed pods automatically replaced
- [ ] Data persisted after pod restart
- [ ] Kafka replication maintains consistency
- [ ] No data loss in any failure scenario

**Effort**: 60 minutes
**Dependencies**: All deployment tasks

---

## Summary Table

| Task ID | Title | Effort | Phase | Status |
|---------|-------|--------|-------|--------|
| T6-101 | Gather OCI Credentials | 30 min | 1 | Pending |
| T6-102 | Install OCI CLI | 20 min | 1 | Pending |
| T6-103 | Create Compartment | 15 min | 1 | Pending |
| T6-104 | Create VCN & Network | 45 min | 1 | Pending |
| T6-105 | Configure Security Lists | 30 min | 1 | Pending |
| T6-106 | Provision OKE Cluster | 60 min | 1 | Pending |
| T6-201 | Set Up OCIR | 30 min | 2 | Pending |
| T6-202 | Create Storage Classes | 45 min | 2 | Pending |
| T6-301 | Create Namespaces | 15 min | 3 | Pending |
| T6-302 | Install Ingress | 30 min | 3 | Pending |
| T6-303 | Install Cert-Manager | 30 min | 3 | Pending |
| T6-304 | Create RBAC | 30 min | 3 | Pending |
| T6-401 | Deploy Kafka | 45 min | 4 | Pending |
| T6-402 | Deploy Backend | 45 min | 4 | Pending |
| T6-403 | Deploy Frontend | 45 min | 4 | Pending |
| T6-404 | Create Ingress Rules | 30 min | 4 | Pending |
| T6-501 | Deploy Prometheus | 45 min | 5 | Pending |
| T6-502 | Deploy Grafana | 30 min | 5 | Pending |
| T6-503 | Configure AlertManager | 45 min | 5 | Pending |
| T6-601 | Deploy Network Policies | 30 min | 6 | Pending |
| T6-602 | Enable OCI Vault | 30 min | 6 | Pending |
| T6-603 | Verify TLS | 20 min | 6 | Pending |
| T6-701 | Run Health Checks | 30 min | 7 | Pending |
| T6-702 | Load Testing | 45 min | 7 | Pending |
| T6-703 | Security Audit | 45 min | 7 | Pending |
| T6-704 | DR Drill | 60 min | 7 | Pending |

**Total Effort**: ~24 hours
**Critical Path**: T6-101 → T6-102 → T6-103 → T6-104 → T6-105 → T6-106 → (parallel) T6-201, T6-202 → (parallel) T6-301-304 → T6-401-404 → T6-501-503 → T6-601-603 → T6-701-704

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Owner**: Cloud Architecture Team
