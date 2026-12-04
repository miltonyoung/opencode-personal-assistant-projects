#!/usr/bin/env bash
#
# Provision CT 105 as sundayalbum-db on Proxmox.
# Run this script as root on the Proxmox host.
#
# Before running:
#   1. Confirm vmbr0 is the correct LAN bridge.
#   2. Confirm the Ubuntu 24.04 template exists in local storage.
#   3. Source provision.env or set DB_PASSWORD manually.
#

set -euo pipefail

CTID="105"
HOSTNAME="sundayalbum-db"
BRIDGE="vmbr0"
STORAGE="virtualization_storage"          # adjust if needed
TEMPLATE_STORAGE="local"
TEMPLATE="ubuntu-24.04-standard_24.04-2_amd64.tar.zst"
RAM="2048"
CORES="2"
DISK="16"
GATEWAY="192.168.0.1"
DNS="192.168.0.1"

# Load password from provisioning env file
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="${SCRIPT_DIR}/../env"
if [ -f "${ENV_DIR}/provision.env" ]; then
  set -a
  # shellcheck source=../env/provision.env
  source "${ENV_DIR}/provision.env"
  set +a
fi

if [ -z "${DB_PASSWORD:-}" ]; then
  echo "ERROR: DB_PASSWORD is not set. Create infrastructure/env/provision.env or export DB_PASSWORD."
  exit 1
fi

if pct list | awk 'NR>1 {print $1}' | grep -q "^${CTID}$"; then
  echo "CT ${CTID} already exists. Skipping creation and continuing provisioning..."
  pct start "${CTID}" 2>/dev/null || true
else
  echo "Creating CT ${CTID} ${HOSTNAME}..."

  pct create "${CTID}" "${TEMPLATE_STORAGE}:vztmpl/${TEMPLATE}" \
    --hostname "${HOSTNAME}" \
    --cores "${CORES}" \
    --memory "${RAM}" \
    --rootfs "${STORAGE}:${DISK}" \
    --net0 "name=eth0,bridge=${BRIDGE},firewall=1,ip=dhcp" \
    --ostype ubuntu \
    --unprivileged 1 \
    --features nesting=1 \
    --start 1
fi

echo "Enabling TUN device for Tailscale in CT ${CTID}..."
pct set "${CTID}" --dev0 /dev/net/tun,mode=0666
pct reboot "${CTID}" 2>/dev/null || true
sleep 10

echo "Waiting for CT ${CTID} network..."
for i in {1..60}; do
  if pct exec "${CTID}" -- ip route | grep -q "default"; then
    echo "CT ${CTID} has default route."
    break
  fi
  sleep 2
done

echo "Updating packages and installing dependencies..."
pct exec "${CTID}" -- bash -c "apt-get update && apt-get install -y curl gnupg lsb-release apt-transport-https ca-certificates software-properties-common net-tools"

echo "Installing PostgreSQL 15..."
pct exec "${CTID}" -- bash -c "curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | gpg --batch --yes --no-tty --dearmor -o /usr/share/keyrings/postgresql.gpg"
pct exec "${CTID}" -- bash -c '. /etc/os-release && echo "deb [signed-by=/usr/share/keyrings/postgresql.gpg] http://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" > /etc/apt/sources.list.d/postgresql.list'
pct exec "${CTID}" -- bash -c "apt-get update && apt-get install -y postgresql-15 postgresql-client-15"

echo "Configuring PostgreSQL for Tailscale access..."
pct exec "${CTID}" -- bash -c "grep -q \"^listen_addresses = '\*'\" /etc/postgresql/15/main/postgresql.conf || sed -i \"s/#listen_addresses = 'localhost'/listen_addresses = '*'/\" /etc/postgresql/15/main/postgresql.conf"
pct exec "${CTID}" -- bash -c "grep -q 'sunday_album_app.*100.64.0.0/10' /etc/postgresql/15/main/pg_hba.conf || echo 'host    sunday_album    sunday_album_app    100.64.0.0/10    scram-sha-256' >> /etc/postgresql/15/main/pg_hba.conf"

echo "Creating database and user (idempotent)..."
pct exec "${CTID}" -- sudo -u postgres bash -c "psql -tc \"SELECT 1 FROM pg_database WHERE datname='sunday_album'\" | grep -q 1 || psql -c \"CREATE DATABASE sunday_album;\""
pct exec "${CTID}" -- sudo -u postgres bash -c "psql -tc \"SELECT 1 FROM pg_roles WHERE rolname='sunday_album_app'\" | grep -q 1 || psql -c \"CREATE USER sunday_album_app WITH PASSWORD '${DB_PASSWORD}';\""
pct exec "${CTID}" -- sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE sunday_album TO sunday_album_app;"

echo "Restarting PostgreSQL..."
pct exec "${CTID}" -- systemctl restart postgresql

echo "Installing Tailscale..."
pct exec "${CTID}" -- bash -c "curl -fsSL https://tailscale.com/install.sh | sh"
pct exec "${CTID}" -- systemctl enable tailscaled
pct exec "${CTID}" -- systemctl start tailscaled

echo ""
echo "=== Next step: authenticate Tailscale ==="
echo "Run the following command on the Proxmox host to print the auth URL:"
echo "  pct exec ${CTID} -- tailscale up"
echo ""
echo "=== Connection string ==="
echo "postgresql://sunday_album_app:${DB_PASSWORD}@sundayalbum-db.tail006229.ts.net:5432/sunday_album"
echo ""
echo "=== CT info ==="
pct status "${CTID}"
