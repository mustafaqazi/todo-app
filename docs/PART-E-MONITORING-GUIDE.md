# PART E: Monitoring & Logging Setup Guide

**Duration**: 20 minutes
**Complexity**: Intermediate
**Prerequisites**: OKE cluster deployed, applications running

---

## OVERVIEW

This guide sets up production-grade monitoring and logging:

1. **Prometheus**: Metrics collection and storage
2. **Grafana**: Dashboards and visualization
3. **OCI Logging Service**: Centralized log management
4. **AlertManager**: Alert routing and notifications
5. **Operational Dashboards**: Real-time monitoring

**Cost**: FREE (within Always-Free tier limits)

---

## PREREQUISITES

Before starting, ensure you have:

1. OKE cluster operational
2. All applications deployed (Chat API, Notification Service, Recurring Task Service)
3. kubectl configured and working
4. Access to OCI Console (optional, for viewing logs)

---

## ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────┐
│                    Monitoring Stack                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Application Pods                                           │
│  ├─ Chat API (metrics on :8000/metrics)                    │
│  ├─ Notification Service (metrics)                         │
│  └─ Recurring Task Service (metrics)                       │
│                │                                            │
│                ▼                                            │
│  Prometheus (Scraper)                                       │
│  ├─ Scrape interval: 15s                                   │
│  ├─ Metrics storage: PVC (20GB)                            │
│  ├─ Retention: 15 days                                     │
│  └─ Metrics exposed on :9090                               │
│                │                                            │
│                ├──────────────────────────┬─────────────┐  │
│                ▼                          ▼             ▼  │
│            Grafana           AlertManager      OCI Logging │
│            (Dashboard)       (Alert routing)   (Logs)      │
│            - 3000/tcp        - 9093/tcp                    │
│            - Real-time       - Notification               │
│            - Custom views    - Management                 │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## STEP 1: DEPLOY PROMETHEUS (5 minutes)

### 1.1 Create Monitoring Namespace

```bash
kubectl create namespace monitoring
```

### 1.2 Create ServiceAccount for Prometheus

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: ServiceAccount
metadata:
  name: prometheus
  namespace: monitoring

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: prometheus
rules:
- apiGroups: [""]
  resources:
  - nodes
  - nodes/proxy
  - services
  - endpoints
  - pods
  verbs: ["get", "list", "watch"]
- apiGroups: ["extensions"]
  resources:
  - ingresses
  verbs: ["get", "list", "watch"]
