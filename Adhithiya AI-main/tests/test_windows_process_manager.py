import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from plugins import windows_process_manager as process_manager


def _fake_psutil(process):
    class ProcessFactory:
        def __new__(cls, pid=None):
            if pid is None:
                return SimpleNamespace(pid=99)
            return process

    return SimpleNamespace(
        Process=ProcessFactory,
        NoSuchProcess=type("NoSuchProcess", (Exception,), {}),
        AccessDenied=type("AccessDenied", (Exception,), {}),
        TimeoutExpired=type("TimeoutExpired", (Exception,), {}),
    )


def test_process_list_uses_live_memory_results(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    monkeypatch.setattr(
        "actions.system_monitor.get_top_memory_processes",
        lambda limit: [{"name": "browser.exe", "pid": 42, "memory_mb": 128.5}],
    )

    result = process_manager.run({"action": "list", "limit": 1})

    assert "browser.exe (PID 42) — 128.5 MB" in result


def test_normal_close_requires_confirmation_and_exact_name(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    process = SimpleNamespace(name=lambda: "editor.exe")
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))
    monkeypatch.setattr(
        process_manager.windows, "request_process_close",
        lambda _pid: pytest.fail("unconfirmed or mismatched process must not close"),
    )

    unconfirmed = process_manager.run({
        "action": "close", "pid": 123, "process_name": "editor.exe",
    })
    mismatch = process_manager.run({
        "action": "close", "pid": 123, "process_name": "browser.exe",
        "confirmed": True,
    })

    assert "Confirm asking 'editor.exe'" in unconfirmed
    assert "now belongs to 'editor.exe'" in mismatch


def test_normal_close_posts_window_message_and_waits(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    waits = []
    process = SimpleNamespace(
        name=lambda: "editor.exe",
        wait=lambda timeout: waits.append(timeout),
    )
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))
    requests = []
    monkeypatch.setattr(
        process_manager.windows, "request_process_close",
        lambda pid: requests.append(pid) or 1,
    )

    result = process_manager.run({
        "action": "close", "pid": 123, "process_name": "editor.exe",
        "confirmed": True,
    })

    assert result == "'editor.exe' (PID 123) closed normally."
    assert requests == [123]
    assert waits == [5]


def test_no_window_close_does_not_force_terminate(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    process = SimpleNamespace(
        name=lambda: "editor.exe",
        kill=lambda: pytest.fail("a normal close must not force-terminate"),
    )
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))
    monkeypatch.setattr(process_manager.windows, "request_process_close", lambda _pid: 0)

    result = process_manager.run({
        "action": "close", "pid": 123, "process_name": "editor.exe",
        "confirmed": True,
    })

    assert "No visible window was found" in result
    assert "Use force_terminate only" in result


def test_close_timeout_only_offers_explicit_force_termination(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    fake_psutil = _fake_psutil(SimpleNamespace(
        name=lambda: "editor.exe",
        wait=lambda timeout: (_ for _ in ()).throw(fake_psutil.TimeoutExpired()),
    ))
    monkeypatch.setattr(process_manager, "_psutil", lambda: fake_psutil)
    monkeypatch.setattr(process_manager.windows, "request_process_close", lambda _pid: 1)

    result = process_manager.run({
        "action": "close", "pid": 123, "process_name": "editor.exe",
        "confirmed": True,
    })

    assert "it is still running" in result
    assert "action force_terminate" in result


def test_force_termination_is_separately_confirmed(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    process = SimpleNamespace(
        name=lambda: "editor.exe",
        kill=lambda: pytest.fail("unconfirmed force termination must not kill"),
    )
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))

    result = process_manager.run({
        "action": "force_terminate", "pid": 123, "process_name": "editor.exe",
    })

    assert "can discard unsaved work" in result


def test_confirmed_force_termination_kills_exact_process(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    killed = []
    waits = []
    process = SimpleNamespace(
        name=lambda: "editor.exe",
        kill=lambda: killed.append(True),
        wait=lambda timeout: waits.append(timeout),
    )
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))

    result = process_manager.run({
        "action": "force_terminate", "pid": 123, "process_name": "editor.exe",
        "confirmed": True,
    })

    assert result == "Force-terminated 'editor.exe' (PID 123)."
    assert killed == [True]
    assert waits == [3]


def test_protected_process_cannot_be_closed_or_force_terminated(monkeypatch):
    monkeypatch.setattr(process_manager.windows, "is_windows", lambda: True)
    process = SimpleNamespace(name=lambda: "winlogon.exe")
    monkeypatch.setattr(process_manager, "_psutil", lambda: _fake_psutil(process))

    result = process_manager.run({
        "action": "force_terminate", "pid": 123, "process_name": "winlogon.exe",
        "confirmed": True,
    })

    assert "Refusing to close protected Windows process" in result
