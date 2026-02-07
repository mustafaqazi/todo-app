# OCI Deployment Implementation Plan (Phase 6)

**Status**: Active
**Version**: 1.0
**Date**: 2026-02-07
**Owner**: Cloud Architecture Team

## Executive Summary

This plan defines the step-by-step implementation path for deploying the todo-app to Oracle Cloud Infrastructure. It translates the specification into concrete, sequenced architecture decisions and deliverables.

## 1. Implementation Phases

### Phase 1: OCI Foundation (Days 1-3)

**Objective**: Establish OCI infrastructure foundation

#### 1.1 OCI Account & CLI Setup
- **Decision**: Use OCI CLI for Infrastructure as Code (IaC)
- **Rationale**: Shell scripts provide flexibility and transparency vs. Terraform complexity
- **Implementation**:
  1. Verify OCI account access and tenancy ID
  2. Configure OCI CLI with API credentials
  3. Set up compartments and resource groups
  4. Create service principal for automation

#### 1.2 Network Infrastructure
- **Decision**: Single VCN with public/private subnets
- **Architecture**:
  ```
  VCN: 10.0.0.0/16
  ├── Public Subnet: 10.0.1.0/24 (for load balancer, NAT gateway)
  ├── Private Subnet: 10.0.2.0/24 (for worker nodes)
  ├── Internet Gateway: Enable public internet access
  ├── NAT Gateway: Enable private→public outbound traffic
  └── Route Tables: Public and private routing
  ```
- **Deliverables**:
  - `scripts/oci-infrastructure-setup.sh` - VCN, subnets, gateways
  - `scripts/oci-security-config.sh` - Security lists (firewall rules)
  - Network resource IDs saved to `.env.oci`

#### 1.3 OKE Cluster Provisioning
- **Decision**: Managed OKE cluster with 3 worker nodes
- **Configuration**:
  - Kubernetes version: 1.28.x (latest stable)
  - Node shape: VM.Standard.E4.Flex
  - Node count: 3 (for high availability)
  - Network: Use VCN from 1.2
  - Cluster endpoint: Public (accessible from CI/CD)
- **Deliverables**:
  - `scripts/oci-cluster-create.sh` - OKE cluster setup
  - kubeconfig in `~/.kube/config-oci`
  - Worker node IDs and details

### Phase 2: Storage & Registry (Days 2-4)

**Objective**: Prepare persistent storage and container image registry

#### 2.1 OCI Container Registry Setup
- **Decision**: OCI Container Registry (OCIR) for image storage
- **Implementation**:
  1. Create auth token for CLI access
  2. Configure kubectl image pull secret
  3. Tag and push base images (frontend, backend, services)
  4. Set up image lifecycle policies (retention)
- **Deliverables**:
  - `k8s/oci/registry-secret.yaml` - OCIR credentials for kubectl
  - Docker login setup in CI/CD pipelines
  - Image naming convention: `phx.ocir.io/namespace/app:tag`

#### 2.2 OCI Block Volumes & Storage Classes
- **Decision**: OCI Block Volumes for stateful workload data
- **Storage Layout**:
  - Prometheus metrics storage: 50GB
  - Kafka broker data: 100GB per broker (3 brokers × 100GB)
  - PostgreSQL backups: 20GB
  - Total: ~300GB
- **Implementation**:
  1. Create storage classes for OCI Block Volumes
  2. Define PersistentVolumeClaims for each component
  3. Set up snapshot policies for backup
- **Deliverables**:
  - `k8s/oci/storage-class.yaml` - OCI storage configuration
  - `k8s/oci/persistent-volumes.yaml` - PVC definitions
  - Snapshot schedule documentation

### Phase 3: Kubernetes Core (Days 3-5)

**Objective**: Deploy Kubernetes infrastructure and core services

#### 3.1 Namespaces & RBAC
- **Decision**: Separate namespaces per service tier
- **Namespace Design**:
  ```
  default              → Application services (backend, frontend)
  monitoring           → Prometheus, Grafana, AlertManager
  kafka                → Kafka brokers, ZooKeeper
  ingress-nginx        → Ingress controller (traffic routing)
  kube-system          → System components
  ```
