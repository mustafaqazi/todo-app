# Phase V Oracle Cloud Infrastructure (OCI) Production Deployment Specification

**One-line summary**: Complete OCI cloud deployment using Always Free tier (OKE cluster, managed PostgreSQL, Event Streaming, Container Registry) with Terraform IaC, GitHub Actions CI/CD, and comprehensive monitoring via OCI services.

---

## TABLE OF CONTENTS

1. OCI Overview & Always Free Tier
2. Infrastructure as Code (Terraform)
3. OCI Account Setup & Prerequisites
4. Kubernetes (OKE) Cluster Creation
5. Database Setup (OCI PostgreSQL)
6. Kafka Setup (OCI Event Streaming)
7. Container Registry & Image Management
8. Networking & Load Balancer
9. CI/CD Pipeline (GitHub Actions)
10. TLS/Certificate Management
11. Monitoring & Observability
12. Disaster Recovery & Backup
13. Cost Management & Optimization
14. Troubleshooting & Operations
15. Acceptance Criteria

---

## 1. OCI OVERVIEW & ALWAYS FREE TIER

### 1.1 Always Free Tier Eligibility

**OCI Always Free Tier includes**:
- 2 x E2.1.Micro compute instances (1 OCPU, 1 GB RAM each)
- 1 x VM.Standard.E2.1.Micro compute instance (1 OCPU, 1 GB RAM)
- Kubernetes cluster: 3 node pools, up to 8 OCPUs total
- 1 x Autonomous Database (19c, 20 GB)
- 1 x DBaaS PostgreSQL Database (2 OCPUs, 1 GB)
- 100 GB object storage
- 15 GB / month Event Streaming (Kafka-compatible)
- 10 Mbps load balancer bandwidth

**Total estimated monthly cost**: **$0.00**

### 1.2 Regions & Availability

**Recommended region for Always Free**: `us-phoenix-1` (PHX)
- All Always Free resources available
- Low latency to North America
- Sufficient for proof-of-concept

**Other free-tier eligible regions**: us-ashburn-1 (IAD), uk-london-1 (LHR)

### 1.3 Prerequisites

- OCI account (free tier sign-up)
- OCI CLI installed and configured
- Terraform 1.5+
- kubectl 1.27+
- GitHub account (for CI/CD)

---

## 2. INFRASTRUCTURE AS CODE (TERRAFORM)

### 2.1 Terraform Project Structure

```
infra/
├── main.tf              # Main entry point, providers
├── variables.tf         # Input variables and defaults
├── outputs.tf           # Outputs for use by other modules
├── terraform.tfvars     # Variable values (DO NOT COMMIT)
├── .gitignore           # Exclude sensitive files
├── modules/
│   ├── networking/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── oke/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── database/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── kafka/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   └── container-registry/
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
└── environments/
    ├── dev.tfvars       # Development environment
    ├── staging.tfvars   # Staging environment
    └── prod.tfvars      # Production environment
```

### 2.2 Root Terraform Configuration (main.tf)

