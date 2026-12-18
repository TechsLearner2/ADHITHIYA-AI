"""Batch H: transient failover, corrupt quarantine, history, memory view."""
import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import config_manager as cm  # noqa: E402


class _Exc(Exception):
    def __init__(self, msg, code=None, status_code=None):
        super().__init__(msg)
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


# ── B8 transient failover ──────────────────────────────────────────────

def test_is_transient_classification():
    from core.llm import _is_transient
    assert _is_transient(_Exc("rate limit reached", code=429))
    assert _is_transient(_Exc("server busy", status_code=503))
    assert _is_transient(ConnectionError("connection reset"))
    assert _is_transient(TimeoutError("timed out"))
    assert not _is_transient(_Exc("bad request", code=400))
    assert not _is_transient(_Exc("invalid api key", code=401))
    assert not _is_transient(ValueError("some parse problem"))


def test_chat_falls_back_on_transient_error(monkeypatch):
    from core import llm

    def _create(**kw):
        raise ConnectionError("connection refused")
    Boom = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_create)))
    monkeypatch.setattr(llm, "provider", lambda: "groq")
    monkeypatch.setattr(llm, "_client", lambda: Boom)
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    monkeypatch.setattr(llm, "_builtin_chat",
                        lambda *a, **k: {"text": "local answer",
                                         "tool_calls": []})
    out = llm.chat([{"role": "user", "content": "hi"}])
    assert out["text"] == "local answer"


def test_chat_still_raises_auth_errors(monkeypatch):
    from core import llm

    def _create(**kw):
        raise _Exc("invalid api key", code=401)
    AuthBoom = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_create)))
    monkeypatch.setattr(llm, "provider", lambda: "groq")
    monkeypatch.setattr(llm, "_client", lambda: AuthBoom)
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    with pytest.raises(Exception) as ei:
        llm.chat([{"role": "user", "content": "hi"}])
    assert "api key" in str(ei.value).lower()


# ── B10 corrupt config quarantine ──────────────────────────────────────

def test_corrupt_config_quarantined_as_corrupt(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
    cfg = tmp_path / "api_keys.json"
    cfg.write_text("{not json", encoding="utf-8")
    (tmp_path / "api_keys.json.bak").write_text(
        json.dumps({"provider": "groq"}), encoding="utf-8")
    data = cm._read_json(cfg)
    assert data == {"provider": "groq"}          # backup recovered
    assert not cfg.exists()                      # corrupt file moved aside
    assert (tmp_path / "api_keys.json.corrupt").exists()


def test_missing_config_not_renamed(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "absent.json")
    assert cm._read_json(tmp_path / "absent.json") == {}
    assert not (tmp_path / "absent.json.corrupt").exists()


# ── B5 history persistence ─────────────────────────────────────────────

def test_history_persists_and_reloads(tmp_path):
    from dashboard.server import DashboardServer
    path = tmp_path / "history.jsonl"

    def _make():
        s = DashboardServer.__new__(DashboardServer)
        s._history = []
        s._history_path = path
        s._clients = set()
        return s

    async def _run():
        a = _make()
        await a.broadcast({"type": "log", "speaker": "user", "text": "hi"})
        await a.broadcast({"type": "audio", "data": "XXXX", "rate": 24000})
        await a.broadcast({"type": "log", "speaker": "adhithiya",
                           "text": "hello"})

    asyncio.run(_run())
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2                       # audio excluded
    assert json.loads(lines[0])["text"] == "hi"

    b = _make()                                  # "restart"
    b._load_history()
    assert len(b._history) == 2
    assert b._history[1]["text"] == "hello"


def test_history_boot_compacts_huge_file(tmp_path):
    from dashboard.server import DashboardServer
    path = tmp_path / "history.jsonl"
    path.write_text("\n".join(
        json.dumps({"type": "log", "text": str(i)}) for i in range(5000)),
        encoding="utf-8")
    s = DashboardServer.__new__(DashboardServer)
    s._history = []
    s._history_path = path
    s._clients = set()
    s._load_history()
    assert len(s._history) == 300
    assert len(path.read_text(encoding="utf-8").splitlines()) == 300


# ── B7 memory viewer endpoint ──────────────────────────────────────────

def test_memory_endpoint(tmp_path, monkeypatch):
    import memory.memory_manager as mm
    monkeypatch.setattr(mm, "load_memory",
                        lambda: {"notes": {"city": "Batu Pahat"}})
    from dashboard.server import DashboardServer
    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {"t"}
    server._token_expiry = {"t": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    r = TestClient(app).get("/api/memory",
                            headers={"authorization": "Bearer t"})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["memory"]["notes"]["city"] == "Batu Pahat"
    # unauthorized without the header
    assert TestClient(app).get("/api/memory").status_code == 401


# ── frontend + wiring ──────────────────────────────────────────────────

def test_frontend_has_reconnect_and_memory_view():
    root = Path(__file__).resolve().parent.parent
    html = (root / "dashboard/static/app.html").read_text(encoding="utf-8")
    assert "function connect()" in html
    assert "setTimeout(connect, _reconnectDelay)" in html
    assert "showMemory()" in html
    assert "'/api/memory'" in html
    # replay dedupe after reconnect
    assert "querySelectorAll('.msg')" in html


def test_ci_and_pyproject_wires_gates():
    root = Path(__file__).resolve().parent.parent.parent
    pyproject = (root / "Adhithiya AI-main/pyproject.toml").read_text(
        encoding="utf-8")
    assert 'select = ["E9", "F63", "F7", "F82", "F541"]' in pyproject
    assert "fail_under = 35" in pyproject
    ci = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "ruff check ." in ci and "--select" not in ci.split("ruff check")[1][:40]
    assert "coverage floor" in ci
