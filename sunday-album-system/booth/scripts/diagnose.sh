#!/usr/bin/env bash
#
# Sunday Album Booth Mac Diagnostic Script
#
# Run this on the booth Mac to check the health of all local components.
# This script is read-only: it does not change any configuration or state.
#
# Usage:
#   ./booth/scripts/diagnose.sh
#   ./booth/scripts/diagnose.sh --json
#   ./booth/scripts/diagnose.sh --verdict-only

set -euo pipefail

JSON_OUTPUT=false
VERDICT_ONLY=false
for arg in "$@"; do
  case "$arg" in
    --json) JSON_OUTPUT=true ;;
    --verdict-only) VERDICT_ONLY=true ;;
  esac
done

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CONFIG_DIR="${HOME}/.sunday_album"
CONFIG_FILE="${CONFIG_DIR}/config.json"
WATCHER_CONFIG="${CONFIG_DIR}/watcher-config.json"
WATCHER_LOG="${CONFIG_DIR}/watcher.log"
MOUNT_POINT="${HOME}/sunday_album"
SCRIPT_DIR="${HOME}/Library/Scripts/Capture One Scripts"

ERRORS=0
WARNINGS=0

# Helper functions
info() {
  if [ "$JSON_OUTPUT" = false ]; then
    echo "[INFO] $1"
  fi
}

warn() {
  if [ "$JSON_OUTPUT" = false ]; then
    echo "[WARN] $1"
  fi
  ((WARNINGS++)) || true
}

error() {
  if [ "$JSON_OUTPUT" = false ]; then
    echo "[ERROR] $1"
  fi
  ((ERRORS++)) || true
}

section() {
  if [ "$JSON_OUTPUT" = false ]; then
    echo ""
    echo "=== $1 ==="
  fi
}

# Collect results for JSON output
declare -a RESULTS
collect() {
  local status="$1"
  local description="$2"
  local detail="${3:-}"
  if [ "$JSON_OUTPUT" = true ]; then
    RESULTS+=("{\"status\":\"$status\",\"description\":\"$description\",\"detail\":\"$detail\"}")
  fi
}

# --- Operator verdict -------------------------------------------------------
# A quick, read-only pre-pass so the first thing on screen is what to do next,
# not a wall of checks. Ordered by what actually breaks an event.
VERDICT_PROBLEM=""
VERDICT_ACTION=""

compute_verdict() {
  if ! mount | grep -q "$MOUNT_POINT"; then
    VERDICT_PROBLEM="The Mac has lost its connection to the photo drive."
    VERDICT_ACTION="Reconnect the drive, then run this check again."
    return
  fi

  if ! pgrep -f "Sunday Album Photo Watcher" >/dev/null 2>&1; then
    VERDICT_PROBLEM="The photo watcher is closed, so new photos are not being filed."
    VERDICT_ACTION="Open Sunday Album Photo Watcher and click Start Watcher."
    return
  fi

  local staging=""
  if [ -f "$WATCHER_CONFIG" ] && command -v jq >/dev/null 2>&1; then
    staging=$(jq -r '.staging // empty' "$WATCHER_CONFIG" 2>/dev/null || true)
  fi
  if [ -n "$staging" ] && [ ! -d "$staging" ]; then
    VERDICT_PROBLEM="Capture One is saving photos to a folder the watcher cannot see."
    VERDICT_ACTION="In the watcher window, point it at the folder Capture One exports to."
    return
  fi

  if ! curl -s --max-time 5 "http://sunday-album-app.tail006229.ts.net/health?booth_id=booth-1" >/dev/null 2>&1; then
    VERDICT_PROBLEM="The iPad app server is offline, so sessions and QR codes will not work."
    VERDICT_ACTION="Ask the on-call tech to restart the app server."
    return
  fi

  if [ ! -f "$SCRIPT_DIR/Auto-Tag Party.scpt" ]; then
    VERDICT_PROBLEM="Capture One's auto-label step is missing, so photos will not get a party label."
    VERDICT_ACTION="Ask the on-call tech to reinstall the Capture One scripts."
    return
  fi

  VERDICT_PROBLEM="Nothing obvious is wrong."
  VERDICT_ACTION="If photos are still missing, check that a session is started on the iPad."
}

print_verdict() {
  echo "=============================================="
  echo "WHAT TO DO NEXT"
  echo "  Problem: $VERDICT_PROBLEM"
  echo "  Action:  $VERDICT_ACTION"
  echo "=============================================="
}

compute_verdict