```hcl
terraform {
  required_version = ">= 1.5"

  required_providers {
    oci = {
      source  = "oracle/oci"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
  }

  # Backend configuration for state management
  backend "s3" {
    bucket         = "todo-app-terraform-state"
    key            = "phase-v/terraform.tfstate"
    region         = "us-phoenix-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}

provider "oci" {
  region           = var.oci_region
  auth             = "APIKey"
  config_file_path = var.oci_config_path
  profile          = var.oci_profile
}

provider "kubernetes" {
  host                   = data.oci_containerengine_cluster.cluster.endpoints[0].kubernetes_endpoint
  client_certificate     = base64decode(data.oci_containerengine_cluster.cluster.metadata[0].client_certificate)
  client_key             = base64decode(data.oci_containerengine_cluster.cluster.metadata[0].client_key)
  cluster_ca_certificate = base64decode(data.oci_containerengine_cluster.cluster.metadata[0].cluster_ca_certificate)
}

# Networking module
module "networking" {
  source = "./modules/networking"

  compartment_id = var.compartment_id
  region         = var.oci_region
  vcn_cidr       = var.vcn_cidr
  public_subnet_cidr = var.public_subnet_cidr
  private_subnet_cidr = var.private_subnet_cidr
}

# OKE module
module "oke" {
  source = "./modules/oke"

  depends_on = [module.networking]

  compartment_id          = var.compartment_id
  cluster_name            = var.cluster_name
  kubernetes_version      = var.kubernetes_version
  vcn_id                  = module.networking.vcn_id
  private_subnet_id       = module.networking.private_subnet_id
  node_pool_size          = var.node_pool_size
  node_instance_type      = var.node_instance_type
  image_id                = var.worker_node_image_id
}

# Database module
module "database" {
  source = "./modules/database"

  compartment_id              = var.compartment_id
  database_name               = var.database_name
  database_admin_password     = var.database_admin_password
  vcn_id                      = module.networking.vcn_id
  private_subnet_id           = module.networking.private_subnet_id
  db_backup_retention_days    = var.db_backup_retention_days
}

# Kafka module
module "kafka" {
  source = "./modules/kafka"

  compartment_id = var.compartment_id
  stream_name    = var.stream_name
  num_partitions = var.kafka_partitions
}

# Container Registry module
module "container_registry" {
  source = "./modules/container-registry"

  compartment_id      = var.compartment_id
  repository_name     = var.registry_repository_name
  is_public           = true
}

output "cluster_endpoint" {
  value = module.oke.cluster_endpoint
}

output "database_connection_string" {
  value     = module.database.connection_string
  sensitive = true
}

output "kafka_brokers" {
  value = module.kafka.bootstrap_servers
}

output "registry_url" {
  value = module.container_registry.registry_url
}
```

### 2.3 Variables Configuration (variables.tf)

```hcl
variable "oci_region" {
  type        = string
  default     = "us-phoenix-1"
  description = "OCI region (Always Free eligible)"
}

variable "compartment_id" {
  type        = string
  description = "OCI compartment ID (root or sub-compartment)"
}

variable "tenancy_ocid" {
  type        = string
  description = "OCI tenancy OCID"
}

variable "oci_config_path" {
  type        = string
  default     = "~/.oci/config"
  description = "Path to OCI CLI config file"
}

variable "oci_profile" {
  type        = string
  default     = "DEFAULT"
  description = "OCI CLI profile to use"
}

# VCN & Networking
variable "vcn_cidr" {
  type        = string
  default     = "10.0.0.0/16"
  description = "CIDR block for VCN"
}

variable "public_subnet_cidr" {
  type        = string
  default     = "10.0.1.0/24"
  description = "CIDR block for public subnet"
}

variable "private_subnet_cidr" {
  type        = string
  default     = "10.0.2.0/24"
  description = "CIDR block for private subnet (OKE nodes)"
}

# OKE
variable "cluster_name" {
  type        = string
  default     = "todo-phase5-cluster"
  description = "Kubernetes cluster name"
}

variable "kubernetes_version" {
  type        = string
  default     = "v1.28.0"
  description = "Kubernetes version"
}

variable "node_pool_size" {
  type        = number
  default     = 2
  description = "Number of worker nodes (Always Free: max 2 x E2.1.Micro + 1 x VM.Standard)"
}

variable "node_instance_type" {
  type        = string
  default     = "VM.Standard.E2.1.Micro"
  description = "Worker node instance type"
}

variable "worker_node_image_id" {
  type        = string
  default     = ""  # Fetch latest Oracle Linux image
  description = "Worker node image ID (auto-fetch if empty)"
}

# Database
variable "database_name" {
  type        = string
  default     = "tododb"
  description = "PostgreSQL database name"
}

variable "database_admin_password" {
  type        = string
  sensitive   = true
  description = "PostgreSQL admin password (generate and store in OCI Vault)"
}

variable "db_backup_retention_days" {
  type        = number
  default     = 7
  description = "Database backup retention in days"
}

# Kafka
variable "stream_name" {
  type        = string
  default     = "todo-phase5-stream"
  description = "OCI Event Streaming stream name"
}

variable "kafka_partitions" {
  type        = number
  default     = 3
  description = "Number of partitions for Kafka stream"
}

# Container Registry
variable "registry_repository_name" {
  type        = string
  default     = "todo-app"
  description = "Container Registry repository name"
}
```

