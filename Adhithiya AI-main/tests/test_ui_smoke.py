"""End-to-end browser smoke test for the dashboard.

CI job `ui-smoke` installs playwright + chromium and runs this file.
Locally it skips (importorskip) unless playwright happens to be present.
"""
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

pytest.importorskip("playwright.sync_api",
                    reason="playwright not installed (CI ui-smoke job)")

from playwright.sync_api import sync_playwright  # noqa: E402

SMOKE_TOKEN = "smoke-token"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture()
def dashboard_url():
    import asyncio

    import uvicorn

    from dashboard.server import (UPLOADS_DIR, DashboardServer, _read)

    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {SMOKE_TOKEN}
    server._token_expiry = {SMOKE_TOKEN: 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    server._device_sessions = {}
    server._command_queue = asyncio.Queue()
    server._phone_audio_queue = asyncio.Queue(maxsize=200)
    server._wake_callback = None
    server._connect_callback = None
    server._uploads_dir = UPLOADS_DIR
    server._login_html = _read("login.html")
    server._app_html = _read("app.html")     # the REAL ui under test
    server._ip = "127.0.0.1"
    app = DashboardServer._build_app(server)

    port = _free_port()
    # access logs (info) land in the tee'd CI output → annotations show
    # exactly which requests the browser made and which never arrived
    cfg = uvicorn.Config(app, host="127.0.0.1", port=port,
                         log_level="info")
    srv = uvicorn.Server(cfg)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/login", timeout=0.3)
            break
        except Exception:            # noqa: BLE001 - still starting
            time.sleep(0.1)
    else:
        srv.should_exit = True
        pytest.fail("dashboard server did not start")
    yield base
    srv.should_exit = True
    thread.join(timeout=5)


def test_page_loads_and_learn_panel_opens(dashboard_url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        js_problems: list[str] = []
        page.on("pageerror",
                lambda e: js_problems.append(f"pageerror: {e}"))
        page.on("console", lambda m: js_problems.append(
            f"console.{m.type}: {m.text}") if m.type == "error" else None)

        import time as _time
        t0 = _time.monotonic()

        def _step(name: str) -> None:
            print(f"STEP {name} +{_time.monotonic() - t0:.1f}s",
                  flush=True)

        def _dump(step: str, exc: BaseException) -> None:
            detail = "\n".join(js_problems[:20]) or "(none)"
            pytest.fail(
                f"{step} failed: {exc}\n"
                f"  final URL: {page.url}\n"
                f"  JS/console problems:\n{detail}")

        try:
            # same init as a logged-in device: token before any JS runs
            page.add_init_script(
                f"sessionStorage.setItem('adhithiya_token',"
                f" '{SMOKE_TOKEN}');"
                "sessionStorage.setItem('adhithiya_key', 'smoke-key');")
            _step("launch done")
            page.goto(dashboard_url + "/", wait_until="domcontentloaded",
                      timeout=20000)
            _step("goto done")

            # the assistant chrome renders (composer + status pill)
            page.wait_for_selector("#inp", timeout=15000)
            _step("inp visible")
            page.wait_for_selector("#pill", timeout=5000)
            _step("pill visible")
            # the 🧠 button must be VISIBLE (display:none here once made
            # the whole learned panel unreachable — caught by this test)
            assert page.is_visible("#learn-btn"), \
                "#learn-btn is hidden — panel unreachable"
            _step("learn-btn visible")

            # open the 🧠 learned panel and wait for its list to actually
            # fill (status line, entries, or the empty-state text)
            page.click("#learn-btn", timeout=5000)
            _step("clicked learn-btn")
            page.wait_for_selector("#learn-ov", timeout=5000)
            _step("overlay open")
            page.wait_for_selector("#learn-list", timeout=5000)
            page.wait_for_function(
                "() => { const el = document.getElementById('learn-list');"
                " return el && el.textContent.trim().length > 0; }",
                timeout=10000)
            _step("list filled")
        except Exception as exc:      # noqa: BLE001
            _dump("ui step", exc)
        hard_errors = [p for p in js_problems if p.startswith("pageerror")]
        if hard_errors:
            pytest.fail("Uncaught page errors:\n" +
                        "\n".join(hard_errors[:10]))
        browser.close()
