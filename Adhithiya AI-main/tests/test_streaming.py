"""Streaming chat, live partials, sentence TTS, phone stop (Batch G)."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import llm  # noqa: E402
from main import _split_for_tts  # noqa: E402


class _FakeCompletions:
    """OpenAI-style streaming endpoint over a scripted chunk list."""

    def __init__(self, chunks, raise_exc=None):
        self._chunks = chunks
        self._raise = raise_exc

    def create(self, **kwargs):
        assert kwargs.get("stream") is True, "chat_stream must stream"
        if self._raise:
            raise self._raise

        def _iter():
            for c in self._chunks:
                yield c
        return _iter()


def _delta_chunk(content=None, tool_calls=None):
    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta)])


def test_chat_stream_yields_deltas_then_final(monkeypatch):
    monkeypatch.setattr(llm, "_client", lambda: SimpleNamespace(
        chat=SimpleNamespace(completions=_FakeCompletions([
            _delta_chunk("Hel"), _delta_chunk("lo"), _delta_chunk("!"),
        ]))))
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    parts = list(llm.chat_stream([{"role": "user", "content": "hi"}]))
    deltas = [p["delta"] for p in parts if "delta" in p]
    finals = [p for p in parts if "text" in p]
    assert "".join(deltas) == "Hello!"
    assert len(finals) == 1
    assert finals[0]["text"] == "Hello!"
    assert finals[0]["tool_calls"] == []


def test_chat_stream_assembles_tool_calls(monkeypatch):
    tc1 = SimpleNamespace(index=0, id="call_1",
                          function=SimpleNamespace(name="get_time",
                                                   arguments=None))
    tc2 = SimpleNamespace(index=0, id=None, function=SimpleNamespace(
        name=None, arguments='{"tz": "UTC"}'))
    monkeypatch.setattr(llm, "_client", lambda: SimpleNamespace(
        chat=SimpleNamespace(completions=_FakeCompletions([
            _delta_chunk(tool_calls=[tc1]),
            _delta_chunk(tool_calls=[tc2]),
        ]))))
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    parts = list(llm.chat_stream(
        [{"role": "user", "content": "hi"}], tools=[{"type": "function"}]))
    final = [p for p in parts if "text" in p][0]
    assert final["tool_calls"] == [
        {"id": "call_1", "name": "get_time", "arguments": {"tz": "UTC"}}]


def test_chat_stream_falls_back_to_chat(monkeypatch):
    def _boom(**kwargs):
        raise ConnectionError("no stream")
    monkeypatch.setattr(llm, "_client", lambda: SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_boom))))
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    monkeypatch.setattr(llm, "chat",
                        lambda *a, **k: {"text": "fallback", "tool_calls": []})
    parts = list(llm.chat_stream([{"role": "user", "content": "hi"}]))
    # no deltas — exactly one authoritative final from chat()
    assert parts == [{"text": "fallback", "tool_calls": []}]


def test_chat_stream_midstream_failure_recovers(monkeypatch):
    """Deltas already shown must not corrupt the authoritative final."""
    def _gen():
        yield _delta_chunk("partial ans")
        raise ConnectionError("dropped")
    monkeypatch.setattr(llm, "_client", lambda: SimpleNamespace(
        chat=SimpleNamespace(completions=_FakeCompletions([], ))))
    # create() returns our failing generator
    monkeypatch.setattr(
        llm, "_client", lambda: SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(
                create=lambda **k: _gen()))))
    monkeypatch.setattr(llm, "_chat_models", lambda: ["m1"])
    monkeypatch.setattr(llm, "chat",
                        lambda *a, **k: {"text": "full answer", "tool_calls": []})
    parts = list(llm.chat_stream([{"role": "user", "content": "hi"}]))
    assert parts[-1] == {"text": "full answer", "tool_calls": []}


def test_split_for_tts():
    assert _split_for_tts("One. Two! Three?") == ["One.", "Two!", "Three?"]
    assert _split_for_tts("no punctuation at all") == ["no punctuation at all"]
    assert _split_for_tts("") == [""]
    # long single sentence stays whole (internal chunking handles it)
    long = "word " * 300
    assert _split_for_tts(long.strip()) == [long.strip()]


def test_stream_chat_once_returns_final_and_clears(monkeypatch):
    from main import AdhithiyaAssistant

    class FakeDash:
        def __init__(self):
            self.got = []

        async def broadcast(self, payload):
            self.got.append(payload)

    async def scenario():
        a = AdhithiyaAssistant.__new__(AdhithiyaAssistant)
        a._loop = asyncio.get_running_loop()
        a._dashboard = FakeDash()
        monkeypatch.setattr(
            llm, "chat_stream",
            lambda *x, **k: iter([{"delta": "Hi "}, {"delta": "there"},
                                  {"text": "Hi there", "tool_calls": []}]))
        out = a._stream_chat_once([{"role": "user", "content": "x"}], None)
        await asyncio.sleep(0.05)      # let scheduled broadcasts run
        return out, a._dashboard.got

    out, got = asyncio.run(scenario())
    assert out["text"] == "Hi there"
    partials = [g for g in got if g.get("type") == "partial"]
    assert partials, "live partials must reach the dashboard"
    assert partials[-1]["text"] == "", "bubble cleared before the final log"


def test_stream_chat_once_tool_calls_keep_bubble(monkeypatch):
    from main import AdhithiyaAssistant

    class FakeDash:
        def __init__(self):
            self.got = []

        async def broadcast(self, payload):
            self.got.append(payload)

    async def scenario():
        a = AdhithiyaAssistant.__new__(AdhithiyaAssistant)
        a._loop = asyncio.get_running_loop()
        a._dashboard = FakeDash()
        monkeypatch.setattr(
            llm, "chat_stream",
            lambda *x, **k: iter([
                {"delta": "searching"},
                {"text": "", "tool_calls": [
                    {"id": "c1", "name": "web_search",
                     "arguments": {"q": "x"}}]}]))
        out = a._stream_chat_once([{"role": "user", "content": "x"}],
                                  [{"type": "function"}])
        await asyncio.sleep(0.05)
        return out, a._dashboard.got

    out, got = asyncio.run(scenario())
    assert out["tool_calls"][0]["name"] == "web_search"
    # no empty-clear between tool iterations
    assert not [g for g in got
                if g.get("type") == "partial" and g.get("text") == ""]


def test_phone_stop_callback_invoked():
    from dashboard.server import DashboardServer
    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {"t"}
    server._token_expiry = {"t": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    server._wake_callback = None
    server._stop_callback = None
    server._connect_callback = None
    server._clients = set()
    server._command_queue = asyncio.Queue()
    server._history = []
    hits = []
    server.set_stop_callback(lambda: hits.append("stop"))
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    client = TestClient(app)
    with client.websocket_connect("/ws?token=t") as ws:
        ws.send_json({"type": "stop"})
        ws.send_json({"type": "command", "text": ""})   # keep the loop alive
    assert hits == ["stop"]


def test_main_wires_stream_state_and_sentences():
    src = (Path(__file__).resolve().parent.parent / "main.py").read_text(
        encoding="utf-8")
    assert '"state", "state": "thinking"' in src          # B6 thinking
    assert '"speaking" if value else "idle"' in src       # B6 speaking/idle
    assert "for sentence in _split_for_tts(text):" in src  # A1 sentences
    assert "set_stop_callback(self.interrupt)" in src      # B3 wiring
    # the tool loop must stream, not block on a single chat() call
    assert "self._stream_chat_once" in src


def test_app_html_has_partial_state_stop():
    src = (Path(__file__).resolve().parent.parent / "dashboard/static"
           / "app.html").read_text(encoding="utf-8")
    assert "m.type === 'partial'" in src
    assert "m.type === 'state'" in src
    assert "doStop()" in src
    assert "type: 'stop'" in src or 'type: "stop"' in src
