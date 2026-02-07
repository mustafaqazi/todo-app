# Phase V MCP Server Setup Guide

## Overview

The Phase V MCP Server integrates **10 specialized skills** and **5 core task management tools** to orchestrate the complete Phase V workflow from specification through production deployment on Oracle Cloud Infrastructure.

## Registered Skills

### Phase V Specialized Skills (10 total)

| # | Skill | Type | Purpose | Duration |
|---|-------|------|---------|----------|
| 1 | **phase-v-spec-generator** | Specification | Generate all 5 Phase V specifications with full architectures | 2-4 hrs |
| 2 | **phase-v-code-generator** | Code Generation | Produce production-ready backend, frontend, and integration code | 1-2 hrs |
| 3 | **phase-v-kafka-integrator** | Event Streaming | Setup Kafka topics, schemas, consumers, and producers | 1-2 hrs |
| 4 | **phase-v-kubernetes-deployer** | K8s Deployment | Create Minikube manifests with Dapr and Kafka cluster | 1-2 hrs |
| 5 | **phase-v-cloud-deployer** | Cloud Deploy | Deploy to OCI with OKE cluster, container registry, CI/CD | 1-2 hrs |
| 6 | **phase-v-validator** | QA | Validate code, tests, security, performance, readiness | 1 hr |
| 7 | **phase-v-orchestrator** | Orchestration | Orchestrate complete workflow across all stages | Varies |
| 8 | **phase-v-rapid-documentation** | Documentation | Generate runbooks, guides, operations docs | 1 hr |
| 9 | **phase-v-rapid-debugging** | Diagnostics | Debug issues, analyze logs, root cause analysis | On-demand |
| 10 | **phase-v-knowledge-transfer** | Knowledge Mgmt | Document architecture decisions and patterns | 30 min |

### Core Task Management Tools (5 total)

| Tool | Purpose |
|------|---------|
| **add-task** | Create new tasks |
| **list-tasks** | List and filter tasks |
| **complete-task** | Mark tasks as complete |
| **delete-task** | Remove tasks |
| **update-task** | Modify task details |

## Registration Methods

### Method 1: Using PowerShell (Windows)

```powershell
# Navigate to project root
cd E:\GH-Q4\Hackathon2\todo-app-Phase5

# Run registration script
.\. claude\register-phase-v-skills.ps1

# Optional: Enable verbose output
.\. claude\register-phase-v-skills.ps1 -Verbose
```

### Method 2: Using Bash (macOS/Linux)

```bash
# Navigate to project root
cd /path/to/todo-app-Phase5

# Make script executable
chmod +x .claude/register-phase-v-skills.sh

# Run registration script
./.claude/register-phase-v-skills.sh
```

### Method 3: Manual Registration

All skills are pre-installed in `.claude/Skills/`. To use them:

```bash
# List all registered skills
ls -la ./.claude/Skills/ | grep PHASE-V

# View skill configuration
cat ./.claude/mcp-server-config.json
```

## Configuration

The MCP server is configured via `.claude/mcp-server-config.json`:

```json
{
  "mcp_server": {
    "name": "Phase V MCP Server",
    "registered_skills": [ ... ],
    "configuration": {
      "authentication": {
        "type": "jwt",
        "user_isolation": true
      },
      "database": {
        "type": "neon-postgresql",
        "async": true
      }
    }
  }
}
```

### Key Configuration Options

- **Authentication**: JWT-based, with user isolation
- **Database**: Neon PostgreSQL with async support
- **Logging**: JSON format at info level
- **Security**: HTTPS required, CORS enabled, CSRF protection

## Workflow Stages

The Phase V workflow progresses through 8 stages:

