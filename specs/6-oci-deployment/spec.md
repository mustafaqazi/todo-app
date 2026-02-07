# OCI Deployment Specification (Phase 6)

**Status**: Draft
**Version**: 1.0
**Date**: 2026-02-07
**Owner**: Cloud Architecture Team

## Executive Summary

This specification defines the complete deployment architecture for the todo-app Phase 6 infrastructure on Oracle Cloud Infrastructure (OCI). It covers infrastructure, monitoring, security, and operational readiness for production deployment of a distributed todo-app with messaging, monitoring, and security components.

## 1. Scope and Dependencies

### In Scope

- **Kubernetes Infrastructure**: OKE (Oracle Kubernetes Engine) cluster deployment
- **Networking**: VCN, subnets, Internet Gateway, NAT Gateway, security lists
- **Storage**: OCI Block Volumes for persistent data (PostgreSQL, Prometheus, Kafka)
- **Container Registry**: OCI Container Registry (OCIR) setup and image management
- **Monitoring**: Prometheus, Grafana, AlertManager deployment
- **Security**: TLS/HTTPS, database encryption, audit logging, RBAC
- **Database**: Neon PostgreSQL (external) with connection pooling
- **Messaging**: Apache Kafka/Redpanda deployment or OCI Streaming
- **Secrets Management**: OCI Vault integration for credential management
- **CI/CD**: GitHub Actions workflow for automated deployment

### Out of Scope

- Migration of existing on-premise databases
- Application code modifications (only infrastructure deployment)
- Custom OCI service integrations beyond core offerings
- Advanced disaster recovery (multi-region failover)
- Cost optimization through reserved instances

### External Dependencies

1. **Neon PostgreSQL**: Managed database service (external SaaS)
   - Provides primary database
   - Connection pooling endpoint
   - Backup and restore capabilities

2. **GitHub**: Source code repository and CI/CD platform
   - GitHub Actions for automated deployment
   - Secrets management for OCI credentials

3. **OCI Tenancy**: Oracle Cloud account with:
   - Compute resources allocation
   - Networking resources
   - Storage resources
   - Container Registry

## 2. Key Decisions and Rationale

### Decision 1: OKE Cluster Architecture

**Option 1: Single Cluster (Selected)**
- Single OKE cluster with 3 worker nodes
- Cost-efficient for development/staging
- Easier management and monitoring
- Single point of failure (acceptable for non-critical workloads)

**Option 2: Multi-cluster High Availability**
- Multiple OKE clusters across regions
- Higher cost and complexity
- Better disaster recovery

**Rationale**: Single cluster provides cost efficiency and operational simplicity while maintaining good availability through pod replicas and persistent storage.

**Trade-offs**:
- Lower cost vs. lower availability
- Simpler operations vs. multi-region resilience

### Decision 2: Database Approach

**Option 1: Neon PostgreSQL + OCI Database Connection Pool**
- Use external Neon PostgreSQL (already available)
- Leverage OCI's PgBouncer for connection pooling
- Simplifies infrastructure (no database pods)

**Option 2: OCI Database Service**
- Managed OCI PostgreSQL
- Higher cost, tighter OCI integration
- Requires VCN peering

**Option 3: PostgreSQL in Kubernetes (Not Selected)**
- StatefulSet deployment
- Requires complex backup strategy
- Operational overhead

**Rationale**: Keep Neon PostgreSQL to minimize infrastructure complexity and cost.

### Decision 3: Messaging System

**Option 1: Apache Kafka in Kubernetes (Selected)**
- Stateful deployment with 3 broker replicas
- Use OCI Block Volumes for persistent storage
- Proven, widely-used technology

**Option 2: OCI Streaming (PubSub)**
- Managed service, less operational burden
- Limited partition model
- Higher per-message cost

**Option 3: Redpanda (Cloud Native Alternative)**
- Lightweight, easier deployment
- Good compatibility with Kafka API
- Fewer resource requirements

**Rationale**: Kafka provides reliability, scalability, and team familiarity. Deployment in Kubernetes allows full control and cost optimization through own infrastructure.

### Decision 4: Monitoring Infrastructure

**Option 1: Prometheus + Grafana in Kubernetes (Selected)**
- Open-source, cost-free
- Full control over retention and alerts
- Persistent storage via OCI Block Volumes

**Option 2: OCI Monitoring Service**
- Managed solution, less operational overhead
- Limited customization
- Per-metric pricing model

**Rationale**: Prometheus + Grafana provides cost efficiency, full customization, and familiar tooling.

### Decision 5: Storage Strategy

**Option 1: OCI Block Volumes (Selected)**
- High-performance, persistent storage
- Supports snapshots and backups
- Native OCI integration with CSI driver

