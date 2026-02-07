# Phase V: Quick Reference Guide

## 📋 Phase V Kya Hai?

**Objective:** Todo Chatbot ko production-ready cloud system banalna with event-driven architecture

**Duration:** 5-6 weeks  
**Complexity:** Advanced (Kubernetes, Kafka, Dapr)

---

## 🎯 3 Main Parts

### Part A: Advanced Features (Week 2)
- ✅ Recurring Tasks (daily, weekly, monthly)
- ✅ Due Dates & Reminders (with timezone support)
- ✅ Priorities & Tags
- ✅ Advanced Search/Filter/Sort
- ✅ Kafka event integration

**Deliverable:** Chat API with all new features

### Part B: Local Deployment (Week 4)
- ✅ Minikube cluster setup
- ✅ Dapr installation & configuration
- ✅ Kafka deployment (Strimzi)
- ✅ All services running locally

**Deliverable:** Full stack on local Minikube

### Part C: Cloud Deployment (Week 5)
- ✅ OCI OKE cluster setup
- ✅ Redpanda Cloud or Strimzi on cloud
- ✅ CI/CD pipeline (GitHub Actions)
- ✅ Monitoring & Logging

**Deliverable:** Production-ready on Oracle Cloud

---

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────┐
│          KUBERNETES CLUSTER (Minikube/OKE)       │
│                                                  │
│  Chat API → Kafka Topic → Consumer Services     │
│   (FastAPI)   (Events)    (Notification,        │
│   + MCP Tools             Recurring Tasks)      │
│                                                  │
│  All talking via Dapr sidecars (abstraction)    │
│  Real-time sync via WebSocket                   │
│  Persistent storage: Neon DB (external)         │
└──────────────────────────────────────────────────┘
```

---

## 🔑 Key Technologies

| Component | Technology | Role |
|-----------|-----------|------|
| Chat API | FastAPI + MCP | Task operations |
| Database | Neon PostgreSQL | Persistent storage |
| Message Broker | Kafka (Strimzi/Redpanda) | Event streaming |
| Service Runtime | Dapr | Infrastructure abstraction |
| Container Orchestration | Kubernetes (Minikube → OCI) | Deployment |
| Monitoring | Prometheus + Grafana | Metrics & dashboards |
| Logging | Loki + Grafana | Centralized logs |
| CI/CD | GitHub Actions | Automated deployment |

---

## 📊 45 Tasks Breakdown

### Part A: Features (12 tasks) - 25 hours
| # | Task | Hours | Status |
|---|------|-------|--------|
| 1 | Database migrations | 2 | ⬜ |
| 2 | Recurring tasks logic | 4 | ⬜ |
| 3 | Due dates & reminders | 4 | ⬜ |
| 4 | Priority & tags | 3 | ⬜ |
| 5 | Search/filter/sort | 3 | ⬜ |
| 6 | Kafka schemas | 1 | ⬜ |
| 7 | Event publishing | 3 | ⬜ |
| 8 | ChatKit UI updates | 5 | ⬜ |

### Part B: Local Deployment (8 tasks) - 15 hours
| # | Task | Hours | Status |
|---|------|-------|--------|
| 9 | Minikube setup | 1 | ⬜ |
| 10 | Kafka + Strimzi | 3 | ⬜ |
| 11 | Dapr components | 2 | ⬜ |
| 12 | Chat API deployment | 2 | ⬜ |
| 13 | Notification Service | 2 | ⬜ |
| 14 | Recurring Task Service | 2 | ⬜ |
| 15 | Local testing | 3 | ⬜ |

### Part C: Cloud Deployment (15 tasks) - 28 hours
| # | Task | Hours | Status |
|---|------|-------|--------|
| 16 | OCI setup | 1 | ⬜ |
| 17 | OKE cluster | 2 | ⬜ |
| 18 | Dapr on OCI | 1 | ⬜ |
| 19 | Redpanda Cloud | 2 | ⬜ |
| 20 | OCI Registry | 1 | ⬜ |
| 21 | Deploy services | 4 | ⬜ |
| 22 | Ingress & DNS | 2 | ⬜ |
| 23 | GitHub Actions | 4 | ⬜ |
| 24 | Prometheus | 3 | ⬜ |
| 25 | Loki | 3 | ⬜ |
| 26 | Testing & validation | 5 | ⬜ |

### Integration & Testing (10 tasks) - 20 hours
| # | Task | Hours | Status |
|---|------|-------|--------|
| 27+ | E2E testing, load testing, security, docs | 20 | ⬜ |

**Total: 45 tasks, ~88 hours (~2 weeks full-time)**

---

## 🗓️ Weekly Schedule

### Week 1: Planning & Setup
- Day 1-2: Create specs for all features
- Day 3-4: Kafka & Dapr specs
- Day 5: Deployment specs
- Status: All specs approved ✅

### Week 2: Advanced Features
- Day 1: Database migrations
- Day 2: Recurring tasks
- Day 3: Due dates & reminders
- Day 4: Priority & tags
- Day 5: Search/filter/sort
- Status: All features implemented & tested ✅

### Week 3: Kafka Integration
- Day 1-2: Kafka schemas & Chat API integration
- Day 3: Consumer templates
- Day 4-5: Full testing
- Status: Event-driven architecture working ✅

### Week 4: Minikube
- Day 1-2: Cluster setup & Kafka
- Day 3-4: Dapr + Services
- Day 5: End-to-end testing
- Status: Local deployment complete ✅

### Week 5: OCI Cloud
- Day 1-2: OCI infrastructure
- Day 3: Image registry & deployment
- Day 4-5: CI/CD & monitoring
- Status: Production deployment ready ✅

### Week 6: Testing & Optimization
- Day 1-3: Testing & security audit
- Day 4-5: Documentation & go-live
- Status: Production ready ✅

---

## 🚀 Kafka Topics at a Glance

| Topic | Producer | Consumer | Purpose |
|-------|----------|----------|---------|
| task-events | Chat API | Recurring, Audit | All CRUD operations |
| reminders | Chat API | Notification | Reminder scheduling |
| task-updates | Chat API | WebSocket | Real-time sync |
| audit-log | Audit Service | Log storage | Activity history |

---

## 💾 Database Changes Summary

**New/Modified Tables:**
```
tasks (modified):
+ recurrence_pattern, recurrence_config, parent_task_id, is_recurring
+ due_at, timezone
+ priority, priority_color

