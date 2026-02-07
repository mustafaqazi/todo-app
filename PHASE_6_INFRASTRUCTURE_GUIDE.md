# Phase 6: Infrastructure, Monitoring, and Security Setup Guide

## Overview

Phase 6 delivers comprehensive infrastructure automation for the todo-app deployment across three sub-phases:

- **Phase 6A**: Monitoring & Observability (Prometheus, Grafana, AlertManager)
- **Phase 6B**: Security & Encryption (TLS/HTTPS, Database Encryption, Audit Logging)
- **Phase 6C**: Performance Testing & Rate Limiting

## Phase 6A: Monitoring Setup

### Components

1. **Prometheus StatefulSet** (`k8s/monitoring/prometheus-deployment.yaml`)
   - Scrapes metrics from Chat API, Notification Service, Recurring Task Service
   - Stores 15 days of metrics in persistent storage
   - Exposes metrics endpoint on port 9090

2. **Grafana Dashboards** (`k8s/monitoring/grafana-dashboards.json`)
   - **Chat API Dashboard**: Request rate, latency (p95/p99), error rate, goroutines, memory
   - **Kafka Dashboard**: Producer/consumer lag, throughput, broker status
   - **System Dashboard**: Pod CPU/memory, restarts, disk usage, network I/O

3. **Alert Rules** (`k8s/monitoring/alert-rules.yaml`)
   - Pod restart alerts (>3/hour)
   - Latency spikes (p95 >500ms, p99 >1s)
   - Error rate alerts (>5%, >10%)
   - Kafka lag alerts (>60s, >5min)
   - Resource utilization alerts

### Deployment

```bash
# Deploy monitoring stack
kubectl apply -f k8s/monitoring/prometheus-deployment.yaml
kubectl apply -f k8s/monitoring/alert-rules.yaml

# Deploy Grafana (separate Helm chart or manifest)
helm repo add grafana https://grafana.github.io/helm-charts
helm install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml

# Import dashboards from grafana-dashboards.json
curl -X POST \
  -H "Content-Type: application/json" \
  -d @k8s/monitoring/grafana-dashboards.json \
  http://localhost:3000/api/dashboards/db

# Access Prometheus: http://localhost:9090
# Access Grafana: http://localhost:3000 (default admin/admin)
```

### Verification

```bash
# Check Prometheus service
kubectl get svc -n monitoring prometheus

# Query metrics
curl http://localhost:9090/api/v1/query?query=up

# Check alert manager
kubectl get alertmanager -n monitoring
```

## Phase 6B: Security Setup

### 1. Database Encryption

Script: `scripts/encrypt-db-setup.sh`

**For Neon PostgreSQL:**
```bash
export NEON_API_KEY=your-api-key
export NEON_PROJECT_ID=your-project-id
./scripts/encrypt-db-setup.sh neon
```

**For Local PostgreSQL:**
```bash
export DATABASE_URL=postgresql://user:pass@localhost/todo_db
./scripts/encrypt-db-setup.sh local
```

**Features:**
- AES-256 encryption keys generation
- Kubernetes secret encryption configuration
- Monthly key rotation setup
- Encryption at rest for database
- Transparent data encryption support

**Output:**
```
encryption-keys/
├── db-encryption.key          # Database encryption key
├── k8s-encryption.key         # Kubernetes secret encryption key
└── backups/                   # Key rotation backups
```

### 2. TLS/HTTPS Setup

Script: `scripts/tls-setup.sh`

**Install cert-manager:**
```bash
./scripts/tls-setup.sh install
```

**Configure certificates:**
```bash
./scripts/tls-setup.sh configure [namespace] [domain]
# Example:
./scripts/tls-setup.sh configure todo-app todo-app.local
```

**Verify configuration:**
```bash
./scripts/tls-setup.sh verify
```

**Features:**
- Self-signed CA for Minikube/development
- Per-service mTLS certificates
- HTTPS ingress with TLS termination
- TLS 1.3 minimum version
- NetworkPolicy for mTLS enforcement

### 3. Audit Logging

File: `backend/src/middleware/audit_logging.py`

**Integration with FastAPI:**
```python
from fastapi import FastAPI
from src.middleware.audit_logging import AuditLoggingMiddleware

app = FastAPI()
app.add_middleware(AuditLoggingMiddleware)
```

