"""Learning-v3 tests: tool stats, proven recipes, consolidation, curation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from memory import self_learning as sl  # noqa: E402
from memory.adaptive_learning import format_tool_stats_for_prompt  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_learned(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LEARNED_PATH", tmp_path / "learned.json")
    monkeypatch.setattr(sl, "RECIPE_PATH", tmp_path / "recipes.json")
    return tmp_path


# ── #1 tool reliability stats ────────────────────────────────────────────────

class TestToolStats:
    def test_flaky_tool_flagged(self):
        mem = {"learning": {"tool_send_message": {
            "runs": 10, "successes": 4, "updated": "2026-01-01"}}}
        out = format_tool_stats_for_prompt(mem)
        assert "send_message: 4/10" in out and "40%" in out
        assert "TOOL RELIABILITY" in out

    def test_healthy_or_thin_tools_hidden(self):
        mem = {"learning": {
            "tool_open_app": {"runs": 10, "successes": 9},
            "tool_screenshot": {"runs": 2, "successes": 0},
        }}
        out = format_tool_stats_for_prompt(mem)
        assert out == "" or "open_app" not in out
        assert "screenshot" not in out

    def test_no_memory_no_output(self):
        assert format_tool_stats_for_prompt(None) == ""
        assert format_tool_stats_for_prompt({}) == ""


# ── #2 proven recipes ────────────────────────────────────────────────────────

class TestRecipes:
    def test_needs_multi_tool_success(self):
        assert not sl.save_recipe("open the browser", [])
        assert not sl.save_recipe("open the browser", ["open_app"])
        assert sl.save_recipe("open browser and search",
                              ["open_app", "browser_search"])

    def test_duplicate_goal_merges_support(self):
        goal = "download the newest game patch for call of duty"
        sl.save_recipe(goal, ["game_updater", "browser_search"])
        sl.save_recipe(goal, ["game_updater", "browser_search", "file_controller"])
        data = sl._load_json(sl.RECIPE_PATH)
        assert len(data["recipes"]) == 1
        assert data["recipes"][0]["support"] == 2
        assert data["recipes"][0]["tools"][2] == "file_controller"

    def test_prompt_lists_recent_newest_first(self):
        sl.save_recipe("first task flow here", ["open_app", "screenshot"])
        sl.save_recipe("second task flow here", ["open_app", "type_keys"])
        out = sl.format_recipes_for_prompt()
        assert "PROVEN RECIPES" in out
        assert out.index("second task flow") < out.index("first task flow")
        assert "open_app → type_keys" in out

    def test_empty_when_no_recipes(self):
        assert sl.format_recipes_for_prompt() == ""


# ── #3 startup consolidation ─────────────────────────────────────────────────

class TestConsolidation:
    def _write(self, tmp_path, issues):
        sl._save_json(sl.LEARNED_PATH, {"tool_x": {
            "issues": issues, "updated": "2026-01-01"}})

    def test_retired_old_and_stale_dropped_proven_kept(self, tmp_path):
        self._write(tmp_path, [
            {"guidance": "retired old", "confirmed": 0, "missed": 3,
             "applied": 3, "updated": "2025-01-01"},
            {"guidance": "stale never tried", "confirmed": 0, "missed": 0,
             "applied": 0, "updated": "2024-01-01"},
            {"guidance": "proven keeper", "confirmed": 2, "missed": 0,
             "applied": 3, "updated": "2026-01-01"},
        ])
        stats = sl.consolidate_learned()
        data = sl._load()
        kept = [i["guidance"] for i in data["tool_x"]["issues"]]
        assert kept == ["proven keeper"]
        assert stats["dropped"] == 2

    def test_duplicate_guidance_removed(self, tmp_path):
        self._write(tmp_path, [
            {"guidance": "same fix", "confirmed": 1, "missed": 0,
             "applied": 1, "updated": "2026-01-01"},
            {"guidance": "same fix", "confirmed": 1, "missed": 0,
             "applied": 1, "updated": "2026-01-02"},
        ])
        sl.consolidate_learned()
        data = sl._load()
        assert len(data["tool_x"]["issues"]) == 1

    def test_noop_when_empty(self):
        stats = sl.consolidate_learned()
        assert stats == {"tools": 0, "dropped": 0}


# ── #4 dashboard curation helpers ───────────────────────────────────────────

class TestCuration:
    def _seed(self):
        sl._save_json(sl.LEARNED_PATH, {"tool_y": {"issues": [
            {"guidance": "first fix", "confirmed": 2, "missed": 0,
             "updated": "2026-01-01"},
            {"guidance": "second fix", "confirmed": 0, "missed": 3,
             "updated": "2026-01-02"},
        ], "updated": "2026-01-02"}})

    def test_learned_entries_flatten_and_tags(self):
        self._seed()
        entries = sl.learned_entries()
        assert len(entries) == 2
        assert entries[0]["tool"] == "tool_y" and entries[0]["proven"]
        assert entries[1]["retired"]

    def test_delete_entry_and_empty_tool_cleanup(self):
        self._seed()
        assert sl.delete_learned_entry("tool_y", 0)
        assert len(sl.learned_entries()) == 1
        assert sl.delete_learned_entry("tool_y", 0)
        assert sl.learned_entries() == []
        assert "tool_y" not in sl._load()
        assert not sl.delete_learned_entry("tool_y", 0)

    def test_summarize_counts(self):
        self._seed()
        sl.save_recipe("a verified long task", ["open_app", "screenshot"])
        text = sl.summarize_learned()
        assert "2 learned fixes" in text and "1 proven" in text
        assert "1 retired" in text and "1 proven task recipes" in text