**Option 2: OCI File Storage Service**
- NFS-based, good for shared storage
- Higher cost, overkill for this workload

**Rationale**: Block Volumes provide optimal performance and cost for stateful workloads.

## 3. System Architecture

### 3.1 Network Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    OCI VCN (10.0.0.0/16)               │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐ │
│  │   Public Subnet (10.0.1.0/24)                    │ │
│  │   Internet Gateway enabled                       │ │
│  ├──────────────────────────────────────────────────┤ │
│  │  ┌─────────────────────────────────────────────┐│ │
│  │  │   OKE Cluster (3 nodes)                     ││ │
│  │  │                                             ││ │
│  │  │  Node 1 (2 OCPU, 16GB)                      ││ │
│  │  │  ├─ Prometheus StatefulSet                  ││ │
│  │  │  ├─ Grafana Deployment                      ││ │
│  │  │  └─ AlertManager                            ││ │
│  │  │                                             ││ │
│  │  │  Node 2 (2 OCPU, 16GB)                      ││ │
│  │  │  ├─ Kafka Broker 0                          ││ │
│  │  │  ├─ Backend Service                         ││ │
│  │  │  └─ Supporting Services                     ││ │
│  │  │                                             ││ │
│  │  │  Node 3 (2 OCPU, 16GB)                      ││ │
│  │  │  ├─ Kafka Broker 1                          ││ │
│  │  │  ├─ Kafka Broker 2                          ││ │
│  │  │  └─ Frontend Service                        ││ │
│  │  └─────────────────────────────────────────────┘│ │
│  │                                                  │ │
│  │  OCI Load Balancer (External)                   │ │
│  │  ├─ HTTP (80) → Frontend                        │ │
│  │  └─ HTTPS (443) → Frontend + Backend APIs       │ │
│  └──────────────────────────────────────────────────┘ │
│                                                         │
│  External Services (outside VCN):                      │
│  ├─ Neon PostgreSQL (Connection via VCN NAT)         │
│  ├─ OCI Vault (Secrets management)                    │
│  └─ GitHub (CI/CD triggers)                           │
└─────────────────────────────────────────────────────────┘
```

### 3.2 Kubernetes Architecture

```yaml
todo-app-prod (OKE Cluster)
├── Namespaces:
│   ├── default (application services)
│   ├── monitoring (Prometheus, Grafana, AlertManager)
│   ├── kafka (Kafka brokers, ZooKeeper)
│   ├── ingress-nginx (ingress controller)
│   └── kube-system (system components)
│
├── Workloads:
│   ├── Backend Service (3 replicas)
│   ├── Frontend Service (3 replicas)
│   ├── Kafka Stateful Set (3 replicas)
│   ├── Prometheus StatefulSet (1 replica)
│   ├── Grafana Deployment (1 replica)
│   └── Supporting Services (Notification, Recurring Tasks)
│
└── Storage:
    ├── OCI Block Volumes
    │   ├── Kafka broker data (100GB per broker)
    │   ├── Prometheus metrics (50GB)
    │   └── PostgreSQL backups (20GB)
    └── Persistent Volume Claims
        ├── kafka-broker-0, 1, 2
        ├── prometheus-storage
        └── grafana-storage
```

## 4. Component Details

### 4.1 Infrastructure Components

| Component | Type | Size | Cost | Purpose |
|-----------|------|------|------|---------|
| OKE Cluster | Managed | 1 cluster | Free | Kubernetes orchestration |
| Worker Nodes | VM.Standard.E4.Flex | 3 nodes × 2 OCPU/16GB | ~$150/month | Application hosting |
| OCI Block Volumes | Storage | 300GB total | ~$30/month | Persistent data |
| Load Balancer | Network | 1 instance | ~$10/month | External traffic routing |
| Internet Gateway | Network | 1 instance | Free | Public internet access |
| NAT Gateway | Network | 1 instance | ~$30/month | Outbound traffic |
| OCI Container Registry | Registry | Unlimited repos | Free | Image storage |
| OCI Vault | Secrets | Unlimited secrets | Free tier | Credential management |

**Total Monthly Cost (Estimate)**: ~$220-250 (for Always Free tier + minimal paid resources)

### 4.2 Kubernetes Resources

```yaml
Resource Allocation:
├── Frontend Service
│   ├── CPU: 100m request, 500m limit
│   ├── Memory: 128Mi request, 512Mi limit
│   └── Replicas: 3
│
├── Backend Service
│   ├── CPU: 200m request, 1000m limit
│   ├── Memory: 256Mi request, 1Gi limit
│   └── Replicas: 3
│
├── Kafka Cluster
│   ├── CPU: 500m request, 2000m limit per broker
│   ├── Memory: 1Gi request, 2Gi limit per broker
│   └── Replicas: 3 brokers
│
└── Prometheus
    ├── CPU: 100m request, 500m limit
    ├── Memory: 512Mi request, 2Gi limit
    └── Replicas: 1
