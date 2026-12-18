"""Dashboard backup/restore: auth, roundtrip, zip-slip and garbage guards."""
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import config_manager as cm  # noqa: E402
from memory import memory_manager as mm  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from dashboard.server import DashboardServer
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "config" / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path / "config")
    cm.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    cm._atomic_save({"provider": "openai", "openai_api_key": "sk-seed123456789"})
    mem = tmp_path / "memory"
    mem.mkdir()
    monkeypatch.setattr(mm, "MEMORY_PATH", mem / "long_term.json")
    (mem / "long_term.json").write_text(
        json.dumps({"identity": {"name": "Ada"}}), encoding="utf-8")

    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {"testtoken"}
    server._token_expiry = {"testtoken": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    return TestClient(app)


HDR = {"authorization": "Bearer testtoken"}


def _zip_bytes(entries: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_backup_requires_auth(client):
    assert client.get("/api/backup").status_code == 401
    assert client.post("/api/restore", content=b"x").status_code == 401


def test_backup_contains_config_and_memory(client):
    r = client.get("/api/backup", headers=HDR)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/zip"
    assert "attachment" in r.headers.get("content-disposition", "")
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        names = set(zf.namelist())
    assert "config/api_keys.json" in names
    assert "memory/long_term.json" in names
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        cfg = json.loads(zf.read("config/api_keys.json"))
    assert cfg["openai_api_key"] == "sk-seed123456789"


def test_restore_roundtrip(client):
    payload = _zip_bytes({
        "config/api_keys.json": json.dumps(
            {"provider": "groq", "groq_api_key": "gsk_restored123456"}),
        "memory/long_term.json": json.dumps({"identity": {"name": "Bob"}}),
    })
    r = client.post("/api/restore", content=payload, headers=HDR)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] and len(body["restored"]) == 2
    assert json.loads(cm.CONFIG_FILE.read_text())["provider"] == "groq"
    assert json.loads(
        (cm.CONFIG_DIR.parent / "memory" / "long_term.json").read_text()
    )["identity"]["name"] == "Bob"


def test_restore_rejects_zip_slip(client):
    payload = _zip_bytes({"../evil.json": "{}"})
    r = client.post("/api/restore", content=payload, headers=HDR)
    assert r.status_code == 400
    assert "Unsafe path" in r.json()["error"]


def test_restore_rejects_garbage(client):
    r = client.post("/api/restore", content=b"definitely not a zip",
                    headers=HDR)
    assert r.status_code == 400


def test_restore_rejects_invalid_json_entry(client):
    payload = _zip_bytes({"memory/broken.json": "{not json"})
    r = client.post("/api/restore", content=payload, headers=HDR)
    assert r.status_code == 400
