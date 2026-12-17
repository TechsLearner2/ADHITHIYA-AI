"""Rotating file log + uncaught-exception crash guard."""
import sys
import threading
import traceback
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import core.log as cl  # noqa: E402
import memory.config_manager as cm  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_logger():
    cl._reset_for_tests()
    yield
    cl._reset_for_tests()


def test_log_dual_writes_console_and_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cm, "get_data_dir", lambda: tmp_path)
    cl.log("hello-rotating-line")
    out = capsys.readouterr().out
    assert "hello-rotating-line" in out              # console unchanged
    text = (tmp_path / "logs" / "app.log").read_text(encoding="utf-8")
    assert "hello-rotating-line" in text
    assert "INFO" in text


def test_log_error_level(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "get_data_dir", lambda: tmp_path)
    cl.log_error("boom-happened")
    text = (tmp_path / "logs" / "app.log").read_text(encoding="utf-8")
    assert "ERROR" in text and "boom-happened" in text


def test_setup_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "get_data_dir", lambda: tmp_path)
    cl.setup_log()
    cl.setup_log()
    mine = [h for h in cl._logger.handlers
            if getattr(h, "_adhithiya_owned", False)]
    assert len(mine) == 1


def test_crash_guard_captures_uncaught(tmp_path, monkeypatch):
    import main
    monkeypatch.setattr(cm, "get_data_dir", lambda: tmp_path)
    cl._reset_for_tests()
    old_hook = sys.excepthook
    old_thread = threading.excepthook
    try:
        main._install_crash_guard()
        err = ValueError("simulated crash")
        sys.excepthook(ValueError, err, err.__traceback__)
        # also the thread-hook path (duck-typed args object)
        from types import SimpleNamespace
        threading.excepthook(SimpleNamespace(
            exc_type=ValueError, exc_value=err,
            exc_traceback=err.__traceback__))
    finally:
        sys.excepthook = old_hook
        threading.excepthook = old_thread
    text = (tmp_path / "logs" / "app.log").read_text(encoding="utf-8")
    assert "[CRASH] ValueError: simulated crash" in text
