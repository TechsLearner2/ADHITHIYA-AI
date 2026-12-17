"""LLM-assisted consolidation: gated, validated, exception-safe."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import llm  # noqa: E402
from memory import self_learning as sl  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LEARNED_PATH", tmp_path / "learned.json")
    return tmp_path


def _seed_two_proven():
    sl._save_json(sl.LEARNED_PATH, {
        "tool_a": {"issues": [{
            "guidance": "Restart the Ollama service, then retry the request.",
            "confirmed": 3, "applied": 4, "missed": 0, "support": 4,
            "updated": "2026-12-01", "log": [],
        }], "updated": "2026-12-01"},
        "tool_b": {"issues": [{
            "guidance": "restart ollama service and retry the request",
            "confirmed": 2, "applied": 2, "missed": 0, "support": 2,
            "updated": "2026-12-02", "log": [],
        }], "updated": "2026-12-02"},
    })


def test_merges_proven_duplicates(monkeypatch):
    _seed_two_proven()
    calls = []

    def fake_chat(messages, tools=None, max_tokens=None, temp=None):
        calls.append(messages)
        return {"text": json.dumps({"merges": [{
            "keep": 1, "drop": [2],
            "guidance": "Restart the Ollama service, then retry once.",
        }]})}

    monkeypatch.setattr(llm, "chat", fake_chat)
    out = sl.consolidate_learned_llm(force=True)

    assert "merged 1 duplicate" in out
    assert len(calls) == 1
    data = sl._load()
    kept = data["tool_a"]["issues"][0]
    assert "retry once" in kept["guidance"]
    assert kept["confirmed"] == 2            # min of the merged pair
    assert kept["applied"] == 6              # sum
    assert data["tool_b"]["issues"] == []    # folded into tool_a's note
    assert data["_meta"]["llm_consolidated_at"]
    # cooldown: a second (non-forced) pass must not call the model again
    assert sl.consolidate_learned_llm() == ""
    assert len(calls) == 1


def test_needs_two_proven_fixes(monkeypatch):
    sl._save_json(sl.LEARNED_PATH, {"tool_a": {"issues": [{
        "guidance": "only one proven fix here", "confirmed": 5,
        "applied": 5, "missed": 0, "updated": "2026-12-01",
    }], "updated": "2026-12-01"}})
    calls = []
    monkeypatch.setattr(llm, "chat",
                        lambda *a, **k: calls.append(1) or {"text": "{}"})
    assert sl.consolidate_learned_llm(force=True) == ""
    assert calls == []


def test_bad_json_changes_nothing(monkeypatch):
    _seed_two_proven()
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"text": "sorry, no"})
    before = sl.LEARNED_PATH.read_text(encoding="utf-8")
    assert sl.consolidate_learned_llm(force=True) == ""
    after_data = sl._load()
    assert len(after_data["tool_a"]["issues"]) == 1
    assert len(after_data["tool_b"]["issues"]) == 1
    # cooldown still consumed (persisted) to avoid a startup retry storm
    assert after_data["_meta"]["llm_consolidated_at"]
    assert json.loads(before)  # sanity: seed was valid json


def test_model_exception_is_safe(monkeypatch):
    _seed_two_proven()

    def boom(*a, **k):
        raise RuntimeError("gateway down")

    monkeypatch.setattr(llm, "chat", boom)
    assert sl.consolidate_learned_llm(force=True) == ""
    data = sl._load()
    assert len(data["tool_a"]["issues"]) == 1
    assert len(data["tool_b"]["issues"]) == 1


def test_invalid_merge_indices_ignored(monkeypatch):
    _seed_two_proven()
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"text": json.dumps(
        {"merges": [{"keep": 99, "drop": [1], "guidance": "x" * 10}]})})
    assert sl.consolidate_learned_llm(force=True) == ""
    data = sl._load()
    assert len(data["tool_a"]["issues"]) == 1
    assert len(data["tool_b"]["issues"]) == 1


def test_mechanical_pass_preserves_meta():
    _seed_two_proven()
    sl._save_json(sl.LEARNED_PATH, dict(
        sl._load(), _meta={"llm_consolidated_at": "2026-12-17"}))
    stats = sl.consolidate_learned()
    assert sl._load().get("_meta", {}).get("llm_consolidated_at")
    assert stats["tools"] == 2