- **RBAC**: Service accounts per namespace with minimal permissions
- **Deliverables**:
  - `k8s/oci/namespace.yaml` - All namespaces
  - `k8s/oci/rbac.yaml` - Role, RoleBinding definitions

#### 3.2 Ingress Controller & Load Balancer
- **Decision**: NGINX Ingress Controller + OCI Load Balancer
- **Architecture**:
  ```
  Client
    ↓ (HTTP/HTTPS)
  OCI Load Balancer (public IP)
    ↓
  NGINX Ingress Controller (K8s service)
    ↓
  Application Services (backend, frontend)
  ```
- **TLS Strategy**: cert-manager with Let's Encrypt
- **Deliverables**:
  - `k8s/oci/ingress-controller.yaml` - NGINX Helm chart values
  - `k8s/oci/ingress.yaml` - Ingress rules for routing
  - `k8s/oci/cert-manager.yaml` - Certificate automation

#### 3.3 Secrets Management
- **Decision**: OCI Vault + Kubernetes Secrets
- **Secret Categories**:
  - OCI credentials (stored in OCI Vault)
  - Database URLs (Kubernetes Secret)
  - API keys (OCI Vault)
  - TLS certificates (cert-manager)
- **Implementation**:
  1. Create OCI Vault and secret keys
  2. Configure RBAC for secret access
  3. Define Kubernetes secrets from vault external-secrets
- **Deliverables**:
  - `k8s/oci/external-secrets.yaml` - OCI Vault integration
  - `k8s/oci/secrets.yaml` - Application secrets template
  - Secret rotation procedures

### Phase 4: Application Deployment (Days 5-7)

**Objective**: Deploy and configure application services

#### 4.1 Kafka Cluster
- **Decision**: Stateful Kafka deployment on Kubernetes
- **Configuration**:
  - 3 broker replicas (for quorum)
  - 3 broker replicas minimum in-sync (reliability)
  - 50GB persistent storage per broker
  - ZooKeeper (3 replicas) for coordination
- **Implementation**:
  1. Deploy ZooKeeper StatefulSet
  2. Deploy Kafka brokers as StatefulSet
  3. Create topics for application events
  4. Configure broker replicas and partitions
- **Deliverables**:
  - `k8s/oci/kafka-namespace.yaml` - Kafka namespace
  - `k8s/kafka/kafka-statefulset.yaml` - Kafka brokers
  - `k8s/kafka/zookeeper.yaml` - ZooKeeper coordination
  - Kafka topic configuration

#### 4.2 Backend Service Deployment
- **Decision**: 3 replicas for load balancing and redundancy
- **Configuration**:
  - Image: Backend from OCIR
  - Replicas: 3
  - CPU: 200m request, 1000m limit
  - Memory: 256Mi request, 1Gi limit
  - Health checks: Liveness and readiness probes
  - Environment: Database URL, Kafka brokers from secrets
- **Implementation**:
  1. Create backend deployment manifest
  2. Configure service discovery
  3. Add network policies (allow from frontend, Kafka)
  4. Set up autoscaling (HPA)
- **Deliverables**:
  - `k8s/manifests/backend-deployment.yaml`
  - `k8s/manifests/backend-service.yaml`
  - `k8s/oci/backend-hpa.yaml` - Horizontal Pod Autoscaler

#### 4.3 Frontend Service Deployment
- **Decision**: 3 replicas, static content + reverse proxy
- **Configuration**:
  - Image: Frontend from OCIR
  - Replicas: 3
  - CPU: 100m request, 500m limit
  - Memory: 128Mi request, 512Mi limit
  - Health checks: HTTP endpoint checks
- **Implementation**:
  1. Create frontend deployment
  2. Configure service for external routing
  3. Set up Ingress rules for domain
  4. TLS termination at ingress layer
- **Deliverables**:
  - `k8s/manifests/frontend-deployment.yaml`
  - `k8s/manifests/frontend-service.yaml`

#### 4.4 Supporting Services
- **Notification Service**:
  - Consumes events from Kafka
  - Sends notifications (email, Slack)
  - 2 replicas