### 2.4 Terraform Environment Files (tfvars)

```hcl
# infra/environments/prod.tfvars
oci_region              = "us-phoenix-1"
cluster_name            = "todo-app-prod"
kubernetes_version      = "v1.28.0"
node_pool_size          = 3
database_name           = "tododb_prod"
db_backup_retention_days = 7
kafka_partitions        = 3
```

---

## 3. OCI ACCOUNT SETUP & PREREQUISITES

### 3.1 Create OCI Free Tier Account

```bash
# Visit https://www.oracle.com/cloud/free/
# Sign up for Always Free account
# Note: compartment_id from console

# Verify account
oci iam compartment list --auth api_key
```

### 3.2 Configure OCI CLI

```bash
# Generate API key pair
openssl genrsa -out ~/.oci/oci_api_key.pem 2048
openssl rsa -pubout -in ~/.oci/oci_api_key.pem -out ~/.oci/oci_api_key_public.pem

# Set permissions
chmod 600 ~/.oci/oci_api_key.pem

# Create OCI CLI config
cat > ~/.oci/config <<'EOF'
[DEFAULT]
user=ocid1.user.oc1..aaaaaaaA... (from console)
fingerprint=XX:XX:XX:XX... (from console)
tenancy=ocid1.tenancy.oc1..aaaaaaaA...
region=us-phoenix-1
key_file=~/.oci/oci_api_key.pem
EOF

# Upload public key to OCI console
# Settings > Users > YourUser > API Keys > Add Public Key
# Paste content of ~/.oci/oci_api_key_public.pem

# Verify configuration
oci iam user get --user-id <USER_OCID>
```

### 3.3 Install Required Tools

```bash
# OCI CLI
curl -L https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh | bash

# Terraform
brew install terraform  # macOS
# or download from https://www.terraform.io/downloads

# kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/darwin/amd64/kubectl"
chmod +x kubectl && sudo mv kubectl /usr/local/bin/

# Helm
brew install helm
```

---

## 4. KUBERNETES (OKE) CLUSTER CREATION

### 4.1 OKE Terraform Module (modules/oke/main.tf)

```hcl
resource "oci_containerengine_cluster" "cluster" {
  compartment_id     = var.compartment_id
  kubernetes_version = var.kubernetes_version
  name               = var.cluster_name
  vcn_id             = var.vcn_id

  # Cluster options
  cluster_options {
    service_lb_subnet_ids  = [var.public_subnet_id]
    add_ons {
      is_kubernetes_dashboard_enabled = true
      is_tiller_enabled               = true
    }
  }

  # Optional: Enable logging
  logging_configuration {
    enabled = true
  }
}

resource "oci_containerengine_node_pool" "cluster_node_pool" {
  cluster_id          = oci_containerengine_cluster.cluster.id
  compartment_id      = var.compartment_id
  kubernetes_version  = var.kubernetes_version
  name                = "${var.cluster_name}-node-pool"
  node_shape          = var.node_instance_type
  node_config_details {
    size = var.node_pool_size
  }

  # Node image (latest Oracle Linux)
  node_image_id = data.oci_core_images.oracle_linux_images.images[0].id

  # Node metadata for SSH access
  initial_node_labels {
    key   = "workload"
    value = "todo-app"
  }
}

# Data source to get latest Oracle Linux image
data "oci_core_images" "oracle_linux_images" {
  compartment_id           = var.compartment_id
  operating_system         = "Oracle Linux"
  operating_system_version = "9"
  shape                    = var.node_instance_type
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
}

# Kubeconfig for local access
data "oci_containerengine_cluster_kube_config" "cluster_kubeconfig" {
  cluster_id = oci_containerengine_cluster.cluster.id
}

resource "local_file" "kubeconfig" {
  content  = data.oci_containerengine_cluster_kube_config.cluster_kubeconfig.content
  filename = "${path.module}/kubeconfig.yaml"
}

output "kubeconfig" {
  value = local_file.kubeconfig.filename
}

output "cluster_endpoint" {
  value = oci_containerengine_cluster.cluster.kubernetes_master_endpoint
}

output "cluster_id" {
  value = oci_containerengine_cluster.cluster.id
}
```

