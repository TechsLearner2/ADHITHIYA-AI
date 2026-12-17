"""Learned-fix auto-apply: guidance lookup + failure attachment. No network."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import self_learning as sl


def _write_learned(tmp_path, monkeypatch, data):
    p = tmp_path / "learned_procedures.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(sl, "LEARNED_PATH", p)
    return p


_FIXTURE = {
    "brew_plugin": {
        "issues": [
            {
                "issue": "ffmpeg codec error when converting",
                "guidance": "Run `brew install ffmpeg` then retry.",
                "evidence": [
                    {"title": "ffmpeg missing", "url": "https://brew.sh"},
                ],
                "updated": "2026-12-01",
            }
        ],
        "updated": "2026-12-01",
    },
    "legacy_tool": {
        "issues": [{"issue": "x", "guidance": "old unevidenced advice"}],
        "updated": "2026-01-01",
    },
}


def test_find_guidance_matches_tool_and_error(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, _FIXTURE)
    out = sl.find_guidance_for(
        "brew_plugin", "ffmpeg codec error when converting")
    assert "brew install ffmpeg" in out
    assert "https://brew.sh" in out          # sources surfaced to the model


def test_find_guidance_refuses_missing_or_legacy(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, _FIXTURE)
    assert sl.find_guidance_for("unknown_tool", "whatever failed") == ""
    # legacy entries without recorded evidence are never applied
    assert sl.find_guidance_for("legacy_tool", "x failed") == ""
    assert sl.find_guidance_for("bad name!", "x failed") == ""


def test_attach_learned_fix_appends_once_with_retry_instruction(tmp_path,
                                                                monkeypatch):
    _write_learned(tmp_path, monkeypatch, _FIXTURE)
    failed = "brew_plugin failed: ffmpeg codec error when converting"
    out = sl.attach_learned_fix("brew_plugin", failed)
    assert "[LEARNED FIX for 'brew_plugin']" in out
    assert "brew install ffmpeg" in out
    assert "retry the same task ONCE" in out
    assert "WHY the previous attempt failed" in out   # structured reflection
    # never stacks on itself when the retry also fails
    assert sl.attach_learned_fix("brew_plugin", out) == out


def test_attach_skips_gated_and_unknown_tools(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, _FIXTURE)
    gated = "Confirmation required before I can shut down the computer."
    assert sl.attach_learned_fix("brew_plugin", gated) == gated
    assert (sl.attach_learned_fix("nope_tool", "something failed")
            == "something failed")
    assert sl.attach_learned_fix("brew_plugin", "Done.") == "Done."


# ── outcome grading (Reflexion/Voyager verification loop) ────────────────────


def _issue(**kw):
    base = {
        "issue": "codec error when converting",
        "guidance": "Run `brew install ffmpeg` then retry the conversion.",
        "evidence": [{"title": "ffmpeg", "url": "https://brew.sh"}],
        "support": 1, "applied": 0, "confirmed": 0, "missed": 0,
        "log": [], "updated": "2026-12-08",
    }
    base.update(kw)
    return base


def _clean_pending(monkeypatch):
    monkeypatch.setattr(sl, "_pending_fix", {})


def test_outcome_grading_retires_three_strike_fix(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [_issue()]}})
    _clean_pending(monkeypatch)
    for _ in range(3):
        out = sl.attach_learned_fix("t1", "t1 failed: codec error")
        assert "[LEARNED FIX" in out
        sl.note_execution_outcome("t1", False)   # real retry failed again
    data = json.loads((tmp_path / "learned_procedures.json").read_text())
    issue = data["t1"]["issues"][0]
    assert issue["missed"] == 3 and issue["applied"] == 3
    assert len(issue["log"]) == 3
    # retired: never handed out again (anti self-reinforcing-error gate)
    assert sl.find_guidance_for("t1", "codec error") == ""
    assert sl.attach_learned_fix("t1", "t1 failed: codec error") == \
        "t1 failed: codec error"


def test_confirmed_fix_promotes_to_proven(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [_issue()]}})
    _clean_pending(monkeypatch)
    for _ in range(2):
        sl.attach_learned_fix("t1", "t1 failed: codec error")
        sl.note_execution_outcome("t1", True)    # environment says success
    data = json.loads((tmp_path / "learned_procedures.json").read_text())
    issue = data["t1"]["issues"][0]
    assert issue["confirmed"] == 2 and issue["missed"] == 0
    assert issue["log"][-1].endswith("ok")
    # proven fixes are labelled and surfaced first in the prompt block
    block = sl.format_learned_for_prompt()
    assert "PROVEN 2x" in block


def test_pending_survives_neutral_outcome(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [_issue()]}})
    _clean_pending(monkeypatch)
    sl.attach_learned_fix("t1", "t1 failed: codec error")
    sl.note_execution_outcome("t1", None)       # no real attempt (gated)
    sl.note_execution_outcome("t1", True)       # the real run succeeds
    data = json.loads((tmp_path / "learned_procedures.json").read_text())
    assert data["t1"]["issues"][0]["confirmed"] == 1


def test_attach_warns_on_previously_failed_fix(tmp_path, monkeypatch):
    failed = _issue(missed=1, applied=1, log=["2026-12-07 miss"])
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [failed]}})
    _clean_pending(monkeypatch)
    out = sl.attach_learned_fix("t1", "t1 failed: codec error")
    assert "did not work" in out
    assert "2026-12-07 miss" in out            # episodic evidence cited


def test_proven_fix_ranked_over_fresh_one(tmp_path, monkeypatch):
    proven = _issue(guidance="Fix A: `brew install ffmpeg`.",
                    confirmed=3, applied=3)
    fresh = _issue(guidance="Fix B: reinstall the codec converter tool.",
                   updated="2026-12-08")
    _write_learned(tmp_path, monkeypatch,
                   {"t1": {"issues": [fresh, proven]}})
    out = sl.find_guidance_for("t1", "codec error when converting")
    assert out.startswith("Fix A")             # proven beats relevance-similar


def test_legacy_issue_without_counters_still_applies(tmp_path, monkeypatch):
    legacy = {
        "issue": "codec error",
        "guidance": "Run `brew install ffmpeg` then retry.",
        "evidence": [{"title": "t", "url": "https://brew.sh"}],
        "updated": "2026-01-01",
    }
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [legacy]}})
    _clean_pending(monkeypatch)
    out = sl.attach_learned_fix("t1", "t1 failed: codec error")
    assert "[LEARNED FIX" in out                # missing counters → all default


def test_three_strikes_with_a_confirmation_survives(tmp_path, monkeypatch):
    mixed = _issue(missed=3, confirmed=1, applied=4,
                   log=["2026-12-01 miss"] * 3 + ["2026-12-02 ok"])
    _write_learned(tmp_path, monkeypatch, {"t1": {"issues": [mixed]}})
    assert sl.find_guidance_for("t1", "codec error") != ""


def test_learn_merges_near_duplicate_guidance(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, {})
    _clean_pending(monkeypatch)
    snippet = {
        "title": "ffmpeg codec error",
        "body": "brew install ffmpeg fixes the codec error conversion",
        "href": "https://brew.sh/docs",
    }
    monkeypatch.setattr(sl, "_ddg_search", lambda q, max_results= 5: [snippet])
    monkeypatch.setattr(
        sl, "_distill",
        lambda t, e, s, k: "Run `brew install ffmpeg` then retry the conversion.")
    err = "codec error when converting"
    g1 = sl.learn_from_failure("brew_plugin", {}, err, api_key="test-key")
    assert g1
    monkeypatch.setattr(
        sl, "_distill",
        lambda t, e, s, k: "Run `brew install ffmpeg`, then retry the conversion!")
    sl.learn_from_failure("brew_plugin", {}, err, api_key="test-key")

    data = json.loads((tmp_path / "learned_procedures.json").read_text())
    issues = data["brew_plugin"]["issues"]
    assert len(issues) == 1                     # merged, not appended
    assert issues[0]["support"] == 2            # support-conserving consolidation
