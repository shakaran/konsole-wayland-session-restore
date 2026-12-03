#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
SYSTEMD_USER_DIR="${HOME}/.config/systemd/user"
APPS_DIR="${HOME}/.local/share/applications"

systemctl --user disable --now konsole-session-save.timer konsole-session-restore.service 2>/dev/null || true

rm -f "${SYSTEMD_USER_DIR}/konsole-session-save.service" \
      "${SYSTEMD_USER_DIR}/konsole-session-save.timer" \
      "${SYSTEMD_USER_DIR}/konsole-session-restore.service" \
      "${APPS_DIR}/konsole-session-restore.desktop" \
      "${BIN_DIR}/konsole-save" \
      "${BIN_DIR}/konsole-load" \
      "${BIN_DIR}/konsole-tab-init" \
      "${BIN_DIR}/konsole-session-picker"

systemctl --user daemon-reload

echo "Uninstalled konsole-wayland-session-restore."
echo "Note: ~/.local/state/konsole-session.json and ~/.local/state/konsole-scrollback/ were preserved."