**Logs:**
- Task mutations (create, update, delete, complete)
- Authentication attempts (login, logout, failures)
- API access (method, path, latency, status)
- All written to `audit.log` and `api_access.log`

**Log Format:**
```json
{
  "timestamp": "2025-02-06T12:34:56.789Z",
  "event_type": "task_created",
  "user_id": "user-123",
  "resource_id": "task-456",
  "request_method": "POST",
  "request_path": "/api/tasks",
  "status_code": 201,
  "ip_address": "192.168.1.1",
  "changes": {"title": "New task", "priority": "high"}
}
```

### 4. Rate Limiting

File: `backend/src/middleware/rate_limiting.py`

**Integration with FastAPI:**
```python
from fastapi import FastAPI
from src.middleware.rate_limiting import RateLimitingMiddleware, RateLimitConfig

config = RateLimitConfig(
    default_requests_per_minute=100,
    default_requests_per_hour=10000
)

# Per-endpoint overrides
config.add_endpoint_override("GET", "/api/tasks", 1000, 100000)
config.add_endpoint_override("POST", "/api/tasks", 500, 50000)

app = FastAPI()
app.add_middleware(RateLimitingMiddleware, config=config)
```

**Response Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 47
X-RateLimit-Reset: 1707220496
```

**Rate Limit Exceeded (429):**
```json
{
  "detail": "Rate limit exceeded",
  "retry_after": 45
}
```

**Configuration:**
- Default: 100 requests/minute, 10,000 per hour
- Per-user tracking (JWT user_id)
- Per-IP fallback for unauthenticated requests
- Per-endpoint overrides supported

## Phase 6C: Performance Testing

File: `backend/tests/unit/test_performance.py`

### Run Benchmarks

```bash
# Run all performance benchmarks
pytest backend/tests/unit/test_performance.py -v --benchmark-only

# Run specific group
pytest backend/tests/unit/test_performance.py -v --benchmark-only -k "recurring"

# Compare with previous runs
pytest backend/tests/unit/test_performance.py -v --benchmark-only --benchmark-compare=0001

# Generate HTML report
pytest backend/tests/unit/test_performance.py -v --benchmark-only --benchmark-histogram
```

### Test Groups

1. **Recurring Tasks** (`@pytest.mark.benchmark(group="recurring")`)
   - 1,000 instances: <500ms
   - 10,000 instances: <5,000ms
   - Pattern parsing: <50ms for 100 patterns

2. **Search Operations** (`@pytest.mark.benchmark(group="search")`)
   - 10,000 tasks with filters: <200ms
   - 50,000 text search: <100ms
   - Tag filtering (10k tasks): <150ms

3. **API Endpoints** (`@pytest.mark.benchmark(group="endpoints")`)
   - GET /api/tasks: <200ms
   - POST /api/tasks: <200ms
   - GET /api/tasks/search: <250ms
   - GET /health: <50ms

4. **Database Queries** (`@pytest.mark.benchmark(group="database")`)
   - SELECT all (10k tasks): <100ms
   - Filtered WHERE: <150ms
   - JOIN (5k + tags): <200ms

5. **Memory Usage** (`@pytest.mark.benchmark(group="memory")`)
   - 10k task objects: <100MB
   - 100 concurrent requests: linear growth

### Install Requirements

```bash
pip install pytest-benchmark
```

### Acceptance Criteria

All tests must pass with benchmarks under specified thresholds. Results are automatically compared across runs.

## Integration Summary

### Adding Middleware to FastAPI App

```python
from fastapi import FastAPI
from src.middleware.audit_logging import AuditLoggingMiddleware
from src.middleware.rate_limiting import RateLimitingMiddleware, RateLimitConfig

app = FastAPI()

# Configure rate limiting
rate_limit_config = RateLimitConfig(
    default_requests_per_minute=100,
    default_requests_per_hour=10000
)
rate_limit_config.add_endpoint_override("GET", "/api/tasks", 1000, 100000)

# Add middleware (order matters - audit before rate limit)
app.add_middleware(AuditLoggingMiddleware)
app.add_middleware(RateLimitingMiddleware, config=rate_limit_config)
```

### Environment Variables

```bash
# Database encryption
export DATABASE_URL=postgresql://user:pass@host/db
export NEON_API_KEY=your-key
export NEON_PROJECT_ID=your-project

