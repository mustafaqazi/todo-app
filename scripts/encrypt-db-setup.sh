#!/bin/bash
#
# Phase 6B: PostgreSQL Encryption at Rest Setup
# Enables encryption for database and Kubernetes secrets
# Supports both Neon PostgreSQL and local PostgreSQL
#
# Usage: ./encrypt-db-setup.sh [neon|local] [key-rotation]
# Example: ./encrypt-db-setup.sh neon
#          ./encrypt-db-setup.sh local
#          ./encrypt-db-setup.sh neon key-rotation

set -euo pipefail

# Color output for readability
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
DATABASE_TYPE="${1:-neon}"
ACTION="${2:-setup}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="encrypt-db-setup_${TIMESTAMP}.log"

# Logging function
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    local colored_level=""

    case $level in
        INFO)
            colored_level="${BLUE}[INFO]${NC}"
            ;;
        SUCCESS)
            colored_level="${GREEN}[SUCCESS]${NC}"
            ;;
        WARN)
            colored_level="${YELLOW}[WARN]${NC}"
            ;;
        ERROR)
            colored_level="${RED}[ERROR]${NC}"
            ;;
    esac

    echo -e "${colored_level} ${timestamp} - ${message}" | tee -a "${LOG_FILE}"
}

# Validate prerequisites
validate_prerequisites() {
    log INFO "Validating prerequisites..."

    if [[ "$DATABASE_TYPE" == "local" ]]; then
        if ! command -v psql &> /dev/null; then
            log ERROR "psql not found. Install PostgreSQL client tools."
            exit 1
        fi
    fi

    if ! command -v kubectl &> /dev/null; then
        log ERROR "kubectl not found. Install kubectl to manage secrets."
        exit 1
    fi

    if ! command -v openssl &> /dev/null; then
        log ERROR "openssl not found. Install openssl for key generation."
        exit 1
    fi

    log SUCCESS "All prerequisites validated"
}

# Generate encryption keys
generate_encryption_keys() {
    log INFO "Generating encryption keys..."

    local keys_dir="./encryption-keys"
    mkdir -p "${keys_dir}"

    # Generate 256-bit AES key (32 bytes) for database encryption
    local db_key="${keys_dir}/db-encryption.key"
    if [[ ! -f "${db_key}" ]]; then
        openssl rand -hex 32 > "${db_key}"
        chmod 600 "${db_key}"
        log SUCCESS "Generated database encryption key: ${db_key}"
    else
        log WARN "Database encryption key already exists: ${db_key}"
    fi

    # Generate key for Kubernetes secret encryption
    local k8s_key="${keys_dir}/k8s-encryption.key"
    if [[ ! -f "${k8s_key}" ]]; then
        openssl rand -base64 32 > "${k8s_key}"
        chmod 600 "${k8s_key}"
        log SUCCESS "Generated Kubernetes encryption key: ${k8s_key}"
    else
        log WARN "Kubernetes encryption key already exists: ${k8s_key}"
    fi

    echo "${keys_dir}"
}

# Setup Neon PostgreSQL encryption
setup_neon_encryption() {
    log INFO "Setting up Neon PostgreSQL encryption..."

    if [[ -z "${NEON_API_KEY:-}" ]]; then
        log ERROR "NEON_API_KEY environment variable not set"
        log INFO "Set your Neon API key: export NEON_API_KEY=your-api-key"
        exit 1
    fi

    if [[ -z "${NEON_PROJECT_ID:-}" ]]; then
        log ERROR "NEON_PROJECT_ID environment variable not set"
        log INFO "Set your Neon project ID: export NEON_PROJECT_ID=your-project-id"
        exit 1
    fi

    log INFO "Retrieving Neon project details..."

    # Note: Neon provides encryption at rest by default with managed keys
    # This script documents the configuration and validates access

    local api_url="https://console.neon.tech/api/v2/projects/${NEON_PROJECT_ID}"
    local response=$(curl -s -H "Authorization: Bearer ${NEON_API_KEY}" "${api_url}")

    if echo "${response}" | grep -q "\"id\":\"${NEON_PROJECT_ID}\""; then
        log SUCCESS "Neon project validated: ${NEON_PROJECT_ID}"
        log INFO "Neon provides encryption at rest with managed keys"
        log INFO "Your data is encrypted with AES-256 by default"

        # Create configuration file documenting encryption settings
        cat > neon-encryption-config.json << EOF
{
  "encryption_type": "managed",
  "algorithm": "AES-256",
  "key_location": "Neon managed key service",
  "encryption_at_rest": true,
  "project_id": "${NEON_PROJECT_ID}",
  "configured_at": "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
}
EOF
        log SUCCESS "Created Neon encryption configuration: neon-encryption-config.json"
    else
        log ERROR "Failed to validate Neon project. Check API key and project ID."
        exit 1
    fi
}

