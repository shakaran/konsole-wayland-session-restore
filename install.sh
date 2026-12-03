#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SYSTEMD_USER_DIR="${HOME}/.config/systemd/user"

mkdir -p "$BIN_DIR" "$SYSTEMD_USER_DIR"

install -m 755 "${SCRIPT_DIR}/konsole-save" "${BIN_DIR}/konsole-save"
install -m 755 "${SCRIPT_DIR}/konsole-load" "${BIN_DIR}/konsole-load"

install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-save.service" "${SYSTEMD_USER_DIR}/konsole-session-save.service"
install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-save.timer" "${SYSTEMD_USER_DIR}/konsole-session-save.timer"
install -m 644 "${SCRIPT_DIR}/systemd/konsole-session-restore.service" "${SYSTEMD_USER_DIR}/konsole-session-restore.service"

systemctl --user daemon-reload
systemctl --user enable --now konsole-session-save.timer konsole-session-restore.service

echo "Installed konsole-wayland-session-restore successfully."
