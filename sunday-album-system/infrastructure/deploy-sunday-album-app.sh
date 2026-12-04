#!/usr/bin/env bash
#
# Deploy the Sunday Album API to CT 106.
# Run this script as root on the Proxmox host after provisioning.
#
# Assumes:
#   - CT 106 (sunday-album-app) exists and is running
#   - /Volumes/sunday_album is bind-mounted inside CT 106
#   - sunday-album-app.env exists next to this script with DATABASE_URL, BOOTH_ID, EVENT_SLUG, ACTIVE_PARTY_SHARE_ROOT, ALBUM_PHOTO_ROOT
#     and optionally DSM_BASE_URL, DSM_USER, DSM_PASSWORD, DSM_VERIFY_SSL, DSM_ALBUM_ROOT, PUBLIC_ALBUM_HOST, SHARE_LINK_EXPIRE_DAYS
#   - The Sunday Album API source is at /home/automation/sunday-album-api on the Proxmox host
#

set -euo pipefail

CTID="106"
APP_DIR="/opt/sunday-album-api"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOST_SRC_DIR="/home/automation/sunday-album-api"

if [ ! -f "${SCRIPT_DIR}/sunday-album-app.env" ]; then
  echo "ERROR: ${SCRIPT_DIR}/sunday-album-app.env not found."
  echo "Create it with the API environment variables."
  exit 1
fi

set -a
# shellcheck source=sunday-album-app.env
source "${SCRIPT_DIR}/sunday-album-app.env"
set +a

if [ -z "${DATABASE_URL:-}" ]; then
  echo "ERROR: DATABASE_URL must be set in sunday-album-app.env"
  exit 1
fi

if [ ! -d "${HOST_SRC_DIR}" ]; then
  echo "ERROR: API source directory not found: ${HOST_SRC_DIR}"
  echo "Copy the api folder from the projects repo to this host before deploying."
  exit 1
fi

echo "Deploying Sunday Album API to CT ${CTID}..."

pct exec "${CTID}" -- bash -c "mkdir -p ${APP_DIR}"
pct exec "${CTID}" -- bash -c "rm -rf ${APP_DIR}/*"

# Copy project files into the CT via tarball
tar -czf /tmp/sunday-album-api.tar.gz -C "${HOST_SRC_DIR}" .
pct push "${CTID}" /tmp/sunday-album-api.tar.gz "${APP_DIR}/sunday-album-api.tar.gz"
pct exec "${CTID}" -- bash -c "cd ${APP_DIR} && tar -xzf sunday-album-api.tar.gz && rm sunday-album-api.tar.gz"
rm -f /tmp/sunday-album-api.tar.gz

# Write env file on host, then push into CT
ENV_TMP="/tmp/sunday-album-api.env"
cat > "${ENV_TMP}" <<EOF
DATABASE_URL=${DATABASE_URL}
BOOTH_ID=${BOOTH_ID}
EVENT_SLUG=${EVENT_SLUG}
ACTIVE_PARTY_SHARE_ROOT=${ACTIVE_PARTY_SHARE_ROOT}
ALBUM_PHOTO_ROOT=${ALBUM_PHOTO_ROOT}
DSM_BASE_URL=${DSM_BASE_URL:-}
DSM_USER=${DSM_USER:-}
DSM_PASSWORD=${DSM_PASSWORD:-}
DSM_VERIFY_SSL=${DSM_VERIFY_SSL:-true}
DSM_ALBUM_ROOT=${DSM_ALBUM_ROOT:-/sunday_album/parties}
PUBLIC_ALBUM_HOST=${PUBLIC_ALBUM_HOST:-}
SHARE_LINK_EXPIRE_DAYS=${SHARE_LINK_EXPIRE_DAYS:-30}
EOF
chmod 600 "${ENV_TMP}"
pct push "${CTID}" "${ENV_TMP}" "${APP_DIR}/.env"
pct exec "${CTID}" -- chmod 600 "${APP_DIR}/.env"
rm -f "${ENV_TMP}"

echo "Building and starting API container..."
pct exec "${CTID}" -- bash -c "cd ${APP_DIR} && docker compose down 2>/dev/null || true"
pct exec "${CTID}" -- bash -c "cd ${APP_DIR} && docker compose up -d --build"

echo ""
echo "=== Deployment complete ==="
echo "API should be available at http://sunday-album-app.tail006229.ts.net (port 80 -> container 8000)"
pct exec "${CTID}" -- bash -c "cd ${APP_DIR} && docker compose ps"