if [ "$VERDICT_ONLY" = true ]; then
  print_verdict
  exit 0
fi

if [ "$JSON_OUTPUT" = false ]; then
  print_verdict
  echo ""
fi

section "System"
info "User: $(whoami)"
info "Hostname: $(hostname)"
info "macOS version: $(sw_vers -productVersion)"
collect "info" "user" "$(whoami)"
collect "info" "hostname" "$(hostname)"
collect "info" "macos_version" "$(sw_vers -productVersion)"

section "Tailscale"
if command -v tailscale >/dev/null 2>&1; then
  info "Tailscale is installed"
  collect "ok" "tailscale_installed" "true"
  if tailscale status >/dev/null 2>&1; then
    info "Tailscale is running"
    collect "ok" "tailscale_running" "true"
  else
    error "Tailscale is not running"
    collect "error" "tailscale_running" "false"
  fi
else
  error "Tailscale is not installed"
  collect "error" "tailscale_installed" "false"
fi

section "Network connectivity"
for host in gringotts.tail006229.ts.net sunday-album-app.tail006229.ts.net sundayalbum-db.tail006229.ts.net; do
  if ping -c 1 -t 2 "$host" >/dev/null 2>&1; then
    info "Reachable: $host"
    collect "ok" "reachability_$host" "true"
  else
    error "Unreachable: $host"
    collect "error" "reachability_$host" "false"
  fi
done

section "SMB mount"
if mount | grep -q "$MOUNT_POINT"; then
  info "SMB share is mounted at $MOUNT_POINT"
  collect "ok" "smb_mounted" "$MOUNT_POINT"
  MOUNT_INFO=$(mount | grep "$MOUNT_POINT" | head -1)
  info "Mount details: $MOUNT_INFO"
else
  error "SMB share is NOT mounted at $MOUNT_POINT"
  collect "error" "smb_mounted" "false"
fi

if [ -d "$MOUNT_POINT" ]; then
  info "Mount point exists"
  collect "ok" "mount_point_exists" "true"
  if touch "$MOUNT_POINT/test_write_$(date +%s).txt" 2>/dev/null; then
    info "Mount point is writable"
    collect "ok" "mount_writable" "true"
    rm -f "$MOUNT_POINT"/test_write_*.txt
  else
    error "Mount point is NOT writable"
    collect "error" "mount_writable" "false"
  fi
  if [ -d "$MOUNT_POINT/booth" ]; then
    info "booth/ folder visible on share"
    collect "ok" "booth_folder_visible" "true"
  else
    warn "booth/ folder not visible on share"
    collect "warning" "booth_folder_visible" "false"
  fi
  if [ -d "$MOUNT_POINT/parties" ]; then
    info "parties/ folder visible on share"
    collect "ok" "parties_folder_visible" "true"
  else
    warn "parties/ folder not visible on share"
    collect "warning" "parties_folder_visible" "false"
  fi
else
  error "Mount point does not exist"
  collect "error" "mount_point_exists" "false"
fi

section "Booth config"
if [ -f "$CONFIG_FILE" ]; then
  info "config.json exists"
  collect "ok" "config_exists" "true"
  if command -v jq >/dev/null 2>&1; then
    BOOTH_ID=$(jq -r '.booth_id // "missing"' "$CONFIG_FILE" 2>/dev/null || echo "invalid")
    SHARE_ROOT=$(jq -r '.active_party_share_root // "missing"' "$CONFIG_FILE" 2>/dev/null || echo "invalid")
    info "booth_id: $BOOTH_ID"
    info "active_party_share_root: $SHARE_ROOT"
    collect "info" "booth_id" "$BOOTH_ID"
    collect "info" "active_party_share_root" "$SHARE_ROOT"
  else
    warn "jq not installed; cannot parse config.json"
    collect "warning" "jq_installed" "false"
  fi
else
  error "config.json missing at $CONFIG_FILE"
  collect "error" "config_exists" "false"
fi

section "Active party file"
ACTIVE_PARTY_FILE="$MOUNT_POINT/booth/booth-1/active_party.txt"
if [ -f "$ACTIVE_PARTY_FILE" ]; then
  ACTIVE_PARTY=$(sed 's/^[[:space:]]*//;s/[[:space:]]*$//' "$ACTIVE_PARTY_FILE" | grep -v '^$' | head -n 1 || true)
  info "Active party: $ACTIVE_PARTY"
  collect "info" "active_party" "$ACTIVE_PARTY"