- **Recurring Task Service**:
  - Processes recurring task scheduling
  - Publishes task events
  - 2 replicas
- **Deliverables**:
  - Service deployments in appropriate manifests

### Phase 5: Monitoring & Alerting (Days 7-8)

**Objective**: Operational visibility and alerting

#### 5.1 Prometheus Deployment
- **Decision**: StatefulSet with persistent storage
- **Configuration**:
  - Storage: 50GB OCI Block Volume
  - Retention: 15 days
  - Scrape interval: 15 seconds
  - Scrape targets:
    - Kubernetes nodes and pods
    - Application custom metrics
    - Kafka brokers
- **Deliverables**:
  - `k8s/monitoring/prometheus-deployment.yaml`
  - `k8s/monitoring/prometheus-configmap.yaml` - Scrape configs
  - `scripts/prometheus-setup.sh` - Installation script

#### 5.2 Grafana Dashboards
- **Decision**: Community dashboards + custom application dashboards
- **Dashboards**:
  - Kubernetes cluster overview
  - Pod CPU/memory/network
  - Application request/response metrics
  - Kafka producer/consumer lag
  - Database query performance
- **Deliverables**:
  - `k8s/monitoring/grafana-deployment.yaml`
  - `k8s/monitoring/grafana-dashboards.json`
  - Dashboard import scripts

#### 5.3 AlertManager Configuration
- **Decision**: Rule-based alerting with Slack integration
- **Alert Rules**:
  - Pod restart rate > 3/hour → Warning
  - API latency p95 > 500ms → Warning
  - API error rate > 5% → Critical
  - Kafka consumer lag > 60s → Warning
  - Node CPU > 80% → Warning
- **Notification Channels**:
  - Slack #alerts channel
  - Email escalation (optional)
- **Deliverables**:
  - `k8s/monitoring/alert-rules.yaml`
  - `k8s/monitoring/alertmanager.yaml`

### Phase 6: Security Hardening (Days 8-9)

**Objective**: Production security posture

#### 6.1 TLS/HTTPS Configuration
- **Decision**: Automated certificates via cert-manager and Let's Encrypt
- **Implementation**:
  1. Install cert-manager
  2. Create ClusterIssuer for Let's Encrypt
  3. Update Ingress with certificate annotations
  4. Verify certificate auto-renewal
- **Deliverables**:
  - `k8s/oci/cert-manager.yaml` - Certificate issuer config
  - Ingress TLS configuration updates

#### 6.2 Network Policies
- **Decision**: Deny-all by default, allow explicit traffic
- **Policies**:
  - Allow ingress controller → backend/frontend
  - Allow backend → Kafka
  - Allow frontend → backend API
  - Allow monitoring → all services (prometheus scrape)
- **Deliverables**:
  - `k8s/oci/network-policies.yaml`

#### 6.3 Database Encryption
- **Decision**: Neon native encryption + transport layer TLS
- **Implementation**:
  1. Enable SSL connections in Neon
  2. Update connection strings with SSL mode
  3. Configure pod SSL certificates
- **Deliverables**:
  - Database connection string configuration
  - SSL certificate validation in application

#### 6.4 Audit Logging
- **Decision**: Application-level audit logging middleware
- **Implementation**:
  1. Enable backend audit middleware
  2. Log all API requests/responses
  3. Send audit logs to centralized location
  4. Set up log retention policies
- **Deliverables**:
  - Audit logging middleware already in Phase 6
  - Log forwarding configuration

### Phase 7: Validation & Testing (Days 9-10)

**Objective**: Operational readiness verification

#### 7.1 Health Checks
- **Decision**: Automated health verification script
- **Checks**:
  - OCI resources exist and accessible
  - OKE cluster healthy (nodes ready)
  - Services running and ready (3/3 replicas)
  - Load balancer responding
  - Database connectivity verified
  - Kafka brokers healthy
- **Deliverables**:
  - `scripts/oci-validate.sh` - Comprehensive health check

#### 7.2 Performance Testing
- **Decision**: Load testing and latency benchmarks
- **Scenarios**:
  - Sustained load: 100 req/s
  - Spike load: 500 req/s
  - Long connection: Monitor memory/CPU