### 4.2 Deploy OKE Cluster with Terraform

```bash
cd infra/

# Initialize Terraform
terraform init -backend-config="bucket=todo-app-tf-state" \
               -backend-config="key=phase-v.tfstate" \
               -backend-config="region=us-phoenix-1"

# Plan deployment
terraform plan -var-file="environments/prod.tfvars" -out=tfplan

# Apply deployment
terraform apply tfplan

# Save kubeconfig
terraform output -raw kubeconfig > ~/.kube/config-oci
export KUBECONFIG=~/.kube/config-oci

# Verify cluster
kubectl get nodes
kubectl get namespaces
```

---

## 5. DATABASE SETUP (OCI PostgreSQL)

### 5.1 OCI PostgreSQL Terraform Module (modules/database/main.tf)

```hcl
# OCI PostgreSQL Database System
resource "oci_psqldb_db_system" "todoapp_db" {
  compartment_id              = var.compartment_id
  display_name                = var.database_name
  admin_username              = "postgres"
  admin_password              = var.database_admin_password

  # Always Free config: 2 OCPUs, 1GB RAM
  db_configuration_params {
    shared_buffers              = 256  # MB
    max_wal_size                = 1024  # MB
    max_worker_processes        = 2
  }

  db_system_configuration {
    availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
    config_id           = "SMALL"  # Always Free tier
  }

  # Networking
  network_details {
    subnet_id              = var.private_subnet_id
    network_security_group_ids = [oci_core_network_security_group.todoapp_db_nsg.id]
  }

  # Backup configuration
  backup_retention_days = var.db_backup_retention_days
  is_backup_config_visible = true

  # Logging
  logs_details {
    is_logs_enabled = true
  }
}

# Network Security Group for database
resource "oci_core_network_security_group" "todoapp_db_nsg" {
  compartment_id = var.compartment_id
  display_name   = "${var.database_name}-nsg"
  vcn_id         = var.vcn_id

  # Allow PostgreSQL from Kubernetes nodes
  ingress_security_rules {
    source      = var.private_subnet_cidr
    protocol    = "6"  # TCP
    destination = "5432"
  }

  # Allow egress to anywhere
  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
  }
}

# Availability domains
data "oci_identity_availability_domains" "ads" {
  compartment_id = var.compartment_id
}

output "database_endpoint" {
  value = oci_psqldb_db_system.todoapp_db.primary_db_endpoint
}

output "connection_string" {
  value     = "postgresql://postgres:${var.database_admin_password}@${oci_psqldb_db_system.todoapp_db.primary_db_endpoint}:5432/${var.database_name}"
  sensitive = true
}
```

### 5.2 Database Initialization

```bash
# Get connection string
DB_CONNECTION=$(terraform output -raw database_connection_string)

# Apply migrations (run from local machine or Kubernetes job)
psql "$DB_CONNECTION" < migration.sql

# Verify schema
psql "$DB_CONNECTION" -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';"
```

---

## 6. KAFKA SETUP (OCI EVENT STREAMING)

### 6.1 OCI Event Streaming Terraform Module (modules/kafka/main.tf)

```hcl
# OCI Streaming (Kafka-compatible)
resource "oci_streaming_stream" "todoapp_stream" {
  compartment_id = var.compartment_id
  name           = var.stream_name
  partitions     = var.num_partitions

  # Always Free: 15GB/month data ingestion
  retention_in_hours = 24  # 1 day retention for dev
}

# Streaming pool (manages broker infrastructure)
resource "oci_streaming_stream_pool" "todoapp_pool" {
  compartment_id = var.compartment_id
  name           = "${var.stream_name}-pool"
}

output "bootstrap_servers" {
  value = oci_streaming_stream.todoapp_stream.messages_endpoint
}

output "stream_id" {
  value = oci_streaming_stream.todoapp_stream.id
}
```

---

## 7. CONTAINER REGISTRY & IMAGE MANAGEMENT

