"""B1 — barge-in: cancel spoken answers with a sustained loud voice."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import config_manager as cm  # noqa: E402


def _cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)


def test_barge_in_default_on(tmp_path, monkeypatch):
    _cfg(tmp_path, monkeypatch)
    assert cm.get_barge_in() is True


def test_barge_in_can_be_disabled(tmp_path, monkeypatch):
    _cfg(tmp_path, monkeypatch)
    cm._atomic_save({"barge_in": False})
    assert cm.get_barge_in() is False
    cm._atomic_save({"barge_in": "true"})
    assert cm.get_barge_in() is True


def test_mic_loop_has_barge_in_guard():
    src = (Path(__file__).resolve().parent.parent / "main.py").read_text(
        encoding="utf-8")
    # sustained hold, echo-resistant threshold, real interrupt
    assert "barge_in" in src
    assert "time.monotonic() - barge_since >= 0.5" in src
    assert "max(float(thr_now) * 2.5, 1800.0)" in src
    assert "loop.call_soon_threadsafe(\n                                            self.interrupt)" in src \
        or "call_soon_threadsafe" in src and "self.interrupt)" in src
    # must only fire while actually speaking and not muted
    assert "if speaking and not self.ui.muted and barge_enabled:" in src