- nonResourceURLs: ["/metrics"]
  verbs: ["get"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: prometheus
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: prometheus
subjects:
- kind: ServiceAccount
  name: prometheus
  namespace: monitoring
EOF
```

### 1.3 Create Prometheus ConfigMap

```yaml
cat << 'EOF' | kubectl apply -f -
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
      external_labels:
        cluster: 'oke-todo-app'
        environment: 'production'

    # Alertmanager configuration
    alerting:
      alertmanagers:
      - static_configs:
        - targets:
          - alertmanager:9093

    # Load rules once and periodically evaluate them
    rule_files:
      - '/etc/prometheus/alert-rules.yml'

    scrape_configs:
      # Kubernetes API server
      - job_name: 'kubernetes-apiservers'
        kubernetes_sd_configs:
        - role: endpoints
        scheme: https
        tls_config:
          ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
        relabel_configs:
        - source_labels: [__meta_kubernetes_namespace, __meta_kubernetes_service_name, __meta_kubernetes_endpoint_port_name]
          action: keep
          regex: default;kubernetes;https

      # Kubernetes nodes
      - job_name: 'kubernetes-nodes'
        kubernetes_sd_configs:
        - role: node
        scheme: https
        tls_config:
          ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
        relabel_configs:
        - action: labelmap
          regex: __meta_kubernetes_node_label_(.+)
        - target_label: __address__
          replacement: kubernetes.default.svc:443
        - source_labels: [__meta_kubernetes_node_name]
          regex: (.+)
          target_label: __metrics_path__
          replacement: /api/v1/nodes/${1}/proxy/metrics

      # Kubelet metrics
      - job_name: 'kubernetes-kubelet'
        kubernetes_sd_configs:
        - role: nodes
        scheme: https
        tls_config:
          ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
        relabel_configs:
        - action: labelmap
          regex: __meta_kubernetes_node_label_(.+)
        - target_label: __address__
          replacement: kubernetes.default.svc:443
        - source_labels: [__meta_kubernetes_node_name]
          regex: (.+)
          target_label: __metrics_path__
          replacement: /api/v1/nodes/${1}/proxy/metrics

      # Service endpoints
      - job_name: 'kubernetes-endpoints'
        kubernetes_sd_configs:
        - role: endpoints
        relabel_configs:
        - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_scrape]
          action: keep
          regex: true
        - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_scheme]
          action: replace
          target_label: __scheme__
          regex: (https?)
        - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_path]
          action: replace
          target_label: __metrics_path__
          regex: (.+)
        - source_labels: [__address__, __meta_kubernetes_service_annotation_prometheus_io_port]
          action: replace
          target_label: __address__
          regex: ([^:]+)(?::\d+)?;(\d+)
          replacement: $1:$2
        - action: labelmap
          regex: __meta_kubernetes_service_label_(.+)
        - source_labels: [__meta_kubernetes_namespace]
          action: replace
          target_label: kubernetes_namespace
        - source_labels: [__meta_kubernetes_service_name]
          action: replace
          target_label: kubernetes_name

      # Pod metrics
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
        - action: labelmap
          regex: __meta_kubernetes_pod_label_(.+)
        - source_labels: [__meta_kubernetes_namespace]
          action: replace
          target_label: kubernetes_namespace
        - source_labels: [__meta_kubernetes_pod_name]
          action: replace
          target_label: kubernetes_pod_name

  alert-rules.yml: |
    groups:
    - name: application
      interval: 30s
      rules:
      # Pod down alert
      - alert: PodDown
        expr: up{job=~"kubernetes-pods"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Pod {{ $labels.kubernetes_pod_name }} is down"
          description: "Pod {{ $labels.kubernetes_namespace }}/{{ $labels.kubernetes_pod_name }} has been down for more than 2 minutes"

      # High memory usage
      - alert: HighMemoryUsage
        expr: |
          (container_memory_usage_bytes{pod_name=~"chat-api|notification-service|recurring-task-service"}
          / container_spec_memory_limit_bytes) > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage in {{ $labels.pod_name }}"
          description: "Pod {{ $labels.pod_name }} memory usage is above 80%"

      # High CPU usage
      - alert: HighCPUUsage
        expr: |
          (rate(container_cpu_usage_seconds_total{pod_name=~"chat-api|notification-service|recurring-task-service"}[5m])
          * on(pod_name) container_spec_cpu_quota) > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage in {{ $labels.pod_name }}"
          description: "Pod {{ $labels.pod_name }} CPU usage is above 80%"

      # Database connection errors
      - alert: DatabaseConnectionError
        expr: rate(database_connection_errors_total[5m]) > 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection errors detected"
          description: "Database connection errors rate: {{ $value }} errors/sec"

      # API error rate high
      - alert: HighAPIErrorRate
        expr: |
          (sum(rate(http_requests_total{status=~"5.."}[5m]))
          / sum(rate(http_requests_total[5m]))) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High API error rate"
          description: "API error rate is {{ $value | humanizePercentage }}"

    - name: kubernetes
      interval: 30s
      rules:
      # Node not ready
      - alert: NodeNotReady
        expr: kube_node_status_condition{condition="Ready",status="true"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Node {{ $labels.node }} is not ready"
          description: "Node has been unready for more than 5 minutes"

      # Persistent volume full
      - alert: PersistentVolumeAlmostFull
        expr: |
          (kubelet_volume_stats_used_bytes / kubelet_volume_stats_capacity_bytes) > 0.85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Persistent volume almost full"
          description: "PV {{ $labels.persistentvolumeclaim }} is {{ $value | humanizePercentage }} full"
EOF
```

### 1.4 Create Prometheus PVC

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: prometheus-storage
  namespace: monitoring
spec:
  accessModes:
  - ReadWriteOnce
  storageClassName: oci-bv  # Use OCI Block Volume
  resources:
    requests:
      storage: 20Gi
EOF
```

### 1.5 Deploy Prometheus

```yaml
cat << 'EOF' | kubectl apply -f -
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
      securityContext:
        fsGroup: 65534
        runAsUser: 65534
        runAsNonRoot: true
      containers:
      - name: prometheus
        image: prom/prometheus:v2.40.0
        imagePullPolicy: IfNotPresent
        args:
          - '--config.file=/etc/prometheus/prometheus.yml'
          - '--storage.tsdb.path=/prometheus'
          - '--storage.tsdb.retention.time=15d'
          - '--web.console.libraries=/usr/share/prometheus/console_libraries'
          - '--web.console.templates=/usr/share/prometheus/consoles'
        ports:
        - containerPort: 9090
          name: http
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
          readOnly: true
        - name: storage
          mountPath: /prometheus
        resources:
          requests:
            cpu: 250m
            memory: 512Mi
          limits:
            cpu: 500m
            memory: 1Gi
        livenessProbe:
          httpGet:
            path: /-/healthy
            port: 9090
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
        readinessProbe:
          httpGet:
            path: /-/ready
            port: 9090
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 5
      volumes:
      - name: config
        configMap:
          name: prometheus-config
      - name: storage
        persistentVolumeClaim:
          claimName: prometheus-storage

---
apiVersion: v1
kind: Service
metadata:
  name: prometheus
  namespace: monitoring
  labels:
    app: prometheus
spec:
  type: ClusterIP
  ports:
  - port: 9090
    targetPort: 9090
    name: http
  selector:
    app: prometheus
EOF
```

### 1.6 Verify Prometheus

```bash
# Check pod status
kubectl get pod -n monitoring -l app=prometheus

# Port forward to access UI
kubectl port-forward -n monitoring svc/prometheus 9090:9090 &

# Access at http://localhost:9090
# Check Status > Targets to see scrape targets
```

---

## STEP 2: DEPLOY GRAFANA (5 minutes)

### 2.1 Create Grafana Deployment

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata:
  name: grafana
  namespace: monitoring
  labels:
    app: grafana
spec:
  replicas: 1
  selector:
    matchLabels:
      app: grafana
  template:
    metadata:
      labels:
        app: grafana
    spec:
      securityContext:
        fsGroup: 472
        runAsUser: 472
        runAsNonRoot: true
      containers:
      - name: grafana
        image: grafana/grafana:9.3.0
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 3000
          name: http
        env:
        - name: GF_SECURITY_ADMIN_USER
          value: "admin"
        - name: GF_SECURITY_ADMIN_PASSWORD
          valueFrom:
            secretKeyRef:
              name: grafana-admin
              key: password
        - name: GF_INSTALL_PLUGINS
          value: "grafana-piechart-panel"
        volumeMounts:
        - name: storage
          mountPath: /var/lib/grafana
        - name: datasources
          mountPath: /etc/grafana/provisioning/datasources
        - name: dashboards
          mountPath: /etc/grafana/provisioning/dashboards
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /api/health
            port: 3000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/health
            port: 3000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: storage
        emptyDir: {}
      - name: datasources
        configMap:
          name: grafana-datasources
      - name: dashboards
        configMap:
          name: grafana-dashboards

---
apiVersion: v1
kind: Service
metadata:
  name: grafana
  namespace: monitoring
  labels:
    app: grafana
spec:
  type: ClusterIP
  ports:
  - port: 3000
    targetPort: 3000
    name: http
  selector:
    app: grafana

---
apiVersion: v1
kind: Secret
metadata:
  name: grafana-admin
  namespace: monitoring
type: Opaque
stringData:
  password: "admin123"  # Change this!
EOF
```

### 2.2 Create Grafana Datasources

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-datasources
  namespace: monitoring
data:
  prometheus.yaml: |
    apiVersion: 1
    datasources:
    - name: Prometheus
      type: prometheus
      access: proxy
      url: http://prometheus:9090
      isDefault: true
      editable: true
EOF
```

### 2.3 Create Dashboard ConfigMap

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-dashboards
  namespace: monitoring
data:
  dashboard-provider.yaml: |
    apiVersion: 1
    providers:
    - name: 'Default'
      orgId: 1
      folder: ''
      type: file
      disableDeletion: false
      updateIntervalSeconds: 10
      allowUiUpdates: true
      options:
        path: /etc/grafana/provisioning/dashboards
EOF
```

### 2.4 Verify Grafana

```bash
# Check pod status
kubectl get pod -n monitoring -l app=grafana

# Port forward to access UI
kubectl port-forward -n monitoring svc/grafana 3000:3000 &

# Access at http://localhost:3000
# Login: admin / admin123
# Add Prometheus datasource: http://prometheus:9090
```

---

## STEP 3: SET UP OCI LOGGING (5 minutes)

### 3.1 Enable OCI Logging for Namespace

```bash
# Create log group in OCI Console
# Or via CLI:
oci logging log-group create \
  --display-name "todo-app-logs" \
  --compartment-id $OCI_COMPARTMENT_ID
```

### 3.2 Create Unified Logging Agent Config

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
  namespace: monitoring
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         5
        Daemon        off
        Log_Level     info
        Parsers_File  parsers.conf

    [INPUT]
        Name              tail
        Path              /var/log/containers/*_default_*.log
        Parser            docker
        Tag               app.*
        Refresh_Interval  5
        Mem_Buf_Limit     50MB
        Skip_Long_Lines   On

    [OUTPUT]
        Name   oci_logging
        Match  app.*
        resource_type    KUBERNETES_CLUSTER
        log_group_id     ${LOG_GROUP_ID}
        log_id           ${LOG_ID}

  parsers.conf: |
    [PARSER]
        Name        docker
        Format      json
        Time_Key    time
        Time_Format %Y-%m-%dT%H:%M:%S.%L%z
EOF
```

### 3.3 View Logs in OCI Console

1. Go to OCI Console
2. Navigate to Logging > Log Groups
3. Select "todo-app-logs"
4. View incoming application logs

---

## STEP 4: CREATE MONITORING DASHBOARDS (3 minutes)

### 4.1 Import Kubernetes Dashboard

In Grafana:

1. Click **+** (Create) > **Import**
2. Enter Dashboard ID: **6417** (Kubernetes cluster monitoring)
3. Click **Load**
4. Select Prometheus datasource
5. Click **Import**

### 4.2 Create Custom Application Dashboard

Create a custom dashboard in Grafana:

1. Click **+** (Create) > **Dashboard**
2. Add panels:

**Panel 1: Pod Count**
```
Query: count(up{job=~"kubernetes-pods"})
Visualization: Stat
Title: Running Pods
```

**Panel 2: Memory Usage**
```
Query: sum(container_memory_usage_bytes) / 1024 / 1024 / 1024
Visualization: Graph
Title: Memory Usage (GB)
```

**Panel 3: CPU Usage**
```
Query: sum(rate(container_cpu_usage_seconds_total[5m])) * 100
Visualization: Graph
Title: CPU Usage (%)
```

**Panel 4: Request Rate**
```
Query: sum(rate(http_requests_total[5m]))
Visualization: Graph
Title: Request Rate (req/s)
```

**Panel 5: Error Rate**
```
Query: sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
Visualization: Stat
Title: Error Rate (%)
```

3. Save dashboard as "Todo App Monitoring"

---

## STEP 5: CONFIGURE ALERTING (2 minutes)

### 5.1 Deploy AlertManager

```yaml
cat << 'EOF' | kubectl apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: alertmanager-config
  namespace: monitoring
data:
  alertmanager.yml: |
    global:
      resolve_timeout: 5m

    route:
      group_by: ['alertname', 'cluster']
      group_wait: 10s
      group_interval: 10s
      repeat_interval: 12h
      receiver: 'default'
      routes:
      - match:
          severity: critical
        receiver: 'critical'

    receivers:
    - name: 'default'
      # Add webhook or email here

    - name: 'critical'
      # Add critical notification channel here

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
        image: prom/alertmanager:v0.24.0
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
  ports:
  - port: 9093
    targetPort: 9093
  selector:
    app: alertmanager
EOF
```

### 5.2 Test Alert

```bash
# Send test alert to AlertManager
curl -X POST -H 'Content-Type: application/json' \
  -d '[{
    "status": "firing",
    "labels": {
      "alertname": "TestAlert",
      "severity": "critical"
    },
    "annotations": {
      "summary": "This is a test alert"
    }
  }]' \
  http://localhost:9093/api/v1/alerts
```

---

## STEP 6: VERIFICATION (3 minutes)

### 6.1 Verify All Components Running

```bash
# Check all monitoring pods
kubectl get pods -n monitoring

# Expected output:
# alertmanager-xxx    1/1  Running
# grafana-xxx         1/1  Running
# prometheus-xxx      1/1  Running
```

### 6.2 Test Prometheus Scraping

```bash
# Port forward Prometheus
kubectl port-forward -n monitoring svc/prometheus 9090:9090 &

# Visit http://localhost:9090/targets
# Should see:
# - kubernetes-apiservers: UP
# - kubernetes-nodes: UP
# - kubernetes-pods: UP
# - kubernetes-endpoints: UP
```

### 6.3 Test Grafana Dashboards

```bash
# Port forward Grafana
kubectl port-forward -n monitoring svc/grafana 3000:3000 &

# Visit http://localhost:3000
# Login: admin / admin123
# Check dashboard data loading
```

### 6.4 Verify OCI Logging

```bash
# Check logs in OCI Console
# Navigate to: Logging > Log Groups > todo-app-logs
# Should see application logs flowing in
```

---

## MONITORING QUERIES

### Application Metrics

```promql
# Pod restarts (recent)
sum(increase(kube_pod_container_status_restarts_total[1h])) by (pod_name)

# Failed pods
count(kube_pod_status_phase{phase!="Running"})

# API request latency (p95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Database connection pool usage
mysql_global_status_threads_connected / mysql_global_variables_max_connections

# Task processing rate
rate(tasks_processed_total[5m])
```

### Infrastructure Metrics

```promql
# Node CPU usage
sum(rate(node_cpu_seconds_total{mode!="idle"}[5m])) by (node)

# Node memory available
node_memory_MemAvailable_bytes / 1024 / 1024 / 1024

# Disk usage per node
(node_filesystem_size_bytes - node_filesystem_avail_bytes) / node_filesystem_size_bytes

# Network traffic
rate(node_network_transmit_bytes_total[5m])
```

---

## TROUBLESHOOTING

### Prometheus not scraping metrics

```bash
# Check Prometheus targets
kubectl port-forward -n monitoring svc/prometheus 9090:9090
# Visit http://localhost:9090/targets
# Look for "DOWN" targets and check error messages

# Check pod annotations
kubectl get pods -A -o yaml | grep -A 5 "prometheus.io"
```

### Grafana not showing data

```bash
# Check datasource connection
# In Grafana: Configuration > Data Sources > Prometheus > Test

# Verify Prometheus is accessible
kubectl exec -it prometheus-xxx -n monitoring -- \
  curl http://prometheus:9090/api/v1/query?query=up
```

### Logs not appearing in OCI

```bash
# Check fluent-bit pod logs
kubectl logs -n monitoring -l app=fluent-bit

# Verify OCI credentials
kubectl get secret -n monitoring -o yaml

# Check log group exists in OCI Console
```

---

## BEST PRACTICES

1. **Alert on symptoms, not causes**
   - Alert on high error rate (symptom)
   - Not on high CPU (potential cause)

2. **Define clear escalation policies**
   - P1 (critical): Immediate
   - P2 (warning): Within 30 minutes
   - P3 (info): Within 24 hours

3. **Keep dashboards focused**
   - One dashboard per service
   - Max 8 panels per dashboard
   - Use consistent time ranges

4. **Review metrics regularly**
   - Daily: Error rates, latency
   - Weekly: Capacity trends
   - Monthly: Cost and optimization

5. **Implement runbooks**
   - Alert links to runbook
   - Document response procedures
   - Include remediation steps

---

## COST ANALYSIS

### Monitoring Stack Costs (Always-Free)

| Component | Cost |
|-----------|------|
| Prometheus Pod | FREE (k8s compute) |
| Grafana Pod | FREE (k8s compute) |
| PVC Storage (20GB) | FREE (always-free) |
| OCI Logging | FREE (10GB/month) |
| **Total** | **FREE** |

---

## NEXT STEPS

1. **Create operational runbooks**
   - Document alert responses
   - Define escalation procedures

2. **Implement SLOs**
   - Define availability targets
   - Set alert thresholds
   - Track error budgets

3. **Optimize dashboards**
   - Add custom metrics
   - Create alerting rules
   - Set notification channels

4. **Archive old metrics**
   - Set Prometheus retention
   - Archive to OCI Object Storage
   - Implement long-term metrics storage

---

## REFERENCES

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Kubernetes Monitoring](https://kubernetes.io/docs/tasks/debug-application-cluster/resource-metrics-pipeline/)
- [OCI Logging Service](https://docs.oracle.com/en-us/iaas/Content/Logging/Concepts/loggingoverview.htm)

---

**Guide Version**: 1.0
**Last Updated**: 2026-02-07
**Status**: Complete
**Estimated Time**: 20 minutes