tags (new):
+ id, user_id, name, color, created_at

task_tags (new - junction):
+ task_id, tag_id (composite PK)

reminders (new):
+ id, task_id, remind_at, reminder_type, status

notifications (new):
+ id, user_id, task_id, type, message, sent_at

recurrence_instances (new):
+ id, parent_task_id, instance_task_id, created_at, completed_at
```

---

## 🔐 Secrets Management

**Store in Kubernetes secrets (NOT in code):**
- `NEON_DATABASE_URL`
- `OPENAI_API_KEY`
- `SENDGRID_API_KEY`
- `REDPANDA_USERNAME` & `REDPANDA_PASSWORD`

**Reference in pods:**
```yaml
env:
- name: OPENAI_API_KEY
  valueFrom:
    secretKeyRef:
      name: todo-secrets
      key: openai-key
```

---

## 📈 Performance Targets

- API response time: < 200ms
- Kafka message lag: < 1 second
- Uptime: 99.9%
- Error rate: < 0.1%
- Load: 1000+ concurrent users

---

## 📚 Key Files to Create

```
/specs/phase-v/
├── 01-advanced-features.spec.md
├── 02-kafka-architecture.spec.md
├── 03-dapr-integration.spec.md
├── 04-minikube-deployment.spec.md
└── 05-oci-deployment.spec.md

/chat-api/
├── services/recurring_tasks.py
├── services/reminders.py
├── services/tags_service.py
├── services/search_service.py
└── kafka_publisher.py

/notification-service/
├── main.py
└── Dockerfile

/recurring-task-service/
├── main.py
└── Dockerfile

/k8s/
├── kafka/
│   ├── kafka-cluster.yaml
│   └── topics.yaml
├── dapr/
│   ├── kafka-pubsub.yaml
│   ├── statestore.yaml
│   └── kubernetes-secrets.yaml
├── deployments/
│   ├── chat-api.yaml
│   ├── notification-service.yaml
│   └── recurring-task-service.yaml
└── monitoring/
    ├── prometheus.yaml
    └── loki.yaml

