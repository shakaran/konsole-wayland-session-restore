#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"
PKG_NAME="konsole-wayland-session-restore"
OUT_DIR="${ROOT_DIR}/dist"
STAGE_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "$STAGE_DIR"
}
trap cleanup EXIT

mkdir -p "$OUT_DIR"
mkdir -p "${STAGE_DIR}/DEBIAN" \
         "${STAGE_DIR}/usr/bin" \
         "${STAGE_DIR}/usr/lib/systemd/user" \
         "${STAGE_DIR}/usr/share/applications" \
         "${STAGE_DIR}/usr/share/doc/${PKG_NAME}"

install -m 755 "${ROOT_DIR}/konsole-save" "${STAGE_DIR}/usr/bin/konsole-save"
install -m 755 "${ROOT_DIR}/konsole-load" "${STAGE_DIR}/usr/bin/konsole-load"
install -m 755 "${ROOT_DIR}/konsole-tab-init" "${STAGE_DIR}/usr/bin/konsole-tab-init"
install -m 755 "${ROOT_DIR}/konsole-session-picker" "${STAGE_DIR}/usr/bin/konsole-session-picker"

install -m 644 "${ROOT_DIR}/konsole-session-restore.desktop" \
  "${STAGE_DIR}/usr/share/applications/konsole-session-restore.desktop"

install -m 644 "${ROOT_DIR}/systemd/konsole-session-save.service" \
  "${STAGE_DIR}/usr/lib/systemd/user/konsole-session-save.service"
install -m 644 "${ROOT_DIR}/systemd/konsole-session-save.timer" \
  "${STAGE_DIR}/usr/lib/systemd/user/konsole-session-save.timer"
install -m 644 "${ROOT_DIR}/systemd/konsole-session-restore.service" \
  "${STAGE_DIR}/usr/lib/systemd/user/konsole-session-restore.service"

sed -i 's|%h/.local/bin/|/usr/bin/|g' \
  "${STAGE_DIR}/usr/lib/systemd/user/konsole-session-save.service" \
  "${STAGE_DIR}/usr/lib/systemd/user/konsole-session-restore.service"

install -m 644 "${ROOT_DIR}/README.md" "${STAGE_DIR}/usr/share/doc/${PKG_NAME}/README.md"
install -m 644 "${ROOT_DIR}/LICENSE" "${STAGE_DIR}/usr/share/doc/${PKG_NAME}/copyright"

cat > "${STAGE_DIR}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), konsole, systemd
Recommends: qdbus-qt6
Maintainer: shakaran <https://github.com/shakaran>
Homepage: https://github.com/shakaran/konsole-wayland-session-restore
Description: Save and restore Konsole windows and tabs on KDE Plasma 6 Wayland
 Uses Konsole D-Bus API (qdbus6), /proc/<pid> inspection, and systemd user
 services to persist open windows, tabs, working directories, scrollback,
 virtualenvs, and active CLI sessions across reboots.
EOF

cat > "${STAGE_DIR}/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
echo "To enable automatic Konsole session save/restore for your user, run:"
echo "  kwriteconfig6 --file konsolerc --group KonsoleWindow --key UseSingleInstance true"
echo "  systemctl --user daemon-reload"
echo "  systemctl --user enable --now konsole-session-save.timer konsole-session-restore.service"
EOF
chmod 755 "${STAGE_DIR}/DEBIAN/postinst"

DEB_PATH="${OUT_DIR}/${PKG_NAME}_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "$STAGE_DIR" "$DEB_PATH"
echo "Built: $DEB_PATH"