```

## 5. Security Architecture

### 5.1 Authentication & Authorization

- **Cluster Access**: RBAC with service accounts per namespace
- **Container Registry**: OCI IAM auth token for kubectl image pulls
- **Database**: Neon connection string stored in OCI Vault
- **API Authentication**: Bearer token validation in application

### 5.2 Network Security

- **Security Lists**: Minimal required ports (80, 443, internal pod communication)
- **Network Policies**: Kubernetes NetworkPolicy for pod-to-pod traffic control
- **Ingress**: TLS termination via cert-manager and Let's Encrypt
- **Egress**: Explicit allow rules for external dependencies

### 5.3 Data Security

- **Encryption at Rest**: OCI Block Volumes with encryption
- **Encryption in Transit**: TLS for all external communication
- **Database**: Neon PostgreSQL encryption (provider managed)
- **Audit Logging**: Application middleware logs to centralized location

### 5.4 Secrets Management

- **OCI Vault**: Store OCI credentials, API keys, database URLs
- **Kubernetes Secrets**: Application-specific secrets (DB URL, Kafka brokers)
- **GitHub Secrets**: OCI credentials for CI/CD deployment

## 6. Deployment Strategy

### 6.1 Deployment Phases

**Phase 1: Infrastructure Setup**
1. OCI VCN, subnets, security groups
2. OKE cluster creation
3. Worker node provisioning
4. Load balancer configuration

**Phase 2: Core Services**
1. Kubernetes namespace setup
2. OCI Container Registry integration
3. Kafka cluster deployment
4. PostgreSQL connection setup

**Phase 3: Application Deployment**
1. Backend service deployment
2. Frontend service deployment
3. Supporting services (Notification, Recurring Tasks)
4. Health checks and monitoring setup

**Phase 4: Monitoring & Security**
1. Prometheus deployment
2. Grafana dashboard setup
3. AlertManager configuration
4. TLS certificates (cert-manager)

### 6.2 Rollback Strategy

- **Infrastructure**: Keep previous Terraform/CLI output for manual recovery
- **Applications**: Kubernetes rollout history for pod rollbacks
- **Data**: OCI snapshots of Block Volumes for recovery

## 7. Non-Functional Requirements

### 7.1 Performance

- **API Response Time**: p95 < 500ms, p99 < 1s
- **Throughput**: Support 100+ requests/second
- **Pod Startup Time**: < 30 seconds
- **Database Query Time**: < 100ms for 95th percentile

### 7.2 Reliability

- **Cluster Uptime SLA**: 99.5%
- **Pod Replica Count**: Minimum 3 for critical services
- **Health Checks**: Liveness and readiness probes on all pods
- **Graceful Shutdown**: 30-second termination grace period

### 7.3 Scalability

- **Horizontal Scaling**: Up to 10 worker nodes
- **Vertical Scaling**: Node shape upgrade capability
- **Storage Scaling**: Dynamic PVC expansion support
- **Kafka Scaling**: Add brokers to cluster (3 → 5 → 7 brokers)

### 7.4 Cost

- **Target Monthly Cost**: < $300 (for staging/demo environment)
- **Always Free Tier Usage**: OKE cluster, OCIR, OCI Vault
- **Optimization Strategy**: Scheduled node scaling during off-peak

## 8. Monitoring and Observability

### 8.1 Metrics Collection

- **Prometheus**: Scrape interval 15s, retention 15 days
- **Exporters**: node-exporter, kube-state-metrics, custom app metrics
- **Grafana**: Multi-dashboard setup for different audiences

### 8.2 Alerting

- **AlertManager**: Route alerts based on severity
- **Slack Integration**: Critical alerts to Slack channel
- **Alert Escalation**: Page on-call engineer for SEV1 incidents

### 8.3 Logging

- **Application Logs**: Sent to stdout (captured by kubectl logs)
- **Audit Logs**: Middleware logs request/response with audit trail
- **Centralized Logging**: Optional ELK stack or OCI Logging Service

## 9. Operational Procedures

### 9.1 Common Tasks

- **Deploy New Version**: Apply manifests, kubectl rollout monitoring
- **Scale Services**: Edit deployment replica count, wait for readiness
- **Update TLS Certificates**: cert-manager automates Let's Encrypt renewal
- **Backup Database**: Neon native backup or PostgreSQL pg_dump via pod

### 9.2 Troubleshooting

- **Pod Not Starting**: Check logs, resource limits, image availability
- **High Latency**: Check Prometheus metrics, analyze slow queries
- **Memory Leak**: Monitor pod memory over time, trigger pod restart
- **Network Issues**: Verify security lists, NSG rules, NetworkPolicy

### 9.3 Disaster Recovery

- **Data Loss**: Recover from OCI Block Volume snapshots (daily)
- **Cluster Failure**: Redeploy infrastructure from Terraform/CLI scripts
- **Region Failure**: Manual failover to secondary region (not automated)

## 10. Success Criteria

- [x] OCI CLI configured and authenticated
- [ ] OCI infrastructure deployed (VCN, OKE, storage)
- [ ] All Phase 6 components operational on OKE
- [ ] Monitoring dashboards showing metrics
- [ ] Alerting configured and tested
- [ ] TLS certificates issued and valid
- [ ] All security policies enforced
- [ ] Load balancer routing traffic correctly
- [ ] Database connectivity verified
- [ ] Kafka cluster producing/consuming messages

## 11. Cost Estimates

### Monthly Cost Breakdown

| Service | Quantity | Unit Cost | Total |
|---------|----------|-----------|-------|
| OKE Cluster | 1 | Free | $0 |
| Compute Nodes | 3 × 2 OCPU/16GB | ~$50 ea | $150 |
| Block Storage | 300GB | ~$0.10/GB | $30 |
| Load Balancer | 1 | ~$10 | $10 |
| NAT Gateway | 1 | ~$30 | $30 |
| **Total** | | | **~$220** |

**Notes**:
- OKE cluster and worker nodes may qualify for Always Free tier
- Pricing varies by region; example above is us-phoenix-1
- Additional costs apply for: data transfer, snapshots, excess compute

## 12. Timeline

| Phase | Duration | Milestones |
|-------|----------|-----------|
| Planning | 2 days | Requirements, architecture decisions, task breakdown |
| Infrastructure | 3 days | OCI setup, VCN, OKE cluster provisioning |
| Application Deployment | 2 days | Services, networking, load balancer config |
| Monitoring Setup | 1 day | Prometheus, Grafana, alerts |
| Security Configuration | 2 days | TLS, encryption, RBAC, audit logging |
| Testing & Validation | 2 days | Health checks, performance testing, failover testing |
| **Total** | **12 days** | Production readiness |

## 13. Appendices

### A. Prerequisite Checklist

- [ ] OCI account created and tenancy ID available
- [ ] OCI CLI (v3.0+) installed locally
- [ ] kubectl (v1.28+) installed
- [ ] Helm (v3.0+) installed
- [ ] Docker installed (for image building)
- [ ] GitHub account with target repository
- [ ] Neon PostgreSQL project created
- [ ] Domain name for HTTPS (for cert-manager)

### B. Environment Variables Required

```bash
# OCI Configuration
export OCI_TENANCY_OCID="ocid1.tenancy.oc1..."
export OCI_USER_OCID="ocid1.user.oc1..."
export OCI_FINGERPRINT="..."
export OCI_KEY_FILE="~/.oci/oci_api_key.pem"
export OCI_REGION="us-phoenix-1"

