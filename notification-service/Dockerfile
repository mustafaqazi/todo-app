# Multi-stage Dockerfile for Notification Service (Email + Push Notifications)
# T046: Production Dockerfile with Dapr sidecar support
# Consumes reminder events from Kafka and sends notifications via SendGrid + Firebase

# ============================================================================
# BUILD STAGE: Compile dependencies efficiently
# ============================================================================
FROM python:3.11-slim AS builder

WORKDIR /tmp

# Install uv package manager for faster dependency resolution
RUN pip install --no-cache-dir uv==0.1.41

# Copy requirements file
COPY notification-service/requirements.txt ./

# Install dependencies in virtual environment
RUN UV_HTTP_TIMEOUT=120 uv pip install --system --break-system-packages -r requirements.txt

# ============================================================================
# RUNTIME STAGE: Minimal image with only runtime dependencies
# ============================================================================
FROM python:3.11-slim

# Security: Create non-root user for pod security standards
RUN groupadd -g 1000 appuser && \
    useradd -u 1000 -g appuser -s /usr/sbin/nologin appuser

WORKDIR /app

# Copy installed packages from builder stage
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code with proper ownership
COPY --chown=appuser:appuser notification-service/ .

# Python environment variables for proper logging and cache behavior
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/usr/local/bin:$PATH" \
    LOG_LEVEL=INFO

# Expose port 8001 for Dapr subscription endpoint
EXPOSE 8001

# Health check for Kubernetes liveness probe
# Checks if notification service is responsive to health queries
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health')" || exit 1

# Switch to non-root user before running application
USER appuser

# Start FastAPI with uvicorn
# --host 0.0.0.0: Listen on all interfaces (required for Kubernetes)
# --port 8001: Notification service port
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--access-log"]

# ============================================================================
# Image Metadata (OCI standards compliance)
# ============================================================================
LABEL org.opencontainers.image.title="Notification Service" \
      org.opencontainers.image.description="Dapr consumer service for email and push notifications" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.vendor="Phase5-Todo" \
      org.opencontainers.image.source="https://github.com/todo-app-phase5" \
      org.opencontainers.image.created="2025-02-05"
