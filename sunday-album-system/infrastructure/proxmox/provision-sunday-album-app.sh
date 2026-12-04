#!/usr/bin/env bash
#
# Provision CT 106 as sunday-album-app on Proxmox.
# Run this script as root on the Proxmox host.
#
# Prerequisites:
#   1. CT 105 sundayalbum-db is provisioned and on Tailscale.
#   2. Synology share gringotts.tail006229.ts.net/sunday_album exists.
#   3. File /root/.smbcredentials-sunday-album exists with:
#        username=<synology_user>
#        password=<synology_password>
#      Create it before running:
#        install -m 600 /dev/null /root/.smbcredentials-sunday-album
#        printf "username=\\npassword=\\n" > /root/.smbcredentials-sunday-album
#        # edit with your credentials
#

set -euo pipefail

CTID="106"
HOSTNAME="sunday-album-app"
BRIDGE="vmbr0"
STORAGE="virtualization_storage"
TEMPLATE_STORAGE="local"
TEMPLATE="ubuntu-24.04-standard_24.04-2_amd64.tar.zst"
RAM="2048"
CORES="2"
DISK="16"
CREDENTIALS_FILE="/root/.smbcredentials-sunday-album"
# SMB connection to the Synology NAS. Use the LAN IP because the Proxmox host is not
# on Tailscale and cannot resolve MagicDNS names. Update this if the NAS LAN IP changes.
SMB_HOST="192.168.0.234"
SMB_SHARE="sunday_album"
HOST_MOUNT="/mnt/sunday_album"
CT_MOUNT="/Volumes/sunday_album"

# Load app env for deployment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="${SCRIPT_DIR}/../env"
if [ -f "${ENV_DIR}/sunday-album-app.env" ]; then
  set -a
  # shellcheck source=../env/sunday-album-app.env
  source "${ENV_DIR}/sunday-album-app.env"
  set +a
fi

if [ -z "${DATABASE_URL:-}" ]; then
  echo "ERROR: DATABASE_URL is not set. Create ${ENV_DIR}/sunday-album-app.env or export it."
  exit 1
fi

if [ ! -f "${CREDENTIALS_FILE}" ]; then
  echo "ERROR: SMB credentials file not found: ${CREDENTIALS_FILE}"
  echo "Create it with:"
  echo "  install -m 600 /dev/null ${CREDENTIALS_FILE}"
  echo "  printf \"username=\\\\npassword=\\\\n\" > ${CREDENTIALS_FILE}"
  echo "Then edit it with your Synology credentials and re-run this script."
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

echo "Installing Docker on CT ${CTID}..."
pct exec "${CTID}" -- bash -c "apt-get update && apt-get install -y ca-certificates curl gnupg lsb-release"
pct exec "${CTID}" -- bash -c "install -m 0755 -d /etc/apt/keyrings && curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --batch --yes --no-tty --dearmor -o /etc/apt/keyrings/docker.gpg"
pct exec "${CTID}" -- bash -c ". /etc/os-release && echo \"deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \${VERSION_CODENAME} stable\" > /etc/apt/sources.list.d/docker.list"
pct exec "${CTID}" -- bash -c "apt-get update && apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin"
pct exec "${CTID}" -- systemctl enable docker
pct exec "${CTID}" -- systemctl start docker

echo "Installing Tailscale on CT ${CTID}..."
pct exec "${CTID}" -- bash -c "curl -fsSL https://tailscale.com/install.sh | sh"
pct exec "${CTID}" -- systemctl enable tailscaled
pct exec "${CTID}" -- systemctl start tailscaled

echo ""
echo "=== Authenticate Tailscale on CT ${CTID} ==="
echo "Run: pct exec ${CTID} -- tailscale up"
echo ""

echo "Mounting Synology SMB share on Proxmox host..."
apt-get install -y cifs-utils || true
mkdir -p "${HOST_MOUNT}"
if ! grep -q "${HOST_MOUNT}" /etc/fstab; then
  echo "//${SMB_HOST}/${SMB_SHARE} ${HOST_MOUNT} cifs credentials=${CREDENTIALS_FILE},iocharset=utf8,vers=3.0,uid=0,gid=0,file_mode=0777,dir_mode=0777,_netdev,x-systemd.automount 0 0" >> /etc/fstab
fi
mount "${HOST_MOUNT}" 2>/dev/null || mount -a

echo "Adding bind mount to CT ${CTID}..."
if ! grep -q "mp0:" /etc/pve/lxc/${CTID}.conf; then
  echo "mp0: ${HOST_MOUNT},mp=${CT_MOUNT}" >> /etc/pve/lxc/${CTID}.conf
fi
pct reboot "${CTID}"
sleep 10

echo "Creating booth directory inside CT ${CTID}..."
pct exec "${CTID}" -- mkdir -p "${CT_MOUNT}/booth"

echo ""
echo "=== CT ${CTID} provisioning complete ==="
echo "Next: deploy the API with the deploy/deploy-sunday-album-app.sh script."
pct status "${CTID}"
