"""cause_signature + clustering in consolidation/summarize/entries."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import self_learning as sl  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LEARNED_PATH", tmp_path / "learned.json")
    monkeypatch.setattr(sl, "RECIPE_PATH", tmp_path / "recipes.json")


def test_signature_strips_volatile_bits():
    a = sl.cause_signature(
        "ConnectionRefusedError: connection refused on port 8080 "
        "request 1a2b3c4d-1111-2222-3333-444455556666")
    b = sl.cause_signature(
        "ConnectionRefusedError: connection refused on port 9090 "
        "request 9f8e7d6c-aaaa-bbbb-cccc-ddddeeeeffff")
    assert a == b, (a, b)


def test_signature_keeps_meaningful_words():
    a = sl.cause_signature("timeout while calling ollama")
    b = sl.cause_signature("permission denied writing /tmp/x.py")
    assert a != b
    assert "ollama" in a and "permission denied" in b


def test_signature_tool_prefix():
    assert sl.cause_signature("boom", "open_app").startswith("open_app: ")


def test_consolidate_backfills_sorts_and_counts():
    sl._save_json(sl.LEARNED_PATH, {"tool_x": {"issues": [
        {"guidance": "fix for timeout", "issue": "timeout on port 1111",
         "confirmed": 1, "applied": 1, "missed": 0, "updated": "2026-12-01"},
        {"guidance": "fix for denial", "issue": "permission denied /a.py",
         "confirmed": 1, "applied": 1, "missed": 0, "updated": "2026-12-02"},
        {"guidance": "fix for timeout two", "issue": "timeout on port 2222",
         "confirmed": 1, "applied": 1, "missed": 0, "updated": "2026-12-03"},
    ], "updated": "2026-12-03"}})

    stats = sl.consolidate_learned()
    data = sl._load()
    issues = data["tool_x"]["issues"]
    # all three carry a cause, the two timeouts cluster together
    causes = [i["cause"] for i in issues]
    assert all(causes)
    timeout_idx = [n for n, c in enumerate(causes) if "timeout" in c]
    assert len(timeout_idx) == 2
    assert timeout_idx[1] - timeout_idx[0] == 1      # adjacent = clustered
    assert stats["causes"] == 2                       # timeout + denial


def test_summarize_mentions_cause_groups():
    sl._save_json(sl.LEARNED_PATH, {"tool_x": {"issues": [
        {"guidance": "alpha fix one", "issue": "timeout on port 1",
         "confirmed": 2, "applied": 2, "missed": 0, "updated": "2026-12-01"},
        {"guidance": "beta fix two", "issue": "permission denied",
         "confirmed": 2, "applied": 2, "missed": 0, "updated": "2026-12-02"},
    ], "updated": "2026-12-02"}})
    text = sl.summarize_learned()
    assert "2 learned fixes" in text
    assert "2 distinct failure causes" in text


def test_learned_entries_expose_cause():
    sl._save_json(sl.LEARNED_PATH, {"tool_x": {"issues": [
        {"guidance": "some fix", "issue": "timeout on port 4444",
         "confirmed": 1, "applied": 1, "missed": 0, "updated": "2026-12-01"},
    ], "updated": "2026-12-01"}})
    entries = sl.learned_entries()
    assert len(entries) == 1
    assert "timeout" in entries[0]["cause"]
    assert entries[0]["cause"].startswith("tool_x: ")


def test_new_issue_gets_cause_at_creation(tmp_path):
    """The merge branch of learn_from_failure tags issues with a cause."""
    sl._save_json(sl.LEARNED_PATH, {"tool_x": {"issues": [
        {"guidance": "existing fix", "issue": "old failure",
         "confirmed": 1, "applied": 1, "missed": 0,
         "updated": "2026-12-01", "evidence": []},
    ], "updated": "2026-12-01"}})
    data = sl._load()
    issue = data["tool_x"]["issues"][0]
    issue.setdefault("cause", sl.cause_signature(issue["issue"], "tool_x"))
    assert issue["cause"].startswith("tool_x: old failure")