- **Deliverables**:
  - Load test script using k6 or locust
  - Performance baseline report

#### 7.3 Security Validation
- **Decision**: Penetration testing and security scanning
- **Checks**:
  - Network policies enforce isolation
  - TLS certificates valid
  - No public access to private resources
  - Secrets not exposed in logs
- **Deliverables**:
  - Security audit checklist and report

#### 7.4 Disaster Recovery Drills
- **Decision**: Test backup and restore procedures
- **Scenarios**:
  - Restore from OCI Block Volume snapshot
  - Pod failure detection and restart
  - Node failure and rescheduling
- **Deliverables**:
  - DR runbook and validation results

## 2. Architectural Decisions

### AD-1: Kubernetes as Primary Platform

**Decision**: Deploy all stateful and stateless workloads to OKE

**Rationale**:
- Unified platform for all services
- Industry standard for container orchestration
- Native support for networking, storage, and secrets
- Familiar to development team

**Trade-offs**:
- Operational complexity vs. full control
- Learning curve for team members

**Status**: Approved

---

### AD-2: Persistent Storage via OCI Block Volumes

**Decision**: Use OCI Block Volumes (not ephemeral storage) for Kafka, Prometheus, backups

**Rationale**:
- Data persistence across pod restarts
- Snapshots for backup and disaster recovery
- Consistent performance (IOPS)

**Trade-offs**:
- Higher cost vs. ephemeral storage
- Requires PVC management

**Status**: Approved

---

### AD-3: Open-Source Monitoring Stack (Prometheus + Grafana)

**Decision**: Self-managed Prometheus/Grafana instead of OCI Monitoring Service

**Rationale**:
- No per-metric pricing (cost efficient)
- Full control over retention and alerting
- Custom metrics from application
- Familiar tools for team

**Trade-offs**:
- Operational overhead vs. managed service
- Requires storage and resource management

**Status**: Approved

---

### AD-4: Kafka in Kubernetes (Not OCI Streaming)

**Decision**: Deploy Apache Kafka in OKE as StatefulSet

**Rationale**:
- Full control over broker configuration
- Familiar Kafka tooling and ecosystem
- Support for complex partitioning strategies
- No OCI service lock-in

**Trade-offs**:
- Operational complexity vs. managed OCI Streaming
- Resource overhead

**Status**: Approved

---

### AD-5: External Database (Neon PostgreSQL)

**Decision**: Keep Neon PostgreSQL external, don't migrate to OCI Database

**Rationale**:
- Reduces OCI infrastructure complexity
- Neon provides managed backup/restore
- Easier development environment alignment

**Trade-offs**:
- Data transfer costs for egress
- Cross-region latency (if in different region)

**Status**: Approved

---

### AD-6: Automated TLS via cert-manager

**Decision**: Use cert-manager with Let's Encrypt for HTTPS automation

