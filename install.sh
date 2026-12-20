#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SYSTEMD_USER_DIR="${HOME}/.config/systemd/user"
APPS_DIR="${HOME}/.local/share/applications"

EXCLUDE_PLASMA=0
for arg in "$@"; do
  case "$arg" in
    --exclude-plasma) EXCLUDE_PLASMA=1 ;;
  esac
done

mkdir -p "$BIN_DIR" "$SYSTEMD_USER_DIR" "$APPS_DIR"

install -m 755 "${SCRIPT_DIR}/konsole-save" "${BIN_DIR}/konsole-save"
install -m 755 "${SCRIPT_DIR}/konsole-load" "${BIN_DIR}/konsole-load"
install -m 755 "${SCRIPT_DIR}/konsole-tab-init" "${BIN_DIR}/konsole-tab-init"
install -m 755 "${SCRIPT_DIR}/konsole-session-picker" "${BIN_DIR}/konsole-session-picker"

install -m 644 "${SCRIPT_DIR}/konsole-session-restore.desktop" "${APPS_DIR}/konsole-session-restore.desktop"

install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-save.service" "${SYSTEMD_USER_DIR}/konsole-session-save.service"
install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-save.timer" "${SYSTEMD_USER_DIR}/konsole-session-save.timer"
install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-restore.service" "${SYSTEMD_USER_DIR}/konsole-session-restore.service"

if command -v kwriteconfig6 >/dev/null 2>&1; then
  kwriteconfig6 --file konsolerc --group KonsoleWindow --key UseSingleInstance true
  if [ "$EXCLUDE_PLASMA" -eq 1 ]; then
    kwriteconfig6 --file ksmserverrc --group General --key excludeApps org.kde.konsole.desktop
  fi
fi

systemctl --user daemon-reload
systemctl --user enable --now konsole-session-save.timer konsole-session-restore.service

echo "Installed konsole-wayland-session-restore successfully."
