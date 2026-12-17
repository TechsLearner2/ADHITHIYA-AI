"""/api/health — auth + payload shape for the 🧠 panel status line."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import llm  # noqa: E402
from memory import self_learning as sl  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from dashboard.server import DashboardServer
    monkeypatch.setattr(sl, "LEARNED_PATH", tmp_path / "learned.json")
    sl._save_json(sl.LEARNED_PATH, {"tool_x": {"issues": [
        {"guidance": "a proven fix ok", "confirmed": 3, "missed": 0,
         "updated": "2026-12-01"},
        {"guidance": "an unverified fix", "confirmed": 0, "missed": 0,
         "updated": "2026-12-01"},
    ], "updated": "2026-12-01"}})
    monkeypatch.setattr(llm, "provider", lambda: "gateway")
    monkeypatch.setattr(llm, "chat_model", lambda: "test-model")

    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {"testtoken"}
    server._token_expiry = {"testtoken": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    return TestClient(app)


def test_health_requires_auth(client):
    assert client.get("/api/health").status_code == 401


def test_health_payload(client):
    r = client.get("/api/health",
                   headers={"authorization": "Bearer testtoken"})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["provider"] == "gateway"
    assert body["model"] == "test-model"
    assert body["learned"] == {"fixes": 2, "proven": 1}
    assert body["uptime_s"] >= 0
