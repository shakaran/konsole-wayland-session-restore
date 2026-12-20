<div align="center">

# Konsole Wayland Session Restore

**Save and restore KDE Konsole windows, open tabs, active tab selection, custom titles, profiles, working directories, virtual environments (`venv` / `conda`), scrollback text, and active AI CLI / `ssh` / `tmux` / `zellij` sessions on KDE Plasma 6 + Wayland.**

[![CI](https://github.com/shakaran/konsole-wayland-session-restore/actions/workflows/ci.yml/badge.svg)](https://github.com/shakaran/konsole-wayland-session-restore/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/shakaran/konsole-wayland-session-restore?sort=semver&color=3daee9&label=release)](https://github.com/shakaran/konsole-wayland-session-restore/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/shakaran/konsole-wayland-session-restore/total?color=3daee9&label=downloads)](https://github.com/shakaran/konsole-wayland-session-restore/releases)
[![Downloads (latest)](https://img.shields.io/github/downloads/shakaran/konsole-wayland-session-restore/latest/total?color=3daee9&label=downloads%40latest)](https://github.com/shakaran/konsole-wayland-session-restore/releases/latest)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/github/license/shakaran/konsole-wayland-session-restore?color=3daee9)](LICENSE)
[![Stars](https://img.shields.io/github/stars/shakaran/konsole-wayland-session-restore?color=3daee9)](https://github.com/shakaran/konsole-wayland-session-restore/stargazers)
![Linux](https://img.shields.io/badge/Linux-Plasma%206%20Wayland-FCC624?logo=linux&logoColor=black&labelColor=555555)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![KDE](https://img.shields.io/badge/KDE-Plasma%206-1D99F3?logo=kde&logoColor=white)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub-EA4AAA?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/shakaran)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/shakaran)
[![Wise](https://img.shields.io/badge/Wise-donate-9FE870?logo=wise&logoColor=163300)](https://wise.com/pay/me/angelg1148)

<br/>

<img src="docs/img/banner.jpg" width="820" alt="Konsole Wayland Session Restore"/>

</div>

## Why this exists

On KDE Plasma 6 under Wayland, native session restoration (`plasmasessionrestorestaterc`) only relaunches `org.kde.konsole.desktop` with a single empty tab. Tools built for X11 (such as `wmctrl`, `xwininfo`, or `xprop`) cannot inspect or manage native Wayland Konsole windows.

Additionally, Konsole 25+ disables security-sensitive D-Bus methods (`Session.sendText`, `Session.runCommand`) by default. This tool works **without** enabling those D-Bus methods.

## How it works

1. **Save (`konsole-save`)**:
   - Reads all open Konsole windows and tabs via `qdbus6` and `/proc/<pid>/cwd`.
   - Captures terminal scrollback text via `Session.getAllDisplayedText` into `~/.local/state/konsole-scrollback/w<win>-t<tab>.txt` and prunes stale scrollback files.
   - Detects active foreground commands configured in `restore_commands` (including `agy`, `claude`, `codex` with their session IDs, plus interactive tools like `htop` or `btop`).
   - Writes `~/.local/state/konsole-session.json` atomically.
   - Auto-saves every 60 seconds via `konsole-session-save.timer` and on logout via `ExecStop`.
   - Never overwrites a saved multi-tab session before `konsole-load` has run on the current boot (`$XDG_RUNTIME_DIR/konsole-session-restored`), and keeps a `.bak` copy when tab count decreases.
2. **Restore (`konsole-load` + `konsole-tab-init`)**:
   - Runs on login (`WantedBy=default.target`, `After=plasma-workspace.target xdg-desktop-autostart.target`).
   - Uses `konsole --new-tab` (with `UseSingleInstance=true` in `konsolerc`) and `konsole-tab-init` to replay saved scrollback text, resume any saved command, and drop into an interactive shell in the original directory.
   - Restores custom tab titles (`Session.setTitle`) and focuses the saved `active_tab` (`Window.setCurrentSession`).

## Requirements

- KDE Plasma 6 + Konsole (with `qdbus6` and `kwriteconfig6` in `PATH`)
- Python 3.10+
- `systemd --user`

## Installation

### Option 1: Debian / Ubuntu (`.deb` from Releases)

Download the latest `.deb` from the [Releases](https://github.com/shakaran/konsole-wayland-session-restore/releases/latest) page and install it:

```bash
sudo apt install ./konsole-wayland-session-restore_*_all.deb
kwriteconfig6 --file konsolerc --group KonsoleWindow --key UseSingleInstance true
systemctl --user daemon-reload
systemctl --user enable --now konsole-session-save.timer konsole-session-restore.service
```

### Option 2: From source

```bash
git clone https://github.com/shakaran/konsole-wayland-session-restore.git
cd konsole-wayland-session-restore
./install.sh --exclude-plasma
```

What `install.sh` does:
- Installs `konsole-save`, `konsole-load`, `konsole-tab-init`, and `konsole-session-picker` into `~/.local/bin/`
- Installs `konsole-session-restore.desktop` into `~/.local/share/applications/` (for KRunner / Plasma launcher)
- Installs systemd user units into `~/.config/systemd/user/`
- Enables `UseSingleInstance=true` under `[KonsoleWindow]` in `~/.config/konsolerc` (takes effect on next Konsole launch)
- With `--exclude-plasma`, sets `excludeApps=org.kde.konsole.desktop` in `~/.config/ksmserverrc` so Plasma does not spawn an extra blank Konsole tab on login
- Enables and starts `konsole-session-save.timer` and `konsole-session-restore.service`

Make sure `~/.local/bin` is in your `PATH` if you want to run `konsole-save` or `konsole-load` manually.

> **Tip (KDE Plasma Desktop Session):** If Plasma's own session restore opens an extra blank Konsole tab on login, add `org.kde.konsole.desktop` to **System Settings -> Session -> Desktop Session -> Ignored applications** so `konsole-load` opens the exact saved window cleanly.

## Optional Configuration

Create `~/.config/konsole-session-restore.json` to override defaults:

```json
{
  "save_scrollback": true,
  "max_scrollback_lines": 2000,
  "restore_commands": ["agy", "claude", "codex", "htop", "btop", "top"],
  "default_tab_titles": ["Default", "Integrado", "Built-in"]
}
```

## Usage

```bash
# Save current Konsole windows and tabs immediately
konsole-save

# Save or load a named workspace snapshot
konsole-save --name work
konsole-load --name work
konsole-load --list
konsole-load --delete work

# Preview what would be restored without opening Konsole
konsole-load --dry-run

# Interactive GUI/TUI snapshot picker (also available in KRunner as "Konsole Session Restore")
konsole-session-picker

# Restore saved session (skips if Konsole already has multiple tabs/windows open)
konsole-load

# Force opening saved windows even if tabs are already open
konsole-load --force

# Show saved session summary and health checks
konsole-load --status
```

### Example state file (`~/.local/state/konsole-session.json`)

```json
{
  "version": 2,
  "saved_at": "2026-12-03T10:00:00+00:00",
  "windows": [
    {
      "active_tab": 1,
      "tabs": [
        {
          "cwd": "/home/user/projects/backend",
          "profile": "Default",
          "title": "backend-api",
          "scrollback_file": "/home/user/.local/state/konsole-scrollback/w0-t0.txt"
        },
        {
          "cwd": "/home/user/projects/frontend",
          "profile": "Default",
          "title": "Default",
          "command": ["codex", "resume", "01a23baa-0000-0000-0000-000000000000"],
          "scrollback_file": "/home/user/.local/state/konsole-scrollback/w0-t1.txt"
        }
      ]
    }
  ]
}
```

## Testing & Verification

```bash
pytest
systemd-analyze --user verify ~/.config/systemd/user/konsole-session-*.service ~/.config/systemd/user/konsole-session-save.timer
```

## Checking status and logs

```bash
systemctl --user status konsole-session-save.timer konsole-session-restore.service
journalctl --user -u konsole-session-save.service -u konsole-session-restore.service -n 50
```

## Uninstall

```bash
./uninstall.sh
```

## License

MIT