else
  warn "active_party.txt not found at $ACTIVE_PARTY_FILE"
  collect "warning" "active_party_file" "missing"
fi

section "Capture One scripts"
if [ -d "$SCRIPT_DIR" ]; then
  info "Capture One Scripts folder exists"
  collect "ok" "capture_one_scripts_folder" "true"
  for script in "Auto-Tag Party.scpt" "Export Unexported.scpt"; do
    if [ -f "$SCRIPT_DIR/$script" ]; then
      info "Found script: $script"
      collect "ok" "script_${script// /_}" "true"
    else
      error "Missing script: $script"
      collect "error" "script_${script// /_}" "false"
    fi
  done
else
  error "Capture One Scripts folder missing at $SCRIPT_DIR"
  collect "error" "capture_one_scripts_folder" "false"
fi

section "Watcher app"
WATCHER_PID=$(pgrep -f "Sunday Album Photo Watcher" || true)
if [ -n "$WATCHER_PID" ]; then
  info "Watcher app is running (PID $WATCHER_PID)"
  collect "ok" "watcher_running" "$WATCHER_PID"
else
  error "Watcher app is NOT running"
  collect "error" "watcher_running" "false"
fi

if [ -f "$WATCHER_CONFIG" ]; then
  info "watcher-config.json exists"
  collect "ok" "watcher_config_exists" "true"
  if command -v jq >/dev/null 2>&1; then
    STAGING=$(jq -r '.staging // "missing"' "$WATCHER_CONFIG")
    info "Watcher staging folder: $STAGING"
    collect "info" "watcher_staging" "$STAGING"
    if [ -d "$STAGING" ]; then
      info "Watcher staging folder exists"
      collect "ok" "watcher_staging_exists" "true"
    else
      error "Watcher staging folder does NOT exist: $STAGING"
      collect "error" "watcher_staging_exists" "false"
    fi
  fi
else
  warn "watcher-config.json not found"
  collect "warning" "watcher_config_exists" "false"
fi

if [ -f "$WATCHER_LOG" ]; then
  info "Recent watcher log entries:"
  tail -n 10 "$WATCHER_LOG" | while read -r line; do
    info "  $line"
  done
  collect "info" "watcher_log_lines" "$(wc -l < "$WATCHER_LOG")"
else
  warn "watcher.log not found"
  collect "warning" "watcher_log_exists" "false"
fi

section "API health"
if curl -s --max-time 5 "http://sunday-album-app.tail006229.ts.net/health?booth_id=booth-1" >/dev/null 2>&1; then
  info "API is reachable"
  collect "ok" "api_reachable" "true"
else
  error "API is NOT reachable"
  collect "error" "api_reachable" "false"
fi

section "Party folders on NAS"
if [ -d "$MOUNT_POINT/parties" ]; then
  PARTY_COUNT=$(find "$MOUNT_POINT/parties" -maxdepth 1 -type d | wc -l | tr -d ' ')
  info "Party folders found: $((PARTY_COUNT - 1))"
  collect "info" "party_folder_count" "$((PARTY_COUNT - 1))"
else
  warn "Cannot check party folders (parties/ not visible)"
  collect "warning" "party_folder_count" "unknown"
fi

section "Summary"
if [ "$JSON_OUTPUT" = false ]; then
  echo ""
  echo "Errors: $ERRORS"
  echo "Warnings: $WARNINGS"
  if [ "$ERRORS" -eq 0 ] && [ "$WARNINGS" -eq 0 ]; then
    echo "Status: OK"
  elif [ "$ERRORS" -eq 0 ]; then
    echo "Status: WARNINGS ONLY"
  else
    echo "Status: NEEDS ATTENTION"
  fi
  echo ""
  print_verdict
else
  # Output JSON
  echo "{"
  echo "  \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\","
  echo "  \"hostname\": \"$(hostname)\","
  echo "  \"errors\": $ERRORS,"
  echo "  \"warnings\": $WARNINGS,"
  echo "  \"verdict\": {"
  echo "    \"problem\": \"$VERDICT_PROBLEM\","
  echo "    \"action\": \"$VERDICT_ACTION\""
  echo "  },"
  echo "  \"checks\": ["
  for i in "${!RESULTS[@]}"; do
    if [ "$i" -lt "$((${#RESULTS[@]} - 1))" ]; then
      echo "    ${RESULTS[$i]},"
    else
      echo "    ${RESULTS[$i]}"
    fi
  done
  echo "  ]"
  echo "}"
fi

exit "$ERRORS"