### 7.1 OCI Container Registry Setup

```hcl
# modules/container-registry/main.tf
resource "oci_artifacts_container_repository" "todoapp_repo" {
  compartment_id = var.compartment_id
  display_name   = var.repository_name
  is_public      = var.is_public
  image_retention_days = 7
}

output "registry_url" {
  value = oci_artifacts_container_repository.todoapp_repo.image_url
}
```

### 7.2 Build & Push Images to OCI Registry

```bash
# Authenticate Docker to OCI Registry
oci config read

# Login to OCI registry
docker login -u <username> <region>.ocir.io

# Build images
docker build -f docker/backend.Dockerfile -t <region>.ocir.io/todo-app/chat-api:v1.0.0 .
docker build -f docker/notification-service.Dockerfile -t <region>.ocir.io/todo-app/notification-service:v1.0.0 .

# Push to registry
docker push <region>.ocir.io/todo-app/chat-api:v1.0.0
docker push <region>.ocir.io/todo-app/notification-service:v1.0.0

# Verify images
oci artifacts container image list --compartment-id <COMPARTMENT_ID>
```

---

## 8. NETWORKING & LOAD BALANCER

### 8.1 OCI Load Balancer Setup

```hcl
# modules/networking/load-balancer.tf
resource "oci_load_balancer" "todoapp_lb" {
  compartment_id = var.compartment_id
  display_name   = "todo-app-lb"
  shape          = "flexible"
  shape_details {
    minimum_bandwidth_in_mbps = 10
    maximum_bandwidth_in_mbps = 10
  }
  subnet_ids = [var.public_subnet_id]
  is_private = false
}

# Backend set (route to Kubernetes service)
resource "oci_load_balancer_backend_set" "todoapp_backend_set" {
  load_balancer_id = oci_load_balancer.todoapp_lb.id
  name             = "todo-app-backend-set"
  policy           = "ROUND_ROBIN"

  health_checker {
    port            = "8000"
    protocol        = "HTTP"
    url_path        = "/health"
    interval_ms     = 10000
    timeout_in_secs = 3
    healthy_threshold = 3
    unhealthy_threshold = 3
  }
}

# Listener (HTTP -> HTTPS redirect)
resource "oci_load_balancer_listener" "todoapp_http_listener" {
  load_balancer_id       = oci_load_balancer.todoapp_lb.id
  name                   = "http-listener"
  default_backend_set_name = oci_load_balancer_backend_set.todoapp_backend_set.name
  port                   = 80
  protocol               = "HTTP"

  # Redirect HTTP to HTTPS
  routing_policy_details {
    condition_language_version = "V1"
    rules {
      actions {
        action_type = "REDIRECT"
        redirect_uri {
          protocol       = "HTTPS"
          host           = "todo-app.example.com"
          port           = "443"
          path_prepend   = ""
          query_encoding = "ORIGINAL_OR_ENCODED"
          response_code  = "301"
        }
      }
      condition = "all"
      description = "Redirect HTTP to HTTPS"
      name        = "http-to-https-redirect"
    }
  }
}

output "load_balancer_ip" {
  value = oci_load_balancer.todoapp_lb.ip_address_details[0].ip_address
}
```

### 8.2 Kubernetes Service Configuration

```yaml
# k8s/service-lb.yaml
apiVersion: v1
kind: Service
metadata:
  name: chat-api-lb
  namespace: todo-phase5
spec:
  type: LoadBalancer
  selector:
    app: chat-api
  ports:
  - port: 80
    targetPort: 8000
    protocol: TCP
  sessionAffinity: ClientIP
```

---

## 9. CI/CD PIPELINE (GITHUB ACTIONS)

### 9.1 GitHub Actions Workflow (.github/workflows/deploy-oci.yml)

