# Konsole Wayland Session Restore

Save and restore KDE Konsole windows, open tabs, active tab selection, profiles, and working directories across reboots and logouts on **KDE Plasma 6 + Wayland**.

## Why this exists

On KDE Plasma 6 under Wayland, native session restoration (`plasmasessionrestorestaterc`) only relaunches `org.kde.konsole.desktop` with a single empty tab. Tools built for X11 (such as `wmctrl`, `xwininfo`, or `xprop`) cannot inspect or manage native Wayland Konsole windows.

This project uses Konsole's official D-Bus interface (`qdbus6`) and `/proc/<pid>/cwd` to:

1. **Save** all open Konsole windows, tabs, active tab index, profiles, and working directories to `~/.local/state/konsole-session.json`.
2. **Auto-save every 60 seconds** via a `systemd --user` timer so unexpected freezes or reboots lose at most one minute of tab changes, and never overwrite a valid saved state with an empty one if Konsole is already closed.
3. **Restore on login** via a `systemd --user` service (`graphical-session.target`), reusing Plasma's initial blank Konsole window if one was opened, and **save on logout** via `ExecStop`.

## Requirements

- KDE Plasma 6 + Konsole (with `qdbus6` in `PATH`)
- Python 3.9+
- `systemd --user`

## Installation

```bash
git clone https://github.com/shakaran/konsole-wayland-session-restore.git
cd konsole-wayland-session-restore
./install.sh
```

What `install.sh` does:
- Installs `konsole-save` and `konsole-load` into `~/.local/bin/`
- Installs systemd user units into `~/.config/systemd/user/`
- Enables and starts `konsole-session-save.timer` and `konsole-session-restore.service`

Make sure `~/.local/bin` is in your `PATH` if you want to run `konsole-save` or `konsole-load` manually.

## Usage

Saving and restoring happen automatically, but you can also trigger them manually:

```bash
# Save current Konsole windows and tabs immediately
konsole-save

# Restore saved session (skips if Konsole already has multiple tabs/windows open)
konsole-load

# Force opening saved windows even if tabs are already open
konsole-load --force
```

### Example state file (`~/.local/state/konsole-session.json`)

```json
{
  "version": 1,
  "saved_at": "2026-12-03T10:00:00+00:00",
  "windows": [
    {
      "active_tab": 1,
      "tabs": [
        {
          "cwd": "/home/user/projects/backend",
          "profile": "Default",
          "title": "Default"
        },
        {
          "cwd": "/home/user/projects/frontend",
          "profile": "Default",
          "title": "Default"
        }
      ]
    }
  ]
}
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