# TLS/HTTPS
export TLS_CERT_PATH=/path/to/cert.pem
export TLS_KEY_PATH=/path/to/key.pem

# Monitoring
export PROMETHEUS_RETENTION=15d
export GRAFANA_ADMIN_PASSWORD=secure-password

# Rate limiting
export RATE_LIMIT_PER_MINUTE=100
export RATE_LIMIT_PER_HOUR=10000
```

## Monitoring & Alerting Workflow

1. **Metrics Collection**: Prometheus scrapes endpoints every 15-30s
2. **Alert Evaluation**: AlertRules evaluated every 1 minute
3. **Threshold Violation**: If alert condition met for specified duration
4. **Alert Firing**: Notification sent to AlertManager
5. **Notification**: Slack, PagerDuty, or email integration (configure in AlertManager)

## Security Best Practices

1. **Encryption Keys**
   - Store in vault (HashiCorp or similar)
   - Rotate monthly
   - Never commit to version control
   - Use strong passphrases

2. **TLS/HTTPS**
   - Enforce TLS 1.3
   - Use mTLS for service-to-service
   - Manage certificate expiration
   - Automate renewal with cert-manager

3. **Audit Logging**
   - Monitor audit logs for anomalies
   - Retain logs per compliance requirements
   - Integrate with SIEM for alerting
   - Protect log files from tampering

4. **Rate Limiting**
   - Adjust per endpoint based on traffic
   - Monitor for DDoS patterns
   - Coordinate with firewall rules
   - Test graceful degradation

## Troubleshooting

### Prometheus Not Scraping Metrics

```bash
# Check targets status
kubectl port-forward -n monitoring prometheus-0 9090:9090
# Visit http://localhost:9090/targets

# Check service connectivity
kubectl exec -n monitoring prometheus-0 -- nc -zv chat-api.todo-app.svc.cluster.local 8000
```

### Certificate Issues

```bash
# Verify certificate
openssl x509 -in tls-certs/server-cert.pem -text -noout

# Check cert-manager logs
kubectl logs -n cert-manager deployment/cert-manager

# Verify ClusterIssuer
kubectl describe clusterissuer selfsigned-issuer
```

### High Latency Detected

1. Check Grafana dashboards for resource contention
2. Review audit logs for slow queries
3. Check Kafka lag for processing delays
4. Analyze database query plans
5. Scale deployment if needed

### Rate Limit False Positives

```python
# Adjust limits for specific endpoints
rate_limit_config.add_endpoint_override(
    "POST", "/api/tasks/import",
    requests_per_minute=1000,  # Higher limit for imports
    requests_per_hour=100000
)
```

## Files Generated

### Monitoring (Phase 6A)
- `k8s/monitoring/prometheus-deployment.yaml` (350 lines)
- `k8s/monitoring/alert-rules.yaml` (280 lines)
- `k8s/monitoring/grafana-dashboards.json` (300 lines)

### Security (Phase 6B)
- `scripts/encrypt-db-setup.sh` (450 lines)
- `scripts/tls-setup.sh` (500 lines)
- `backend/src/middleware/audit_logging.py` (350 lines)
- `backend/src/middleware/rate_limiting.py` (380 lines)

### Performance (Phase 6C)
- `backend/tests/unit/test_performance.py` (400 lines)

**Total: ~3,410 lines of production-ready infrastructure code**

## Next Steps

1. Deploy monitoring stack and verify Prometheus/Grafana access
2. Run encryption setup for database (Neon or local)
3. Configure TLS certificates for HTTPS
4. Integrate middleware into FastAPI application
5. Run performance benchmarks and establish baselines
6. Configure alerting destinations (Slack, PagerDuty, etc.)
7. Set up log aggregation and analysis
8. Document custom alert rules for your team

## Support

For issues or questions:
- Check logs: `kubectl logs -n monitoring prometheus-0`
- Review alert history: Prometheus -> Alerts
- Check cert-manager status: `kubectl get certificate -n todo-app`
- Monitor rate limit headers in API responses
- Review audit logs for security events
