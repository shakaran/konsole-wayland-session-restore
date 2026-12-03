import importlib.machinery
import importlib.util
import json
from pathlib import Path
from unittest import mock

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


def test_parse_resume_command_agy():
    uid = "9ddcc10f-24ee-4158-87ee-41f11649d536"
    assert konsole_save.parse_resume_command(
        ["agy", f"--conversation={uid}"], "/tmp"
    ) == ["agy", f"--conversation={uid}"]
    assert konsole_save.parse_resume_command(["/usr/bin/agy"], "/tmp") == ["agy", "--continue"]


def test_parse_resume_command_claude_and_codex(tmp_path):
    uid = "01a23baa-b742-79e3-aa98-984fdcba9f3f"
    assert konsole_save.parse_resume_command(
        ["claude", "--resume", uid], str(tmp_path)
    ) == ["claude", "--resume", uid]
    assert konsole_save.parse_resume_command(
        ["codex", "resume", uid], str(tmp_path)
    ) == ["codex", "resume", uid]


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


def test_build_konsole_cmd(tmp_path):
    tab = {
        "cwd": str(tmp_path),
        "profile": "MyProfile",
        "scrollback_file": "/tmp/sb.txt",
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
        "/tmp/sb.txt",
        "2026-12-03T12:00:00+00:00",
        "htop",
    ]


def test_maybe_set_title_skips_defaults():
    with mock.patch.object(konsole_load, "qdbus") as m_qdbus:
        konsole_load.maybe_set_title("svc", "1", {"title": "Integrado", "profile": "Integrado"}, {"Integrado"})
        m_qdbus.assert_not_called()

        konsole_load.maybe_set_title("svc", "1", {"title": "API Server", "profile": "Integrado"}, {"Integrado"})
        m_qdbus.assert_called_once_with("svc", "/Sessions/1", "org.kde.konsole.Session.setTitle", "0", "API Server")
