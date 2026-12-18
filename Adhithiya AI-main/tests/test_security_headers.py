"""CSP + security headers on every dashboard response."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture()
def client():
    from dashboard.server import DashboardServer
    server = DashboardServer.__new__(DashboardServer)
    server._tokens = set()
    server._token_expiry = {}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    server._login_html = "<html><body>login</body></html>"
    server._app_html = "<html><body>app</body></html>"
    server._ip = "127.0.0.1"
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    return TestClient(app)


def test_csp_on_html(client):
    r = client.get("/", follow_redirects=False)
    csp = r.headers.get("content-security-policy", "")
    assert "frame-ancestors 'none'" in csp
    assert "default-src 'self'" in csp
    assert "base-uri 'self'" in csp
    assert "connect-src" in csp
    # app.html relies on inline onclick handlers + jsdelivr CryptoJS fallback
    assert "'unsafe-inline'" in csp
    assert "cdn.jsdelivr.net" in csp
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"


def test_csp_on_api_and_login(client):
    for path in ("/login", "/api/health", "/nonexistent-page"):
        r = client.get(path)
        assert "content-security-policy" in r.headers, path
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