/.github/workflows/
└── deploy-oci.yaml

/scripts/
├── setup-minikube.sh
└── cleanup-minikube.sh
```

---

## ✅ Checklist for Launch

**Pre-Week 2:**
- [ ] All specs reviewed & approved
- [ ] Minikube working locally
- [ ] Docker images building
- [ ] Neon DB accessible

**End of Week 2:**
- [ ] All features implemented
- [ ] Unit tests passing
- [ ] Features tested locally

**End of Week 3:**
- [ ] Kafka events flowing
- [ ] Consumers processing events
- [ ] Integration tests passing

**End of Week 4:**
- [ ] Minikube cluster running
- [ ] All services deployed locally
- [ ] E2E tests passing locally

**End of Week 5:**
- [ ] OCI cluster ready
- [ ] Services deployed to cloud
- [ ] CI/CD pipeline working
- [ ] HTTPS configured

**End of Week 6:**
- [ ] All tests passing (unit, integration, load)
- [ ] Monitoring operational
- [ ] Security audit passed
- [ ] Documentation complete
- [ ] Team trained
- [ ] Ready for production

---

## 🆘 Troubleshooting Quick Links

**Minikube Issues:**
- `minikube status` → check cluster
- `kubectl get pods -A` → see all pods
- `minikube logs` → debug cluster

**Kafka Issues:**
- `kubectl get pods -n kafka` → check Kafka pods
- `kubectl exec -it taskflow-kafka-kafka-0 -n kafka -- bash` → access broker
- `kafka-topics.sh --list --bootstrap-server localhost:9092` → list topics

**Dapr Issues:**
- `dapr status -k` → check Dapr
- `kubectl get components -n dapr-components` → check components
- `dapr logs -k -a chat-api` → view app logs

**Deployment Issues:**
- `kubectl describe pod <pod-name> -n todo-app` → get pod details
- `kubectl logs <pod-name> -n todo-app` → view logs
- `kubectl port-forward svc/chat-api 8000:8000 -n todo-app` → access service

---

## 🎁 Bonus Resources

**Documentation Files Included:**
1. **PHASE_V_COMPLETE_GUIDE.md** - Full technical details (everything)
2. **PHASE_V_TIMELINE.md** - Day-by-day breakdown with specs
3. **PHASE_V_CLAUDE_CODE_PROMPTS.md** - Copy-paste prompts for Claude Code
4. **PHASE_V_QUICK_REFERENCE.md** - This file (at a glance)

**How to Use:**
- `QUICK_REFERENCE` → this file (overview)
- `COMPLETE_GUIDE` → when you need technical details
- `TIMELINE` → when planning your week
- `CLAUDE_CODE_PROMPTS` → when implementing tasks

---

## 💡 Pro Tips

1. **Start with specs:** Don't code without specs
2. **Test incrementally:** Test each task before moving on
3. **Use branches:** feature/phase-v-task-N
4. **Commit often:** Atomic commits with clear messages
5. **Document as you go:** Update README with progress
6. **Keep it simple:** Start with Redpanda Cloud (not self-hosted Kafka)
7. **Monitor early:** Setup Prometheus from Week 1
8. **Automate testing:** CI/CD from the start

---

## 📞 Need Help?

**When stuck:**
1. Check COMPLETE_GUIDE for detailed explanations
2. Check CLAUDE_CODE_PROMPTS for implementation examples
3. Reference external docs: Dapr.io, Kubernetes.io, FastAPI.tiangolo.com
4. Use Claude Code to generate code snippets
5. Test locally first, then scale

---

## 🎯 Success Criteria

Phase V is **COMPLETE** when:

- ✅ All 12 advanced features working
- ✅ Kafka event streaming operational
- ✅ Minikube deployment successful
- ✅ OCI cloud deployment successful
- ✅ CI/CD pipeline automated
- ✅ Monitoring & logging operational
- ✅ Load testing passing (1000+ users)
- ✅ Security audit passed
- ✅ Documentation complete
- ✅ 99.9% uptime in production

---

**Aapka Phase V successful hoga! 🚀 Let's go! 💪**