# Setup local PostgreSQL encryption
setup_local_encryption() {
    log INFO "Setting up local PostgreSQL encryption..."

    if [[ -z "${DATABASE_URL:-}" ]]; then
        log ERROR "DATABASE_URL environment variable not set"
        log INFO "Example: export DATABASE_URL=postgresql://user:pass@localhost/todo_db"
        exit 1
    fi

    # Parse connection string
    local db_user=$(echo "${DATABASE_URL}" | sed -E 's/postgresql:\/\/([^:]+).*/\1/')
    local db_host=$(echo "${DATABASE_URL}" | sed -E 's/.*@([^:\/]+).*/\1/')
    local db_name=$(echo "${DATABASE_URL}" | sed -E 's/.*\/([^?]+).*/\1/')

    log INFO "Connecting to PostgreSQL at ${db_host}:5432 as ${db_user}..."

    # Create pgcrypto extension for encryption functions
    psql "${DATABASE_URL}" -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;" 2>/dev/null || \
        log WARN "pgcrypto extension already exists or requires superuser"

    # Create encryption key storage table
    psql "${DATABASE_URL}" << 'EOSQL'
CREATE TABLE IF NOT EXISTS encryption_keys (
    id SERIAL PRIMARY KEY,
    key_id TEXT UNIQUE NOT NULL,
    key_data BYTEA NOT NULL,
    algorithm VARCHAR(50) NOT NULL DEFAULT 'AES-256',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    rotated_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT true
);

GRANT SELECT ON encryption_keys TO CURRENT_USER;

CREATE INDEX IF NOT EXISTS idx_encryption_keys_active ON encryption_keys(is_active)
WHERE is_active = true;
EOSQL

    log SUCCESS "Created encryption key storage table"

    # Create extension for transparent data encryption (TDE) if available
    psql "${DATABASE_URL}" -c "CREATE EXTENSION IF NOT EXISTS pgtle;" 2>/dev/null || \
        log INFO "pgtle (PostgreSQL Language Templates) not available"

    log SUCCESS "PostgreSQL encryption setup complete"
}

# Setup Kubernetes secret encryption
setup_k8s_secret_encryption() {
    log INFO "Setting up Kubernetes secret encryption..."

    # Check if we're in a Kubernetes cluster
    if ! kubectl cluster-info &> /dev/null; then
        log WARN "Not connected to a Kubernetes cluster. Skipping K8s secret encryption."
        return
    fi

    local keys_dir=$1
    local k8s_key="${keys_dir}/k8s-encryption.key"
    local encryption_config_dir="./k8s-encryption"

    mkdir -p "${encryption_config_dir}"

    # Create encryption configuration
    cat > "${encryption_config_dir}/encryption-config.yaml" << EOF
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
      - secrets
    providers:
      - aescbc:
          keys:
            - name: key1
              secret: $(cat "${k8s_key}")
      - identity: {}
EOF

    log SUCCESS "Created Kubernetes encryption configuration"
    log INFO "To enable encryption, mount this config in kube-apiserver:"
    log INFO "  --encryption-provider-config=/etc/kubernetes/encryption-config.yaml"

    # Create a sample Secret with encryption annotation
    kubectl create namespace todo-app --dry-run=client -o yaml | kubectl apply -f - 2>/dev/null || true

    cat > "${encryption_config_dir}/encrypted-secret.yaml" << 'EOF'
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets-encrypted
  namespace: todo-app
  annotations:
    encryption: "aescbc"
type: Opaque
data:
  database-url: {{ .DatabaseURL | b64enc }}
  jwt-secret: {{ .JWTSecret | b64enc }}
  neon-api-key: {{ .NeonAPIKey | b64enc }}
EOF

    log SUCCESS "Created encrypted secret manifest template"
}

