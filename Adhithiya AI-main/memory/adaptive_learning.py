"""Small local adaptive-learning layer for explicit feedback and tool outcomes."""

from __future__ import annotations

import re
from datetime import datetime

from .memory_manager import load_memory, save_memory

_TEACHING_PATTERNS = (
    re.compile(r"^\s*(?:no|actually|correction|wrong)[,:]?\s+(.+)$", re.I),
    re.compile(r"^\s*(?:always|never|i prefer|please remember)\s+(.+)$", re.I),
)


def _entry(value: str, score: int = 1) -> dict:
    return {
        "value": value[:380],
        "score": score,
        "updated": datetime.now().strftime("%Y-%m-%d"),
    }


def learn_from_user_text(text: str) -> bool:
    """Persist only explicit corrections/preferences; return whether learned."""
    if not isinstance(text, str):
        return False
    for pattern in _TEACHING_PATTERNS:
        match = pattern.match(text)
        if match:
            value = match.group(1).strip()
            if len(value) < 4:
                return False
            memory = load_memory()
            learning = memory.setdefault("learning", {})
            key = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")[:60]
            learning[key or "instruction"] = _entry(value)
            save_memory(memory)
            return True
    return False


def record_tool_outcome(tool_name: str, success: bool) -> None:
    """Track lightweight tool reliability locally without storing user content."""
    if not tool_name:
        return
    memory = load_memory()
    learning = memory.setdefault("learning", {})
    key = f"tool_{tool_name}"
    current = learning.get(key, {})
    runs = int(current.get("runs", 0)) + 1
    successes = int(current.get("successes", 0)) + int(success)
    learning[key] = {
        "value": f"{successes}/{runs} successful",
        "runs": runs,
        "successes": successes,
        "updated": datetime.now().strftime("%Y-%m-%d"),
    }
    save_memory(memory)


def format_tool_stats_for_prompt(memory: dict | None) -> str:
    """Surface measured per-tool reliability to the model.

    record_tool_outcome already tracks runs/successes but the counters were
    never shown — the model couldn't know a tool is flaky. Only tools with
    ≥3 runs and a <70% success rate are flagged (low-noise signal).
    """
    if not memory or not isinstance(memory.get("learning"), dict):
        return ""
    rows = []
    for key, item in memory["learning"].items():
        if not key.startswith("tool_") or not isinstance(item, dict):
            continue
        try:
            runs = int(item.get("runs", 0))
            successes = int(item.get("successes", 0))
        except (TypeError, ValueError):
            continue
        if runs < 3:
            continue
        rate = successes / runs
        if rate >= 0.7:
            continue
        rows.append(f"- {key[5:]}: {successes}/{runs} successful "
                    f"({rate:.0%})")
    if not rows:
        return ""
    return (
        "[TOOL RELIABILITY — measured outcomes on this install; a low rate "
        "means warn the user before relying on it or prefer another "
        "approach]\n" + "\n".join(rows[:8]) + "\n"
    )


def format_learning_for_prompt(memory: dict | None) -> str:
    if not memory or not isinstance(memory.get("learning"), dict):
        return ""
    entries = []
    for key, item in memory["learning"].items():
        if not isinstance(item, dict) or not item.get("value"):
            continue
        if key.startswith("tool_"):
            continue
        entries.append(f"- {item['value']}")
    if not entries:
        return ""
    return (
        "[LEARNED USER GUIDANCE — follow when relevant, never recite]\n"
        + "\n".join(entries[-10:])
        + "\n"
    )
