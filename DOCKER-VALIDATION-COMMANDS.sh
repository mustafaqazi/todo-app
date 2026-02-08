#!/bin/bash
# Phase 5 Docker Image QA Validation - Reproducible Test Commands
# Generated: 2026-02-07
# All commands used during validation for reproducibility

set -e

echo "=================================="
echo "PHASE 5 DOCKER QA VALIDATION"
echo "=================================="

PROJECT_ROOT="/e/GH-Q4/Hackathon2/todo-app-Phase5"
cd "$PROJECT_ROOT"

echo ""
echo "=== 1. BUILD ALL IMAGES ==="
echo ""

echo "Building backend..."
docker build -f backend/Dockerfile -t todo-app-backend:latest .

echo "Building notification service..."
docker build -f notification-service/Dockerfile -t todo-app-notification:latest .

echo "Building recurring task service..."
docker build -f recurring-task-service/Dockerfile -t todo-app-recurring-tasks:latest .

echo ""
echo "=== 2. LIST IMAGES ==="
echo ""
docker images | grep "todo-app"

echo ""
echo "=== 3. ANALYZE IMAGE LAYERS ==="
echo ""

echo "Backend layers:"
docker history todo-app-backend:latest --human=true --no-trunc=false

echo ""
echo "Notification service layers:"
docker history todo-app-notification:latest --human=true --no-trunc=false

echo ""
echo "Recurring task service layers:"
docker history todo-app-recurring-tasks:latest --human=true --no-trunc=false

echo ""
echo "=== 4. SECURITY CHECKS ==="
echo ""

echo "Backend user:"
docker inspect --format='{{.Config.User}}' todo-app-backend:latest

echo "Notification service user:"
docker inspect --format='{{.Config.User}}' todo-app-notification:latest

echo "Recurring task service user:"
docker inspect --format='{{.Config.User}}' todo-app-recurring-tasks:latest

echo ""
echo "=== 5. VERIFY EXPOSED PORTS ==="
echo ""

echo "Backend ports:"
docker inspect todo-app-backend:latest --format='{{json .Config.ExposedPorts}}' | python -m json.tool

echo "Notification service ports:"
docker inspect todo-app-notification:latest --format='{{json .Config.ExposedPorts}}' | python -m json.tool

echo "Recurring task service ports:"
docker inspect todo-app-recurring-tasks:latest --format='{{json .Config.ExposedPorts}}' | python -m json.tool

echo ""
echo "=== 6. CHECK HEALTHCHECK CONFIGURATION ==="
echo ""

echo "Backend healthcheck:"
docker inspect todo-app-backend:latest --format='{{json .Config.Healthcheck}}' | python -m json.tool

echo "Notification service healthcheck:"
docker inspect todo-app-notification:latest --format='{{json .Config.Healthcheck}}' | python -m json.tool

echo "Recurring task service healthcheck:"
docker inspect todo-app-recurring-tasks:latest --format='{{json .Config.Healthcheck}}' | python -m json.tool

echo ""
echo "=== 7. VERIFY STARTUP COMMANDS ==="
echo ""

echo "Backend CMD:"
docker inspect todo-app-backend:latest --format='{{json .Config.Cmd}}' | python -m json.tool

echo "Notification service CMD:"
docker inspect todo-app-notification:latest --format='{{json .Config.Cmd}}' | python -m json.tool

echo "Recurring task service CMD:"
docker inspect todo-app-recurring-tasks:latest --format='{{json .Config.Cmd}}' | python -m json.tool

echo ""
echo "=== 8. CHECK OCI METADATA LABELS ==="
echo ""

echo "Backend labels:"
docker inspect todo-app-backend:latest --format='{{json .Config.Labels}}' | python -m json.tool

echo "Notification service labels:"
docker inspect todo-app-notification:latest --format='{{json .Config.Labels}}' | python -m json.tool

echo "Recurring task service labels:"
docker inspect todo-app-recurring-tasks:latest --format='{{json .Config.Labels}}' | python -m json.tool

echo ""
echo "=== 9. TEST ENVIRONMENT VARIABLE INJECTION ==="
echo ""

echo "Creating test environment file..."
cat > .env.test <<EOL
DATABASE_URL=postgresql+asyncpg://testuser:testpass@localhost:5432/testdb
BETTER_AUTH_SECRET=test-secret-key-for-docker-validation-only-not-production
COHERE_API_KEY=test-cohere-api-key-placeholder
JWT_SECRET_KEY=test-jwt-secret-for-validation
SENDGRID_API_KEY=test-sendgrid-key
FIREBASE_CREDENTIALS_PATH=/app/firebase-test.json
LOG_LEVEL=INFO
EOL

echo "Testing backend environment variables:"
docker run --rm --env-file .env.test todo-app-backend:latest env | grep -E "DATABASE_URL|COHERE_API_KEY|BETTER_AUTH_SECRET" || true

echo ""
echo "=== 10. IMAGE SIZE SUMMARY ==="
echo ""

echo "Backend:"
docker images todo-app-backend:latest --format "ID: {{.ID}}, Size: {{.Size}}, Created: {{.CreatedAt}}"

echo "Notification Service:"
docker images todo-app-notification:latest --format "ID: {{.ID}}, Size: {{.Size}}, Created: {{.CreatedAt}}"

echo "Recurring Task Service:"
docker images todo-app-recurring-tasks:latest --format "ID: {{.ID}}, Size: {{.Size}}, Created: {{.CreatedAt}}"

echo ""
echo "=================================="
echo "VALIDATION COMPLETE"
echo "=================================="
echo ""
echo "See PHASE5-DOCKER-VALIDATION-REPORT.md for detailed results"
echo "See DOCKER-QA-SUMMARY.txt for quick summary"
echo ""