**Rationale**:
- Automatic certificate renewal (no manual intervention)
- Free certificates (Let's Encrypt)
- Kubernetes-native certificate management
- No certificate management tools needed

**Trade-offs**:
- Requires cert-manager deployment
- DNS validation required

**Status**: Approved

---

## 3. Dependency Matrix

```
Phase 1: OCI Foundation
├── OCI CLI Setup
│   └─ Blocks: All OCI operations
├── VCN & Network
│   └─ Blocks: OKE cluster creation
└── OKE Cluster
    └─ Blocks: All Kubernetes deployments

Phase 2: Storage & Registry
├── Container Registry
│   └─ Blocks: Image deployment
└── Storage Classes
    └─ Blocks: Stateful workloads

Phase 3: Kubernetes Core
├── Namespaces & RBAC
│   └─ Blocks: Service deployments
├── Ingress Controller
│   └─ Blocks: External access
└── Secrets Management
    └─ Blocks: Service deployments

Phase 4: Application
├── Kafka
│   └─ Blocks: Backend service startup
├── Backend
│   └─ Blocks: Frontend integration
└── Frontend
    └─ Blocks: User access

Phase 5: Monitoring
├── Prometheus
│   └─ Blocks: Metrics collection
├── Grafana
│   └─ Blocks: Visualization
└── AlertManager
    └─ Blocks: Alert routing

Phase 6: Security
├── TLS/HTTPS
│   └─ Blocks: Production readiness
├── Network Policies
│   └─ Blocks: Security audit
└── Encryption
    └─ Blocks: Data protection
```

## 4. Risk Matrix and Mitigation

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|-----------|
| OCI resource quota exceeded | High | Low | Monitor quota, request increase early |
| Kubernetes version incompatibility | Medium | Low | Test manifest compatibility before upgrade |
| Kafka broker failure (1 of 3) | Medium | Medium | Kafka replication factor ≥2, monitoring |
| Network policy misconfiguration | High | Medium | Test policies in staging first, audit logs |
| TLS certificate expiration | Medium | Very Low | cert-manager auto-renewal, alerts |
| Database connection pool exhaustion | High | Low | Connection pooling config, monitoring |
| Storage capacity exhausted | Medium | Medium | Monitoring, auto-scaling PVCs, retention policies |
| OCI cost overrun | Medium | Medium | Set billing alerts, regular cost reviews |

## 5. Success Metrics

### Deployment Success Criteria

- [x] All OCI infrastructure created without errors
- [ ] OKE cluster health check: 100% nodes ready
- [ ] All services deployed: 3/3 replicas for stateless, 1/1 for stateful
- [ ] Load balancer: Successfully routes traffic
- [ ] Database connectivity: 100% successful connections
- [ ] Kafka cluster: All brokers healthy, topics accessible

### Operational Success Criteria

- [ ] Prometheus: Collecting metrics from all services
- [ ] Grafana: Dashboards display live data
- [ ] AlertManager: Alerts successfully triggered and routed
- [ ] TLS: Valid certificates, HTTPS working
- [ ] Security: Network policies enforced, audit logs flowing
- [ ] Performance: p95 latency < 500ms, error rate < 1%

### Cost Success Criteria

- [ ] Monthly cost within budget (< $300)
- [ ] No unexpected OCI charges
- [ ] Always Free tier resources optimized

## 6. Rollout Timeline

| Phase | Week 1 | Week 2 | Week 3 |
|-------|--------|--------|--------|
| Phase 1: OCI Foundation | Mon-Wed | | |
| Phase 2: Storage & Registry | Wed-Fri | | |
| Phase 3: Kubernetes Core | Fri-Sun | Mon-Tue | |
| Phase 4: Application | | Tue-Thu | |
| Phase 5: Monitoring | | Thu-Fri | |
| Phase 6: Security | | | Fri-Mon |
| Phase 7: Validation | | | Mon-Tue |
| **Launch** | | | **Tue EOD** |

**Parallel Work**: Phases 2-3 can overlap with Phase 1 OKE setup.

## 7. Documentation Structure

```
docs/
├── PHASE_6_OCI_DEPLOYMENT_SPEC.md (this file)
├── PHASE_6_OCI_DEPLOYMENT_PLAN.md (detailed implementation)
├── PHASE_6_OCI_DEPLOYMENT_TASKS.md (task breakdown)
├── OCI_QUICK_START.md (5-minute setup guide)
├── OCI_TROUBLESHOOTING.md (common issues)
├── OCI_COST_OPTIMIZATION.md (cost tuning)
└── OCI_OPERATIONS_RUNBOOK.md (daily operations)
```

## 8. Next Steps

1. **Immediate** (Today):
   - Gather OCI credentials (tenancy ID, user ID, API key)
   - Validate OCI account quota
   - Create GitHub secrets for CI/CD

2. **Day 1**:
   - Execute Phase 1 infrastructure setup
   - Verify OCI CLI authentication
   - Create VCN and security groups

3. **Day 2**:
   - Create OKE cluster
   - Set up container registry
   - Download kubeconfig

4. **Day 3-7**:
   - Execute remaining phases in sequence
   - Parallel testing and validation
   - Documentation updates

5. **Day 8-10**:
   - Security audit
   - Performance testing
   - DR drills
   - Launch readiness review

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Owner**: Cloud Architecture Team
