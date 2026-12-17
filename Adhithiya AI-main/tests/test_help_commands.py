"""/help — discoverability for the local text commands."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    import main
except Exception as e:      # noqa: BLE001
    pytest.skip(f"main not importable: {e}", allow_module_level=True)


def _assistant():
    a = main.AdhithiyaAssistant.__new__(main.AdhithiyaAssistant)
    logs: list[str] = []
    spoken: list[str] = []
    a.ui = SimpleNamespace(write_log=logs.append)
    a.speak = spoken.append
    a._loop = object()          # truthy — commands run before any loop use
    return a, logs, spoken


def test_help_lists_local_commands():
    a, logs, spoken = _assistant()
    a._on_text_command("/help")
    assert len(spoken) == 1
    text = spoken[0]
    for needle in ("learned", "agent status", "agent plan", "chat brain"):
        assert needle in text, needle
    assert any(line.startswith("[Help]") for line in logs)


def test_help_aliases():
    for alias in ("/commands", "/?"):
        a, _logs, spoken = _assistant()
        a._on_text_command(alias)
        assert spoken, alias


def test_help_does_not_consume_other_commands():
    """The /learned path must still work after /help is added."""
    a, logs, spoken = _assistant()
    a._on_text_command("/learned")
    assert spoken and "fix" in spoken[0].lower()
    assert not any(line.startswith("[Help]") for line in logs)