```
1. Specification
   └─→ phase-v-spec-generator (2-4 hours)
       ├─ ADVANCED_FEATURES spec
       ├─ KAFKA_ARCHITECTURE spec
       ├─ DAPR_INTEGRATION spec
       ├─ MINIKUBE_DEPLOYMENT spec
       └─ OCI_DEPLOYMENT spec

2. Code Generation
   └─→ phase-v-code-generator (1-2 hours)
       ├─ Backend services
       ├─ Frontend components
       └─ Integration code

3. Event Integration
   └─→ phase-v-kafka-integrator (1-2 hours)
       ├─ Kafka topics & schemas
       ├─ Consumer services
       └─ Producer instrumentation

4. Kubernetes Deployment
   └─→ phase-v-kubernetes-deployer (1-2 hours)
       ├─ Minikube manifests
       ├─ Dapr integration
       └─ Kafka cluster

5. Cloud Deployment
   └─→ phase-v-cloud-deployer (1-2 hours)
       ├─ OKE cluster setup
       ├─ Container registry
       └─ CI/CD pipelines

6. Validation & Testing
   └─→ phase-v-validator (1 hour)
       ├─ Code quality checks
       ├─ Security scans
       └─ Performance validation

7. Documentation
   └─→ phase-v-rapid-documentation (1 hour)
       ├─ Runbooks
       ├─ Operational guides
       └─ Architecture docs

8. Production Readiness
   └─→ phase-v-rapid-debugging (30 minutes)
       ├─ Final diagnostics
       ├─ Health checks
       └─ Deployment verification
```

## Quick Start

### 1. Register Skills

```bash
# PowerShell (Windows)
.\. claude\register-phase-v-skills.ps1

# Bash (macOS/Linux)
./.claude/register-phase-v-skills.sh
```

### 2. Run Complete Workflow

Trigger the **phase-v-orchestrator** skill to run the entire pipeline:

```bash
# This will orchestrate all stages from spec generation to production deployment
claude-code phase-v-orchestrator
```

### 3. Run Individual Stages

Run specific skills for targeted work:

```bash
# Generate specifications
claude-code phase-v-spec-generator

# Generate code
claude-code phase-v-code-generator

# Setup event streaming
claude-code phase-v-kafka-integrator

# Deploy to Kubernetes
claude-code phase-v-kubernetes-deployer

# Deploy to Oracle Cloud
claude-code phase-v-cloud-deployer

# Validate & test
claude-code phase-v-validator

# Generate documentation
claude-code phase-v-rapid-documentation

# Debug issues
claude-code phase-v-rapid-debugging

# Knowledge transfer
claude-code phase-v-knowledge-transfer
```

## Skill Descriptions

### 1. phase-v-spec-generator
**Generates all 5 Phase V specifications with complete architecture details**

- Produces comprehensive specifications for:
  - Advanced Features (recurring tasks, reminders, tags, search)
  - Kafka Architecture (event streaming, topics, consumer patterns)
  - Dapr Integration (distributed app runtime, state management)
  - Minikube Deployment (local Kubernetes orchestration)
  - OCI Deployment (production Oracle Cloud Infrastructure)

**Output**: 5 `.spec.md` files ready for implementation

### 2. phase-v-code-generator
**Generates production-ready code for all Phase V services**

- Creates complete implementations for:
  - Backend services (FastAPI microservices)
  - Frontend components (Next.js + shadcn/ui)
  - Integration code (event handlers, API clients)
  - Database migrations (SQLModel schema updates)

**Output**: Ready-to-deploy code in `backend/`, `frontend/`, and migration files

### 3. phase-v-kafka-integrator
**Sets up event-driven architecture with Kafka**

- Configures:
  - Kafka topic schemas (task events, notification events)
  - Consumer services (notification handler, recurring task scheduler)
  - Producer instrumentation (event publishing from core services)
  - Topic partitioning and replication

**Output**: Kafka configuration files, consumer code, and Docker Compose setup

### 4. phase-v-kubernetes-deployer
**Creates Minikube deployment manifests for local testing**

- Generates:
  - Kubernetes manifests for all services
  - Dapr sidecar configurations
  - Kafka cluster StatefulSet
  - Persistent volumes for databases
  - Service mesh configuration

**Output**: Complete `k8s/manifests/` directory ready for `minikube apply`

### 5. phase-v-cloud-deployer
**Deploys to production Oracle Cloud Infrastructure**

- Sets up:
  - OKE (Oracle Kubernetes Engine) cluster
  - Container registry for images
  - GitHub Actions CI/CD pipeline
  - LoadBalancer service exposure
  - Monitoring and logging (OCI Observability)

**Output**: Terraform files, GitHub Actions workflows, deployment scripts

### 6. phase-v-validator
**Validates code quality, security, and readiness**

