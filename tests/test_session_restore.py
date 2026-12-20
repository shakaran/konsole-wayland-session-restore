import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
from unittest import mock

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_script(name: str):
    path = str(REPO_ROOT / name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


konsole_save = load_script("konsole-save")
konsole_load = load_script("konsole-load")
konsole_tab_init = load_script("konsole-tab-init")


def test_parse_resume_command_agy():
    uid = "9ddcc10f-24ee-4158-87ee-41f11649d536"
    assert konsole_save.parse_resume_command(
        ["agy", f"--conversation={uid}"], "/tmp"
    ) == ["agy", f"--conversation={uid}"]
    assert konsole_save.parse_resume_command(["/usr/bin/agy"], "/tmp") == ["agy", "--continue"]


def test_detect_resume_command_through_konsole_tab_init():
    uid = "98ac55f1-51d2-48f7-96d3-c9e783863a31"
    wrapper_cmd = ["python3", "/home/user/.local/bin/konsole-tab-init", "--", "agy", f"--conversation={uid}"]
    with mock.patch.object(konsole_save, "read_cmdline", return_value=wrapper_cmd):
        with mock.patch.object(konsole_save, "find_child_pids", return_value=[]):
            res = konsole_save.detect_resume_command("42", "42", "/tmp")
    assert res == ["agy", f"--conversation={uid}"]


def test_parse_resume_command_claude_and_codex(tmp_path):
    uid = "01a23baa-b742-79e3-aa98-984fdcba9f3f"
    assert konsole_save.parse_resume_command(
        ["claude", "--resume", uid], str(tmp_path)
    ) == ["claude", "--resume", uid]
    assert konsole_save.parse_resume_command(
        ["codex", "resume", uid], str(tmp_path)
    ) == ["codex", "resume", uid]


def test_parse_resume_command_ssh_and_mosh():
    assert konsole_save.parse_resume_command(["/usr/bin/ssh", "-p", "2222", "user@host"], "/tmp") == [
        "ssh",
        "-p",
        "2222",
        "user@host",
    ]
    assert konsole_save.parse_resume_command(["mosh", "user@host"], "/tmp") == ["mosh", "user@host"]


def test_parse_resume_command_tmux_and_zellij():
    assert konsole_save.parse_resume_command(["tmux", "attach-session", "-t", "dev"], "/tmp") == [
        "tmux",
        "attach-session",
        "-t",
        "dev",
    ]
    assert konsole_save.parse_resume_command(["zellij", "attach", "work"], "/tmp") == [
        "zellij",
        "attach",
        "work",
    ]


def test_latest_codex_uuid_for_cwd(tmp_path):
    sess_dir = tmp_path / "2026" / "12" / "03"
    sess_dir.mkdir(parents=True)
    uid = "01a23baa-b742-79e3-aa98-984fdcba9f3f"
    sess_file = sess_dir / f"rollout-2026-12-03T12-29-33-{uid}.jsonl"
    sess_file.write_text(json.dumps({"payload": {"cwd": str(tmp_path)}}) + "\n", encoding="utf-8")

    found = konsole_save.latest_codex_uuid_for_cwd(str(tmp_path), sessions_root=str(tmp_path))
    assert found == uid


def test_parse_resume_command_generic_and_ignored():
    assert konsole_save.parse_resume_command(["htop", "-u", "user"], "/tmp") == ["htop", "-u", "user"]
    assert konsole_save.parse_resume_command(["bash"], "/tmp") == []


def test_resolve_paths_and_snapshot_validation():
    sf, bak, sb = konsole_save.resolve_paths("work-1")
    assert sf.endswith("konsole-sessions/work-1.json")
    assert bak.endswith("konsole-sessions/work-1.json.bak")
    assert sb.endswith("konsole-scrollback/work-1")

    with pytest.raises(ValueError):
        konsole_save.resolve_paths("../bad")
    with pytest.raises(ValueError):
        konsole_load.resolve_state_file("bad name")


def test_should_skip_overwrite(tmp_path):
    state = tmp_path / "konsole-session.json"
    marker = tmp_path / "restored"

    state.write_text(json.dumps({"windows": [{"tabs": [{"cwd": "/tmp"}, {"cwd": "/var"}]}]}))
    assert konsole_save.should_skip_overwrite(str(state), str(marker)) is True

    marker.write_text("1\n")
    assert konsole_save.should_skip_overwrite(str(state), str(marker)) is False

    marker.unlink()
    state.write_text(json.dumps({"windows": [{"tabs": [{"cwd": "/tmp"}]}]}))
    assert konsole_save.should_skip_overwrite(str(state), str(marker)) is False


def test_prune_scrollback(tmp_path):
    keep = tmp_path / "w0-t0.txt"
    stale = tmp_path / "w0-t1.txt"
    other = tmp_path / "notes.txt"
    keep.write_text("a")
    stale.write_text("b")
    other.write_text("c")

    konsole_save.prune_scrollback({str(keep)}, scrollback_dir=str(tmp_path))
    assert keep.exists()
    assert not stale.exists()
    assert other.exists()


def test_load_config_override(tmp_path):
    cfg_file = tmp_path / "cfg.json"
    cfg_file.write_text(json.dumps({"max_scrollback_lines": 500, "save_scrollback": False}))
    cfg = konsole_save.load_config(str(cfg_file))
    assert cfg["max_scrollback_lines"] == 500
    assert cfg["save_scrollback"] is False
    assert "codex" in cfg["restore_commands"]
    assert "ssh" in cfg["restore_commands"]


def test_build_konsole_cmd_with_venv(tmp_path):
    tab = {
        "cwd": str(tmp_path),
        "profile": "MyProfile",
        "scrollback_file": "/tmp/sb.txt",
        "venv": "/tmp/myvenv",
        "command": ["htop"],
    }
    cmd = konsole_load.build_konsole_cmd(
        tab,
        saved_at="2026-12-03T12:00:00+00:00",
        valid_profiles={"MyProfile"},
        new_tab=True,
        tab_init_path="/usr/local/bin/konsole-tab-init",
    )
    assert cmd == [
        "konsole",
        "--new-tab",
        "--workdir",
        str(tmp_path),
        "--profile",
        "MyProfile",
        "-e",
        "/usr/local/bin/konsole-tab-init",
        "--scrollback",
        "/tmp/sb.txt",
        "--saved-at",
        "2026-12-03T12:00:00+00:00",
        "--venv",
        "/tmp/myvenv",
        "--",
        "htop",
    ]


def test_activate_env(tmp_path, monkeypatch):
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    monkeypatch.setenv("PATH", "/usr/bin")
    konsole_tab_init.activate_env(str(venv), "")
    assert os.environ["VIRTUAL_ENV"] == str(venv)
    assert os.environ["PATH"].startswith(str(venv / "bin") + os.pathsep)


def test_maybe_set_title_skips_defaults():
    with mock.patch.object(konsole_load, "qdbus") as m_qdbus:
        konsole_load.maybe_set_title("svc", "1", {"title": "Integrado", "profile": "Integrado"}, {"Integrado"})
        m_qdbus.assert_not_called()

        konsole_load.maybe_set_title("svc", "1", {"title": "API Server", "profile": "Integrado"}, {"Integrado"})
        m_qdbus.assert_called_once_with("svc", "/Sessions/1", "org.kde.konsole.Session.setTitle", "0", "API Server")


def test_summarize_and_single_instance(tmp_path):
    state = tmp_path / "state.json"
    state.write_text(
        json.dumps(
            {
                "saved_at": "2026-12-03T14:00:00+01:00",
                "windows": [{"tabs": [{"cwd": "/tmp", "command": ["htop"], "venv": "/v"}]}],
            }
        )
    )
    summary = konsole_load.summarize_state_file(str(state))
    assert summary == {
        "saved_at": "2026-12-03T14:00:00+01:00",
        "windows": 1,
        "tabs": 1,
        "commands": 1,
        "venvs": 1,
    }

    konsolerc = tmp_path / "konsolerc"
    konsolerc.write_text("[KonsoleWindow]\nUseSingleInstance=true\n")
    assert konsole_load.is_single_instance_enabled(str(konsolerc)) is True

    ksm = tmp_path / "ksmserverrc"
    ksm.write_text("[General]\nexcludeApps=konsole,dolphin\n")
    assert konsole_load.is_plasma_konsole_excluded(str(ksm)) is True


def test_delete_snapshot_and_dry_run(tmp_path, capsys):
    sess_dir = tmp_path / "sessions"
    sb_dir = tmp_path / "scrollback"
    sess_dir.mkdir()
    (sb_dir / "work").mkdir(parents=True)
    snap = sess_dir / "work.json"
    snap.write_text(
        json.dumps(
            {
                "saved_at": "2026-12-03T15:00:00+01:00",
                "windows": [{"active_tab": 0, "tabs": [{"cwd": "/tmp", "command": ["htop"]}]}],
            }
        )
    )
    assert konsole_load.print_dry_run(json.loads(snap.read_text()), str(snap)) == 0
    out = capsys.readouterr().out
    assert "Window 1" in out
    assert "/tmp -> htop" in out

    assert konsole_load.delete_snapshot("work", sessions_dir=str(sess_dir), scrollback_root=str(sb_dir)) == 0
    assert not snap.exists()
    assert not (sb_dir / "work").exists()
    assert konsole_load.delete_snapshot("missing", sessions_dir=str(sess_dir), scrollback_root=str(sb_dir)) == 1


def test_is_probable_crash_restart():
    existing = {
        "konsole_pids": [5511],
        "windows": [{"tabs": [{"cwd": "/tmp"} for _ in range(10)]}],
    }
    # Same PID closing tabs is intentional, not a crash
    assert konsole_save.is_probable_crash_restart(existing, [5511], 1) is False
    # New PID with sudden drop (10 -> 1) is a probable crash restart
    assert konsole_save.is_probable_crash_restart(existing, [9999], 1) is True
    # New PID with normal tab count is not flagged
    assert konsole_save.is_probable_crash_restart(existing, [9999], 8) is False
    # Legacy state without konsole_pids does not trigger false positive
    assert konsole_save.is_probable_crash_restart({"windows": existing["windows"]}, [9999], 1) is False
