"""Reminder scheduler internals — no real scheduler touched, no network."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from actions import reminder


def _tmp_scripts(tmp_path, monkeypatch):
    d = tmp_path / "reminders"
    d.mkdir()
    monkeypatch.setattr(reminder, "_scripts_dir", lambda: d)
    return d


def test_notify_script_cleans_up_scheduler_job(tmp_path, monkeypatch):
    """After firing, the script must delete its Task Scheduler entry —
    fired reminders used to leave dead schtasks entries forever."""
    d = _tmp_scripts(tmp_path, monkeypatch)
    monkeypatch.setattr(reminder, "_script_interpreter",
                        lambda: ["/usr/bin/python3"])
    cmd, path = reminder._write_notify_script(
        "ADHITHIYAReminder_20260101_120000", "hi", "windows")
    assert cmd == ["/usr/bin/python3", str(path)]
    body = path.read_text(encoding="utf-8")
    assert '["schtasks", "/Delete", "/TN", _stem, "/F"]' in body
    assert "pathlib.Path(__file__).unlink" in body
    # mac variant unloads + removes the launchd plist
    _, mpath = reminder._write_notify_script(
        "ADHITHIYAReminder_20260101_120000", "hi", "mac")
    mbody = mpath.read_text(encoding="utf-8")
    assert "launchctl" in mbody and "unload" in mbody
    assert "com.adhithiya.reminder." in mbody


def test_frozen_without_python_falls_back_to_native_script(tmp_path, monkeypatch):
    """sys.executable is the app itself when frozen — never schedule it."""
    d = _tmp_scripts(tmp_path, monkeypatch)
    monkeypatch.setattr(reminder, "_script_interpreter", lambda: None)

    cmd, path = reminder._write_native_script(
        "ADHITHIYAReminder_20260101_120000", "wake up", "windows")
    assert path.suffix == ".vbs"
    assert cmd[0].lower().endswith(("wscript.exe", "wscript"))
    body = path.read_text(encoding="utf-8")
    assert 'sh.Popup "wake up"' in body
    assert "schtasks /Delete" in body

    scmd, spath = reminder._write_native_script(
        "ADHITHIYAReminder_20260101_120000", "wake up", "linux")
    assert scmd == ["/bin/sh", str(spath)]
    sbody = spath.read_text(encoding="utf-8")
    assert "notify-send" in sbody and "'wake up'" in sbody
    # single-quoted message → no shell expansion of $ ` etc.
    assert "'wake up'" in sbody


def test_windows_task_xml_escapes_paths(tmp_path, monkeypatch):
    """Paths with & or < must not produce invalid task XML."""
    d = _tmp_scripts(tmp_path, monkeypatch)
    captured = {}

    def fake_run(args, **kw):
        if args[:2] == ["schtasks", "/Create"]:
            xml_path = Path(args[args.index("/XML") + 1])
            captured["xml"] = xml_path.read_text(encoding="utf-16")
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    monkeypatch.setattr(reminder.subprocess, "run", fake_run)
    # Windows forbids "<>" in file names, so the XML-hostile characters live
    # in the (never executed) command string instead of the directory name.
    weird_dir = tmp_path / "A & B tests"
    weird_dir.mkdir()
    cmd = [r"C:\Py & Tools\<tests>\pythonw.exe", str(weird_dir / "job.py")]
    job = reminder._schedule_windows(
        reminder.datetime(2026, 1, 1, 12, 0),
        "ADHITHIYAReminder_20260101_120000", cmd, weird_dir / "job.py")
    assert job == "ADHITHIYAReminder_20260101_120000"
    xml = captured["xml"]
    assert "<Command>C:\\Py &amp; Tools\\&lt;tests&gt;\\pythonw.exe</Command>" in xml
    assert "&amp;" in xml and "&lt;tests&gt;" in xml
    import xml.etree.ElementTree as ET
    ET.fromstring(xml)   # raises if the escaping is wrong