```yaml
name: Deploy to OCI

on:
  push:
    branches: [ main ]
  workflow_dispatch:  # Manual trigger

env:
  REGISTRY_REGION: us-phoenix-1
  REGISTRY_NAMESPACE: todo-app
  KUBECONFIG: ${{ github.workspace }}/kubeconfig.yaml

jobs:
  build-and-push:
    runs-on: ubuntu-latest

    permissions:
      contents: read
      id-token: write

    steps:
    - uses: actions/checkout@v4
      with:
        fetch-depth: 0

    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v2

    - name: Authenticate to OCI Registry
      run: |
        echo "${{ secrets.OCI_REGISTRY_PASSWORD }}" | docker login \
          -u "${{ secrets.OCI_REGISTRY_USER }}" \
          --password-stdin \
          "${{ env.REGISTRY_REGION }}.ocir.io"

    - name: Build and push Chat API image
      uses: docker/build-push-action@v4
      with:
        context: .
        file: ./docker/backend.Dockerfile
        push: true
        tags: |
          ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/chat-api:latest
          ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/chat-api:${{ github.sha }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

    - name: Build and push Notification Service image
      uses: docker/build-push-action@v4
      with:
        context: .
        file: ./docker/notification-service.Dockerfile
        push: true
        tags: |
          ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/notification-service:latest
          ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/notification-service:${{ github.sha }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  deploy:
    runs-on: ubuntu-latest
    needs: build-and-push

    steps:
    - uses: actions/checkout@v4

    - name: Configure kubectl
      run: |
        mkdir -p ${{ github.workspace }}
        echo "${{ secrets.OCI_KUBECONFIG }}" | base64 -d > ${{ github.workspace }}/kubeconfig.yaml
        chmod 600 ${{ github.workspace }}/kubeconfig.yaml

    - name: Update image in manifests
      run: |
        sed -i 's|image:.*chat-api.*|image: ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/chat-api:${{ github.sha }}|g' k8s/manifests/chat-api.yaml
        sed -i 's|image:.*notification-service.*|image: ${{ env.REGISTRY_REGION }}.ocir.io/${{ env.REGISTRY_NAMESPACE }}/notification-service:${{ github.sha }}|g' k8s/manifests/notification-service.yaml

    - name: Deploy to OKE
      run: |
        kubectl apply -f k8s/manifests/
        kubectl rollout status deployment/chat-api -n todo-phase5 --timeout=5m
        kubectl rollout status deployment/notification-service -n todo-phase5 --timeout=5m

    - name: Verify deployment
      run: |
        kubectl get pods -n todo-phase5
        kubectl logs -l app=chat-api -n todo-phase5 --tail=50

    - name: Smoke test
      run: |
        kubectl run smoke-test --rm -i --restart=Never \
          --image=curlimages/curl -- \
          curl -f http://chat-api-service:8000/health || exit 1

    - name: Notify Slack (on failure)
      if: failure()
      uses: slackapi/slack-github-action@v1
      with:
        payload: |
          {
            "text": "Deployment to OCI failed",
            "blocks": [
              {
                "type": "section",
                "text": {
                  "type": "mrkdwn",
                  "text": "Deployment failed: ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"
                }
              }
            ]
          }
      env:
        SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK }}
```

### 9.2 GitHub Secrets Configuration

```bash
# Configure in GitHub repo settings > Secrets

OCI_REGISTRY_USER = "username"  # OCI user email or username
OCI_REGISTRY_PASSWORD = "...auth token..."  # OCI Auth Token
OCI_KUBECONFIG = "...base64 encoded kubeconfig..."  # Encoded kubeconfig
SLACK_WEBHOOK = "https://hooks.slack.com/..." # Optional
```

---

## 10. TLS/CERTIFICATE MANAGEMENT

### 10.1 OCI Certificate Manager

```bash
# Request certificate via OCI Console
# or use OCI CLI:
oci certificates-management certificate create \
  --display-name "todo-app.example.com" \
  --certificate-spec "{\\"certificateType\\": \\"ISSUED\\"}" \
  --compartment-id <COMPARTMENT_ID>

# Create OCI-signed certificate
oci certificates-management certificate-authority-bundle create \
  --certificate-authority-id <CA_ID>
```

### 10.2 Kubernetes TLS Secret

