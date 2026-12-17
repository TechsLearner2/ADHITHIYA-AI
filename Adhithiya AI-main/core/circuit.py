"""Per-tool circuit breaker — stops a flaky tool from death-spiralling.

Design (deliberately simple, no dependencies):
- A failure streak only counts failures that arrive within 60 s of each
  other (a tool that fails once a day never opens its circuit).
- 3 failures in a row → circuit OPEN for 120 s: calls are blocked with a
  friendly message instead of hammering the tool.
- After the cooldown the circuit is HALF-OPEN: exactly one attempt is let
  through (the streak resets first, so one success fully closes it and one
  failure re-opens it after a fresh streak).
"""
import threading
import time

_STREAK_WINDOW = 60.0     # s between failures for them to count as a streak
_FAIL_LIMIT = 3           # failures in a streak → open
_OPEN_COOLDOWN = 120.0    # s an open circuit blocks attempts


class _Breaker:
    __slots__ = ("fails", "last_fail", "opened_at")

    def __init__(self) -> None:
        self.fails = 0
        self.last_fail = 0.0
        self.opened_at = 0.0


_breakers: dict[str, _Breaker] = {}
_lock = threading.Lock()


def record_failure(tool: str, now: float | None = None) -> None:
    """Feed a failed tool execution into the breaker."""
    now = time.monotonic() if now is None else now
    with _lock:
        b = _breakers.setdefault(str(tool), _Breaker())
        if now - b.last_fail > _STREAK_WINDOW:
            b.fails = 0                      # streak expired — start over
        b.fails += 1
        b.last_fail = now
        if b.fails >= _FAIL_LIMIT:
            b.opened_at = now                 # circuit opens now


def record_success(tool: str) -> None:
    """A success fully closes the circuit for this tool."""
    with _lock:
        _breakers.pop(str(tool), None)


def should_block(tool: str, now: float | None = None) -> bool:
    """True when the tool must NOT run right now (circuit open).

    Half-open transition happens inside: once the cooldown has elapsed the
    streak is cleared and this call returns False — letting exactly one
    attempt through before any new failure can re-open the circuit.
    """
    now = time.monotonic() if now is None else now
    with _lock:
        b = _breakers.get(str(tool))
        if b is None or b.fails < _FAIL_LIMIT:
            return False
        if now - b.opened_at >= _OPEN_COOLDOWN:
            b.fails = 0                      # half-open: one probe allowed
            b.opened_at = 0.0
            return False
        return True


def reset(tool: str | None = None) -> None:
    """Test/maintenance hook — clear one tool's or all breakers."""
    with _lock:
        if tool is None:
            _breakers.clear()
        else:
            _breakers.pop(str(tool), None)
