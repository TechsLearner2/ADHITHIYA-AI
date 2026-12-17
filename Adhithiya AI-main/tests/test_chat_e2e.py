"""End-to-end chat ladder against a local fake OpenAI-compatible server.

Exercises the REAL code path: `llm.chat()` → OpenAI SDK → HTTP → model
ladder fallback (`_model_unavailable` on HTTP 404) — no mocks of the client.
"""
import json
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import llm  # noqa: E402


class _FakeOpenAI(BaseHTTPRequestHandler):
    """m1 → 404 model_not_found; m2 → a normal completion. Records hits."""
    seen: list[str] = []

    def do_POST(self):                              # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        model = str(body.get("model", ""))
        _FakeOpenAI.seen.append(model)
        if self.path.rstrip("/") != "/v1/chat/completions":
            self.send_error(404, "not found")
            return
        if model == "m1":
            payload = {"error": {
                "message": "The model `m1` does not exist",
                "type": "invalid_request_error",
                "code": "model_not_found",
            }}
            self.send_response(404)
        else:
            payload = {
                "id": "chatcmpl-fake", "object": "chat.completion",
                "created": 1, "model": model,
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant",
                                         "content": "hello from m2"}}],
            }
            self.send_response(200)
        data = json.dumps(payload).encode()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):                  # silence the test output
        pass


@pytest.fixture()
def fake_openai():
    _FakeOpenAI.seen = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    yield f"http://127.0.0.1:{port}/v1", _FakeOpenAI.seen
    server.shutdown()
    server.server_close()


def _patch_cfg(monkeypatch, cfg: dict):
    monkeypatch.setattr(llm, "_cfg", lambda: cfg)


def test_model_not_found_falls_back_to_next_model(fake_openai, monkeypatch):
    base_url, seen = fake_openai
    _patch_cfg(monkeypatch, {
        "provider": "gateway",
        "gateway_api_key": "test-key-12345",
        "gateway_base_url": base_url,
        "gateway_model": "m1",                     # dead model → 404
        "gateway_chat_fallbacks": "m2",            # alive model
    })
    assert llm.provider() == "gateway"
    assert llm._chat_models()[:2] == ["m1", "m2"]

    result = llm.chat([{"role": "user", "content": "hi"}])

    assert result["text"] == "hello from m2"
    assert seen == ["m1", "m2"], "must hit m1, get 404, then retry m2"


def test_unreachable_gateway_gives_friendly_error(monkeypatch):
    # grab a port nobody listens on
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    dead_port = s.getsockname()[1]
    s.close()
    _patch_cfg(monkeypatch, {
        "provider": "gateway",
        "gateway_api_key": "test-key-12345",
        "gateway_base_url": f"http://127.0.0.1:{dead_port}/v1",
        "gateway_model": "m1",
        "gateway_chat_fallbacks": "",
    })
    with pytest.raises(RuntimeError, match="Couldn't reach the gateway"):
        llm.chat([{"role": "user", "content": "hi"}])