```bash
# Import TLS certificate into Kubernetes
kubectl create secret tls todo-app-tls \
  --cert=path/to/cert.crt \
  --key=path/to/key.key \
  -n todo-phase5

# Create Ingress with TLS
cat > k8s/ingress-tls.yaml <<'EOF'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: chat-api-ingress
  namespace: todo-phase5
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - todo-app.example.com
    secretName: todo-app-tls
  rules:
  - host: todo-app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: chat-api-service
            port:
              number: 8000
EOF

kubectl apply -f k8s/ingress-tls.yaml
```

---

## 11. MONITORING & OBSERVABILITY

### 11.1 OCI Monitoring

```hcl
# modules/monitoring/main.tf
resource "oci_monitoring_alarm" "high_cpu_usage" {
  compartment_id      = var.compartment_id
  display_name        = "High CPU Usage Alert"
  metric_compartment_id = var.compartment_id
  namespace           = "oci_compute"
  query               = "CPUUtilization[1m]{resourceId='<INSTANCE_ID>'}.max() > 80"
  severity            = "CRITICAL"
  destinations        = [oci_ons_notification_topic.alerts.id]
  is_enabled          = true
}

resource "oci_ons_notification_topic" "alerts" {
  compartment_id = var.compartment_id
  name           = "todo-app-alerts"
}

resource "oci_ons_subscription" "alert_email" {
  compartment_id   = var.compartment_id
  topic_id         = oci_ons_notification_topic.alerts.id
  protocol         = "EMAIL"
  endpoint         = var.alert_email
}
```

### 11.2 Prometheus & Grafana on OKE

```yaml
# k8s/monitoring/prometheus-values.yaml
prometheus:
  prometheusSpec:
    retention: 24h
    resources:
      requests:
        cpu: 100m
        memory: 256Mi

grafana:
  adminPassword: admin
  persistence:
    enabled: true
    size: 5Gi
```

### 11.3 Deploy Monitoring Stack

```bash
# Add Prometheus community Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus + Grafana
helm install prometheus prometheus-community/kube-prometheus-stack \
  -n monitoring \
  --create-namespace \
  -f k8s/monitoring/prometheus-values.yaml

# Port forward to Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# Access: http://localhost:3000 (admin/admin)
```

---

## 12. DISASTER RECOVERY & BACKUP

### 12.1 Database Backups

```bash
# Automated daily backups configured in Terraform:
db_backup_retention_days = 7

# Manual backup
oci db-system backup create \
  --db-system-id <SYSTEM_ID> \
  --display-name "manual-backup-$(date +%Y%m%d)"

# Restore from backup
oci db-system restore-from-backup \
  --from-backup-id <BACKUP_ID> \
  --new-db-system-id "todo-app-restored"
```

### 12.2 Kubernetes Resource Backups

```bash
# Backup Kubernetes manifests
kubectl get all -A -o yaml > k8s-backup-$(date +%Y%m%d).yaml

# Use Velero for automated backups (optional)
helm install velero velero/velero \
  --namespace velero \
  --create-namespace \
  --set configuration.schedules.daily.schedule="0 2 * * *"
```

### 12.3 Application Data Backups

```bash
# Export database for manual backup
pg_dump "$DATABASE_URL" > todo-app-backup-$(date +%Y%m%d).sql

# Upload to OCI Object Storage
oci os object put \
  -bn "todo-app-backups" \
  --file "todo-app-backup-$(date +%Y%m%d).sql"
```

---

## 13. COST MANAGEMENT & OPTIMIZATION

### 13.1 Monitor Costs

```bash
# View billing
oci ce usage-summary list-resources \
  --tenant-id <TENANCY_ID> \
  --granularity DAILY

# Set up billing alerts
oci budgets budget create \
  --target-type "COMPARTMENT" \
  --targets '[{"value":"<COMPARTMENT_ID>"}]' \
  --amount "50.00" \
  --reset-period "MONTHLY"
```

### 13.2 Always Free Tier Usage

```bash
# Verify Always Free tier resources are in use
oci compute instance list --query 'data[*].[id,shape]'

# Check compute shape eligibility
# Eligible: E2.1.Micro (1 OCPU, 1GB RAM)
# Not eligible: Standard shapes larger than VM.Standard.E2.1.Micro
```

### 13.3 Cost Optimization Tips

