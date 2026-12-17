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
    assert "Retry the same task ONCE" in out
    # never stacks on itself when the retry also fails
    assert sl.attach_learned_fix("brew_plugin", out) == out


def test_attach_skips_gated_and_unknown_tools(tmp_path, monkeypatch):
    _write_learned(tmp_path, monkeypatch, _FIXTURE)
    gated = "Confirmation required before I can shut down the computer."
    assert sl.attach_learned_fix("brew_plugin", gated) == gated
    assert (sl.attach_learned_fix("nope_tool", "something failed")
            == "something failed")
    assert sl.attach_learned_fix("brew_plugin", "Done.") == "Done."
