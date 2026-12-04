#!/usr/bin/env bash
#
# One-time helper to create sunday-album-app.env from the example template.
# Run this on the Proxmox host in the same folder as deploy-sunday-album-app.sh.
#
# Usage:
#   chmod +x deploy-sunday-album-app-env-example.sh
#   DB_PASSWORD='...' DSM_PASSWORD='...' ./deploy-sunday-album-app-env-example.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="${SCRIPT_DIR}/../env"
EXAMPLE="${ENV_DIR}/sunday-album-app.env.example"
ENV_FILE="${ENV_DIR}/sunday-album-app.env"

if [ ! -f "${EXAMPLE}" ]; then
    echo "ERROR: ${EXAMPLE} not found."
    exit 1
fi

if [ -f "${ENV_FILE}" ]; then
    echo "WARNING: ${ENV_FILE} already exists. Rename or delete it first."
    exit 1
fi

if [ -z "${DB_PASSWORD:-}" ]; then
    echo "ERROR: DB_PASSWORD environment variable is required."
    exit 1
fi

if [ -z "${DSM_PASSWORD:-}" ]; then
    echo "ERROR: DSM_PASSWORD environment variable is required."
    exit 1
fi

sed \
    -e "s/<DB_PASSWORD>/${DB_PASSWORD}/g" \
    -e "s/<DSM_PASSWORD>/${DSM_PASSWORD}/g" \
    "${EXAMPLE}" > "${ENV_FILE}"

chmod 600 "${ENV_FILE}"

echo "Created ${ENV_FILE}"
echo "Review it, then run: ./deploy-sunday-album-app.sh"
