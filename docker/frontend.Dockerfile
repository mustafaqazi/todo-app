# Multi-stage Dockerfile for Next.js 16+ Frontend
# Using standalone output for minimal production image
# Based on Next.js official Docker example

# ============================================================================
# BUILD STAGE: Compile Next.js application
# ============================================================================
FROM node:20-alpine AS builder

WORKDIR /app

# Copy dependency files from frontend directory
COPY frontend/package*.json ./
COPY frontend/yarn.lock* frontend/pnpm-lock.yaml* ./

# Install dependencies
RUN npm install --legacy-peer-deps

# Copy application code from frontend directory
COPY frontend/ .

# Build Next.js application with standalone output
# This generates .next/standalone with minimal Node.js server
RUN npm run build

# ============================================================================
# RUNTIME STAGE: Minimal Node.js runtime
# ============================================================================
FROM node:20-alpine AS runner

WORKDIR /app

# Set production environment
ENV NODE_ENV=production
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

# Use existing node user (UID 1000) for security
# Copy standalone build from builder
COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
COPY --from=builder --chown=node:node /app/public ./public

# Switch to non-root user
USER node

# Expose port 3000 (Next.js default)
EXPOSE 3000

# Health check for Kubernetes
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost:3000/ || exit 1

# Start Next.js standalone server
CMD ["node", "server.js"]

# ============================================================================
# Image Metadata
# ============================================================================
LABEL org.opencontainers.image.title="Todo Frontend"
LABEL org.opencontainers.image.description="Next.js 16+ frontend for Todo AI Chatbot"
LABEL org.opencontainers.image.version="1.0.0"
LABEL org.opencontainers.image.vendor="Todo Project"