- Use Always Free tier resources exclusively
- Auto-shutdown development clusters outside business hours
- Use spot instances for non-production workloads (not in free tier)
- Optimize storage: 100 GB free Object Storage, auto-cleanup old backups

---

## 14. TROUBLESHOOTING & OPERATIONS

### 14.1 Common Issues

**Issue**: Terraform state lock

```bash
# Force unlock (use with caution)
terraform force-unlock <LOCK_ID>
```

**Issue**: Cluster kubeconfig expired

```bash
# Regenerate kubeconfig
terraform apply -target=data.oci_containerengine_cluster_kube_config.cluster_kubeconfig
kubectl config view
```

**Issue**: Load balancer not routing traffic

```bash
# Check backend set status
oci load-balancer backend get \
  --load-balancer-id <LB_ID> \
  --backend-set-name "todo-app-backend-set" \
  --backend-name <BACKEND_NAME>

# Check health checker
oci load-balancer backend health get \
  --load-balancer-id <LB_ID> \
  --backend-set-name "todo-app-backend-set"
```

### 14.2 Troubleshooting Commands

```bash
# Check OKE cluster events
kubectl get events -n todo-phase5 --sort-by='.lastTimestamp'

# View pod logs
kubectl logs deployment/chat-api -n todo-phase5 -f

# Describe resource
kubectl describe pod <POD_NAME> -n todo-phase5

# Check resource limits
kubectl top node
kubectl top pod -n todo-phase5

# Verify Dapr sidecars
kubectl get pods -n todo-phase5 -o jsonpath='{.items[*].spec.containers[*].name}' | grep -i daprd
```

---

## 15. ACCEPTANCE CRITERIA

### 15.1 Infrastructure Deployment

- [ ] OCI account created with Always Free tier
- [ ] Terraform plan succeeds without errors
- [ ] OKE cluster running with 2+ nodes
- [ ] PostgreSQL database accessible from Kubernetes
- [ ] Kafka stream created with 3 partitions
- [ ] Container Registry repository created

### 15.2 Application Deployment

- [ ] Chat API pod running and healthy
- [ ] Notification Service pod running
- [ ] Dapr sidecars injected into all service pods
- [ ] Health checks passing (kubectl get pods shows Ready: 1/1)

### 15.3 Connectivity & Integration

- [ ] Load balancer receives traffic (IP assigned)
- [ ] HTTPS enforced (TLS certificate active)
- [ ] Chat API responds to HTTP requests
- [ ] Kafka topics reachable from Chat API
- [ ] Database migrations executed successfully

### 15.4 Monitoring & Operations

- [ ] Prometheus scraping metrics from Chat API
- [ ] Grafana dashboard accessible and displaying data
- [ ] Alerts configured for high CPU/memory
- [ ] OCI Monitoring receiving logs

### 15.5 CI/CD Pipeline

- [ ] GitHub Actions workflow runs on push to main
- [ ] Docker images built and pushed to OCI Registry
- [ ] Images deployed to OKE automatically
- [ ] Smoke tests pass after deployment

---

## QUICK START: ONE-COMMAND DEPLOYMENT

```bash
# Full deployment (requires OCI CLI, Terraform, kubectl installed)
cd infra/ && \
terraform init && \
terraform plan -var-file="environments/prod.tfvars" -out=tfplan && \
terraform apply tfplan && \
export KUBECONFIG=$(pwd)/kubeconfig.yaml && \
kubectl wait deployment/chat-api --for=condition=available -n todo-phase5 --timeout=300s && \
echo "Deployment complete! API accessible at: $(terraform output -raw load_balancer_ip)"
```

---

**Document Version**: 1.0
**Last Updated**: 2025-02-04
**Status**: Ready for Implementation

---

**References**:
- [OCI Documentation](https://docs.oracle.com/en-us/iaas/Content/home.htm)
- [OKE Documentation](https://docs.oracle.com/en-us/iaas/Content/ContEng/home.htm)
- [Terraform OCI Provider](https://registry.terraform.io/providers/oracle/oci/latest/docs)
- [04-minikube-deployment.spec.md] - Local development reference
