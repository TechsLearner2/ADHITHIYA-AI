"""Dashboard auth: login rate limit, bearer-token expiry, key rejection.

Needs the optional dashboard deps (fastapi/uvicorn/cryptography/httpx) —
skipped locally when they aren't installed; CI installs them explicitly.
"""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

pytest.importorskip("fastapi")
pytest.importorskip("uvicorn")
pytest.importorskip("cryptography")

from fastapi.testclient import TestClient  # noqa: E402

from dashboard import server as srv  # noqa: E402


@pytest.fixture()
def env():
    s = srv.DashboardServer()
    return s, TestClient(s.app)


def test_login_locks_after_five_failures(env):
    s, client = env
    key = s.new_key(expiry_secs=600)
    for _ in range(5):
        r = client.post("/login", json={"pin": "WRONG1"})
        assert r.status_code == 401
    # locked — even the correct key is refused until the window passes
    r = client.post("/login", json={"pin": key})
    assert r.status_code == 429
    # window expiry unlocks again
    s._login_fails.clear()
    r = client.post("/login", json={"pin": key})
    assert r.status_code == 200
    assert r.json()["token"]


def test_token_expires_and_is_pruned(env):
    s, client = env
    key = s.new_key(expiry_secs=600)
    tok = client.post("/login", json={"pin": key}).json()["token"]

    # live token passes auth
    assert client.post("/api/revoke-devices",
                       headers={"Authorization": f"Bearer {tok}"}).status_code != 401

    # force the deadline into the past → next check 401s and prunes state
    s._token_expiry[tok] = time.time() - 1
    r = client.post("/api/revoke-devices",
                    headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 401
    assert tok not in s._tokens
    assert tok not in s._token_keys
    assert tok not in s._token_expiry


def test_one_time_key_is_consumed(env):
    s, client = env
    key = s.new_key(expiry_secs=600)
    assert client.post("/login", json={"pin": key}).status_code == 200
    # replaying the same key fails (one-time use) and counts as a miss
    assert client.post("/login", json={"pin": key}).status_code == 401


def test_auto_login_locked_out(env):
    s, client = env
    for _ in range(5):
        client.get("/auto-login", params={"key": "GUESS0"})
    r = client.get("/auto-login", params={"key": "GUESS0"})
    assert r.status_code == 429