- Performs:
  - Code quality checks (linting, formatting)
  - Security scans (OWASP, dependency vulnerabilities)
  - Test coverage analysis
  - Performance benchmarks
  - Deployment readiness verification

**Output**: Validation report with issues and recommendations

### 7. phase-v-orchestrator
**Orchestrates the complete workflow end-to-end**

- Executes all stages in sequence:
  1. Specification generation
  2. Code generation
  3. Kafka integration setup
  4. Kubernetes deployment
  5. Cloud deployment
  6. Validation
  7. Documentation generation
  8. Production readiness checks

**Output**: Full deployment ready for production

### 8. phase-v-rapid-documentation
**Generates comprehensive operational documentation**

- Creates:
  - Runbooks for common operations
  - Deployment guides
  - Troubleshooting documentation
  - Architecture decision records (ADRs)
  - API documentation

**Output**: Complete documentation in `docs/` directory

### 9. phase-v-rapid-debugging
**Rapid diagnostics for Phase V issues**

- Provides:
  - Log analysis and correlation
  - Metrics collection and visualization
  - Root cause analysis tools
  - Health check diagnostics
  - Performance profiling

**Output**: Diagnostic report with recommendations

### 10. phase-v-knowledge-transfer
**Documents architecture and operational knowledge**

- Captures:
  - Architecture decision records
  - Operational patterns
  - Troubleshooting guides
  - Team knowledge base
  - Handoff documentation

**Output**: Knowledge base in `docs/knowledge-base/`

## File Structure

```
.claude/
├── mcp-server-config.json          # MCP server configuration
├── register-phase-v-skills.sh      # Bash registration script
├── register-phase-v-skills.ps1     # PowerShell registration script
├── MCP-SERVER-SETUP.md             # This file
└── Skills/
    ├── PHASE-V-SPEC-GENERATOR/
    ├── PHASE-V-CODE-GENERATOR/
    ├── PHASE-V-KAFKA-INTEGRATOR/
    ├── PHASE-V-KUBERNETES-DEPLOYER/
    ├── PHASE-V-CLOUD-DEPLOYER/
    ├── PHASE-V-VALIDATOR/
    ├── PHASE-V-ORCHESTRATOR/
    ├── PHASE-V-RAPID-DOCUMENTATION/
    ├── PHASE-V-RAPID-DEBUGGING/
    ├── PHASE-V-KNOWLEDGE-TRANSFER/
    ├── add-task/
    ├── list-tasks/
    ├── complete-task/
    ├── delete-task/
    └── update-task/
```

## Environment Variables

Ensure these are configured before running:

```bash
# Database
DATABASE_URL=postgresql://user:password@host/dbname

# OpenAI
OPENAI_API_KEY=your_api_key

# JWT
JWT_SECRET=your_jwt_secret

# Kafka (if running separately)
KAFKA_BROKER=kafka:9092
KAFKA_TOPIC_PREFIX=todo-app
```

## Troubleshooting

### Issue: Skills not found

```bash
# Check if skills directory exists
ls -la ./.claude/Skills/

# Verify skill structure
find ./.claude/Skills -name "SKILL.MD" -o -name "Skill.md"
```

### Issue: Configuration not loading

```bash
# Validate JSON configuration
cat ./.claude/mcp-server-config.json | jq .

# Check file permissions
chmod 644 ./.claude/mcp-server-config.json
```

### Issue: Skills not registering

```bash
# Check registration script logs
./. claude/register-phase-v-skills.ps1 -Verbose

# Manually verify each skill path
Test-Path ./.claude/Skills/PHASE-V-SPEC-GENERATOR
```

## Next Steps

1. **Register the skills** using the PowerShell or Bash script
2. **Run phase-v-orchestrator** to execute the complete workflow
3. **Monitor progress** through each workflow stage
4. **Validate** results with phase-v-validator
5. **Generate documentation** for team handoff
6. **Deploy to production** using the generated manifests

## Support

For issues or questions:
- Check the validation report from **phase-v-validator**
- Review logs using **phase-v-rapid-debugging**
- Consult knowledge base via **phase-v-knowledge-transfer**
- Run diagnostic checks before escalating

## License

Phase V MCP Server - Part of the Todo AI Chatbot Project
