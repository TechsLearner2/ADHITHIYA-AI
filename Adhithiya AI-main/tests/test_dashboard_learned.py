"""Dashboard learned-fix curation endpoints (auth + CRUD)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from memory import self_learning as sl  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from dashboard.server import DashboardServer
    monkeypatch.setattr(sl, "LEARNED_PATH", tmp_path / "learned.json")
    sl._save_json(sl.LEARNED_PATH, {"tool_z": {"issues": [
        {"guidance": "curate me", "confirmed": 0, "missed": 0,
         "updated": "2026-01-01"},
    ], "updated": "2026-01-01"}})
    server = DashboardServer.__new__(DashboardServer)  # skip __init__ wiring
    server._tokens = {"testtoken"}
    server._token_expiry = {"testtoken": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    return TestClient(app)


def test_learned_requires_auth(client):
    assert client.get("/api/learned").status_code == 401
    assert client.delete("/api/learned/tool_z/0").status_code == 401


def test_learned_list_and_delete(client):
    r = client.get("/api/learned", headers={"authorization": "Bearer testtoken"})
    assert r.status_code == 200
    entries = r.json()["entries"]
    assert entries[0]["tool"] == "tool_z" and entries[0]["guidance"] == "curate me"

    r = client.delete("/api/learned/tool_z/0",
                      headers={"authorization": "Bearer testtoken"})
    assert r.status_code == 200
    assert client.get("/api/learned",
                      headers={"authorization": "Bearer testtoken"}
                      ).json()["entries"] == []

    r = client.delete("/api/learned/tool_z/0",
                      headers={"authorization": "Bearer testtoken"})
    assert r.status_code == 404