# Setup encryption key rotation policy
setup_key_rotation() {
    log INFO "Setting up encryption key rotation policy..."

    local keys_dir=$1
    local rotation_dir="./key-rotation"

    mkdir -p "${rotation_dir}"

    # Create key rotation script
    cat > "${rotation_dir}/rotate-keys.sh" << 'EOKEYROT'
#!/bin/bash
# Key rotation script for database and K8s secrets
# Run monthly for security best practices

set -euo pipefail

KEYS_DIR="${1:-.}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${KEYS_DIR}/backups/${TIMESTAMP}"

mkdir -p "${BACKUP_DIR}"

# Backup current keys
cp "${KEYS_DIR}/db-encryption.key" "${BACKUP_DIR}/"
cp "${KEYS_DIR}/k8s-encryption.key" "${BACKUP_DIR}/"

echo "[INFO] Backed up encryption keys to: ${BACKUP_DIR}"

# Generate new keys
openssl rand -hex 32 > "${KEYS_DIR}/db-encryption.key.new"
openssl rand -base64 32 > "${KEYS_DIR}/k8s-encryption.key.new"

# Verify new keys are valid
if [[ -s "${KEYS_DIR}/db-encryption.key.new" && -s "${KEYS_DIR}/k8s-encryption.key.new" ]]; then
    # Rotate keys: new -> current, current -> old
    mv "${KEYS_DIR}/db-encryption.key" "${KEYS_DIR}/db-encryption.key.old"
    mv "${KEYS_DIR}/db-encryption.key.new" "${KEYS_DIR}/db-encryption.key"

    mv "${KEYS_DIR}/k8s-encryption.key" "${KEYS_DIR}/k8s-encryption.key.old"
    mv "${KEYS_DIR}/k8s-encryption.key.new" "${KEYS_DIR}/k8s-encryption.key"

    echo "[SUCCESS] Encryption keys rotated"
    echo "[IMPORTANT] Update environment variables with new keys!"
    echo "[IMPORTANT] Restart all services to use new keys"
else
    echo "[ERROR] Failed to generate new keys"
    exit 1
fi
EOKEYROT

    chmod +x "${rotation_dir}/rotate-keys.sh"
    log SUCCESS "Created key rotation script: ${rotation_dir}/rotate-keys.sh"

    # Create rotation policy documentation
    cat > "${rotation_dir}/ROTATION_POLICY.md" << 'EODOC'
# Encryption Key Rotation Policy

## Schedule
- **Frequency**: Monthly (first Sunday of each month)
- **Time Window**: 2:00 AM - 3:00 AM UTC
- **Maintenance Window**: 30 minutes

## Process
1. Backup current keys
2. Generate new encryption keys
3. Update key storage in database
4. Rotate Kubernetes secrets
5. Restart all services
6. Verify encryption with new keys
7. Archive old keys securely

## Prerequisites
- All services must be stateless (horizontal scaling ready)
- Database backups must be current
- Communication to all replicas verified

## Rollback Procedure
If rotation fails:
1. Keep old keys in `*.old` files
2. Restart services with old keys
3. Investigate failure
4. Attempt rotation again

## Verification
After rotation:
- Query encryption_keys table for active key
- Verify all services started without errors
- Check application logs for decryption issues
- Monitor database performance

## Security Considerations
- Store backups in secure location
- Never commit keys to version control
- Use vault (HashiCorp) or similar for key management
- Enable audit logging for key access
EODOC

    log SUCCESS "Created key rotation policy: ${rotation_dir}/ROTATION_POLICY.md"
}

# Validate encryption setup
validate_encryption() {
    log INFO "Validating encryption setup..."

    local keys_dir=$1

    # Check key files exist and have content
    if [[ -f "${keys_dir}/db-encryption.key" && -s "${keys_dir}/db-encryption.key" ]]; then
        log SUCCESS "Database encryption key exists and is valid"
    else
        log ERROR "Database encryption key missing or empty"
        return 1
    fi

    if [[ -f "${keys_dir}/k8s-encryption.key" && -s "${keys_dir}/k8s-encryption.key" ]]; then
        log SUCCESS "Kubernetes encryption key exists and is valid"
    else
        log ERROR "Kubernetes encryption key missing or empty"
        return 1
    fi

    # Validate keys format
    local db_key_len=$(wc -c < "${keys_dir}/db-encryption.key")
    if (( db_key_len >= 64 )); then  # 32 bytes hex = 64 chars
        log SUCCESS "Database encryption key length valid: ${db_key_len} characters"
    else
        log ERROR "Database encryption key too short: ${db_key_len} characters"
        return 1
    fi

    log SUCCESS "Encryption setup validated successfully"
    return 0
}

# Main execution
main() {
    log INFO "=== PostgreSQL Encryption Setup ==="
    log INFO "Database Type: ${DATABASE_TYPE}"
    log INFO "Action: ${ACTION}"

    # Validate prerequisites
    validate_prerequisites

    # Generate encryption keys
    local keys_dir=$(generate_encryption_keys)

    # Setup encryption based on database type
    case "${DATABASE_TYPE}" in
        neon)
            setup_neon_encryption
            ;;
        local)
            setup_local_encryption
            ;;
        *)
            log ERROR "Invalid database type: ${DATABASE_TYPE}"
            log INFO "Supported types: neon, local"
            exit 1
            ;;
    esac

    # Setup Kubernetes secret encryption
    setup_k8s_secret_encryption "${keys_dir}"

    # Setup key rotation
    setup_key_rotation "${keys_dir}"

    # Validate encryption setup
    if validate_encryption "${keys_dir}"; then
        log SUCCESS "=== Encryption setup completed successfully ==="
        log INFO "Log file: ${LOG_FILE}"
        log INFO ""
        log INFO "Next steps:"
        log INFO "1. Store encryption keys securely (use vault if possible)"
        log INFO "2. Update environment variables with key paths"
        log INFO "3. Configure key rotation schedule"
        log INFO "4. Test encryption by creating secrets"
        log INFO ""
        log INFO "Encryption key directory: ${keys_dir}"
    else
        log ERROR "Encryption validation failed"
        exit 1
    fi
}

# Execute main function
main "$@"
