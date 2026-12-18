"""Per-stage voice-loop latency (last completed turn).

Best-effort: every call is exception-safe so instrumentation can never
break the conversation. Exposed through /api/health and written to the
rotating log so delay tuning is driven by numbers, not guesses.
"""
from __future__ import annotations

import threading
import time

_lock = threading.Lock()
_pending: dict[str, float] = {}
_last_turn: dict[str, float] = {}


def begin_turn() -> None:
    """Start measuring a new turn (user speech → first audio)."""
    global _pending
    with _lock:
        _pending = {"started_at": time.monotonic()}


def add(stage: str, ms: float) -> None:
    """Accumulate a stage duration (ms) for the current turn."""
    try:
        with _lock:
            if _pending:
                _pending[stage] = _pending.get(stage, 0.0) + float(ms)
    except Exception:            # noqa: BLE001 - metrics never break app
        pass


def since_turn_start() -> float:
    """Milliseconds elapsed since begin_turn (0 if no turn active)."""
    try:
        with _lock:
            started = _pending.get("started_at")
        if started is None:
            return 0.0
        return (time.monotonic() - started) * 1000.0
    except Exception:            # noqa: BLE001
        return 0.0


def finish_turn(extra: dict[str, float] | None = None) -> dict[str, float]:
    """Close the current turn; returns the snapshot (also cached)."""
    global _pending, _last_turn
    try:
        with _lock:
            snap = dict(_pending)
            if extra:
                snap.update(extra)
            snap.pop("started_at", None)
            if snap:
                _last_turn = snap
            _pending = {}
            return dict(_last_turn)
    except Exception:            # noqa: BLE001
        return {}


def snapshot() -> dict[str, float]:
    """Last completed turn's stage timings (ms), rounded for display."""
    try:
        with _lock:
            return {k: round(v, 1) for k, v in _last_turn.items()}
    except Exception:            # noqa: BLE001
        return {}
