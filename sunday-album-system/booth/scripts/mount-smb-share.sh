#!/usr/bin/env bash
# Mount the Sunday Album SMB share on a booth Mac.
# Run once to store credentials and add the mount helper as a Login Item.
#
# Usage:
#   ./booth/scripts/mount-smb-share.sh
#
# This script:
#   1. Stores SMB credentials in the macOS Keychain.
#   2. Writes a small helper script that mounts the share on demand.
#   3. Adds that helper as a Login Item so the share mounts automatically.
#
# The share is mounted under the user's home directory so no sudo is required
# and no root-owned /Volumes directory issues occur. Update the booth's
# ~/.sunday_album/config.json to point active_party_share_root here.

set -e

NAS_HOST="${SUNDAY_ALBUM_NAS_HOST:-gringotts.tail006229.ts.net}"
SHARE_NAME="${SUNDAY_ALBUM_SHARE_NAME:-sunday_album}"
MOUNT_POINT="${HOME}/${SHARE_NAME}"
KEYCHAIN_SERVICE="Sunday Album SMB"
CONFIG_DIR="${HOME}/.sunday_album"
MOUNT_HELPER="${CONFIG_DIR}/mount-sunday-album.sh"

read -rp "SMB username for ${NAS_HOST}: " SMB_USER
read -rsp "SMB password for ${NAS_HOST}: " SMB_PASS
echo

echo "Storing credentials in Keychain..."
security add-generic-password \
  -a "${SMB_USER}" \
  -s "${KEYCHAIN_SERVICE}" \
  -w "${SMB_PASS}" \
  -U \
  2>/dev/null || true

mkdir -p "${CONFIG_DIR}"

cat > "${MOUNT_HELPER}" <<EOF
#!/usr/bin/env bash
# Auto-mount helper for Sunday Album SMB share.
set -e

NAS_HOST="${NAS_HOST}"
SHARE_NAME="${SHARE_NAME}"
MOUNT_POINT="${MOUNT_POINT}"
KEYCHAIN_SERVICE="${KEYCHAIN_SERVICE}"
SMB_USER="${SMB_USER}"

if mount | grep -q "\${MOUNT_POINT}"; then
  echo "Already mounted: \${MOUNT_POINT}"
  exit 0
fi

mkdir -p "\${MOUNT_POINT}"

SMB_PASS=\$(security find-generic-password -a "\${SMB_USER}" -s "\${KEYCHAIN_SERVICE}" -w 2>/dev/null)
if [ -z "\${SMB_PASS}" ]; then
  echo "Could not retrieve SMB password from Keychain."
  exit 1
fi

mount_smbfs "//\${SMB_USER}:\${SMB_PASS}@\${NAS_HOST}/\${SHARE_NAME}" "\${MOUNT_POINT}"
echo "Mounted \${MOUNT_POINT}"
EOF

chmod +x "${MOUNT_HELPER}"

echo "Mounting now..."
"${MOUNT_HELPER}"

echo "Adding mount helper to Login Items..."
osascript - <<APPLESCRIPT
tell application "System Events"
    make login item at end with properties {path:"${MOUNT_HELPER}", hidden:true}
end tell
APPLESCRIPT

echo ""
echo "Done. The share is mounted at ${MOUNT_POINT} and will auto-mount at login."
echo "Manual remount: ${MOUNT_HELPER}"
echo ""
echo "Next steps:"
echo "  1. Ensure ~/.sunday_album/config.json sets:"
echo "       active_party_share_root = \"${MOUNT_POINT}/booth\""
echo "  2. Restart Capture One so the background script loads."