# OCI Resources
export OCI_COMPARTMENT_ID="ocid1.compartment.oc1..."
export OCI_REGISTRY_HOST="phx.ocir.io"
export OCI_REGISTRY_NAMESPACE="mynamespace"

# Application Configuration
export DATABASE_URL="postgresql://user:pass@host:5432/todo_db"
export KAFKA_BOOTSTRAP_SERVERS="kafka-0.kafka:9092,kafka-1.kafka:9092,kafka-2.kafka:9092"
export APP_DOMAIN="todo-app.example.com"
```

### C. Repository Structure

```
todo-app-Phase5/
├── specs/6-oci-deployment/
│   ├── spec.md           (this file)
│   ├── plan.md           (implementation plan)
│   └── tasks.md          (actionable tasks)
├── k8s/oci/
│   ├── namespace.yaml    (OCI-specific namespaces)
│   ├── storage-class.yaml    (OCI Block Volumes)
│   ├── registry-secret.yaml  (OCIR credentials)
│   ├── network-policy.yaml   (security policies)
│   └── ingress.yaml      (load balancer config)
├── scripts/
│   ├── oci-setup.sh      (OCI CLI configuration)
│   ├── oci-infrastructure.sh (VCN, OKE creation)
│   ├── oci-deploy.sh     (Application deployment)
│   └── oci-validate.sh   (Health checks)
└── infrastructure/oci/
    └── terraform/        (IaC alternative)
        ├── main.tf
        ├── variables.tf
        └── outputs.tf
```

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Next Review**: After infrastructure deployment
