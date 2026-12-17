"""Circuit breaker: 3 quick failures → cooldown, half-open probe, success."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.circuit import (  # noqa: E402
    record_failure, record_success, should_block, reset,
)


def setup_function(_):
    reset()


def test_opens_after_three_quick_failures():
    t = 1000.0
    record_failure("tool_a", now=t)
    record_failure("tool_a", now=t + 10)
    assert not should_block("tool_a", now=t + 20)      # only 2 so far
    record_failure("tool_a", now=t + 20)
    assert should_block("tool_a", now=t + 30)          # 3 → open
    assert should_block("tool_a", now=t + 100)         # still in cooldown


def test_half_open_probe_after_cooldown():
    t = 2000.0
    for i in range(3):
        record_failure("tool_b", now=t + i * 5)
    assert should_block("tool_b", now=t + 10)
    # cooldown (120s) elapsed → one probe is allowed through
    assert not should_block("tool_b", now=t + 10 + 121)
    # the probe cleared the streak: a single new failure doesn't re-open
    record_failure("tool_b", now=t + 10 + 122)
    assert not should_block("tool_b", now=t + 10 + 123)


def test_success_closes_circuit():
    t = 3000.0
    for i in range(3):
        record_failure("tool_c", now=t + i)
    assert should_block("tool_c", now=t + 10)
    record_success("tool_c")
    assert not should_block("tool_c", now=t + 11)


def test_streak_expires_after_quiet_period():
    t = 4000.0
    record_failure("tool_d", now=t)
    record_failure("tool_d", now=t + 10)
    # 5 minutes of silence — the next failure starts a fresh streak
    record_failure("tool_d", now=t + 310)
    assert not should_block("tool_d", now=t + 311)
    record_failure("tool_d", now=t + 315)
    assert not should_block("tool_d", now=t + 316)     # 2 in new streak
    record_failure("tool_d", now=t + 320)
    assert should_block("tool_d", now=t + 321)         # 3 → open


def test_unknown_tool_never_blocked():
    assert not should_block("never_seen", now=1.0)
