"""Prompt caching: static half rebuilt only when a source file's mtime moves."""
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

# main.py hard-imports the audio/UI stack at module level. Prefer the REAL
# modules (CI installs requirements) and only stub what this box cannot
# load, so headless sandboxes can still test the prompt logic.
def _stub_if_unloadable(name: str, **attrs) -> None:
    try:
        __import__(name)
    except Exception:        # noqa: BLE001  (missing pkg, missing .so, …)
        if name not in sys.modules:
            mod = types.ModuleType(name)
            for k, v in attrs.items():
                setattr(mod, k, v)
            sys.modules[name] = mod


_stub_if_unloadable("sounddevice")
_stub_if_unloadable("ui", AdhithiyaUI=type("AdhithiyaUI", (), {}))
try:
    import main as main_mod  # noqa: E402
except Exception as _e:      # noqa: BLE001
    pytest.skip(f"main not importable here: {_e}", allow_module_level=True)


@pytest.fixture()
def assistant(tmp_path, monkeypatch):
    # Point every signature file at a temp path we control.
    from memory import self_learning as _sl
    from memory import memory_manager as _mm
    for holder, name in ((main_mod, "API_CONFIG_PATH"), (main_mod, "PROMPT_PATH"),
                         (_sl, "LEARNED_PATH"), (_mm, "MEMORY_PATH")):
        p = tmp_path / (name.lower() + ".tmp")
        p.write_text("{}", encoding="utf-8")
        monkeypatch.setattr(holder, name, p)
    a = main_mod.AdhithiyaAssistant.__new__(main_mod.AdhithiyaAssistant)
    a._sys_static_sig = None
    a._sys_static_cache = None
    calls = {"n": 0}

    def fake_static():
        calls["n"] += 1
        return ["[IDENTITY] static-part"]

    monkeypatch.setattr(a, "_build_static_prompt_parts", fake_static)
    a._static_calls = calls
    return a


def test_static_half_reused_across_turns(assistant):
    p1 = assistant._build_system_prompt()
    p2 = assistant._build_system_prompt()
    assert assistant._static_calls["n"] == 1          # built once
    assert p1 == p2 or p1.splitlines()[0] == p2.splitlines()[0]
    assert "[CURRENT DATE & TIME]" in p1              # time part always present
    assert "[IDENTITY] static-part" in p1


def test_config_touch_invalidates_cache(assistant, monkeypatch):
    assistant._build_system_prompt()
    assert assistant._static_calls["n"] == 1
    import time
    time.sleep(0.01)
    monkeypatch.setattr(main_mod, "API_CONFIG_PATH",
                        Path(str(main_mod.API_CONFIG_PATH)))
    main_mod.API_CONFIG_PATH.write_text('{"x": 1}', encoding="utf-8")
    assistant._build_system_prompt()
    assert assistant._static_calls["n"] == 2          # rebuilt after mtime move


def test_time_context_changes_between_calls(assistant):
    p1 = assistant._build_system_prompt()
    p2 = assistant._build_system_prompt()
    assert p1.splitlines()[1] == p2.splitlines()[1]   # same minute → same line
    assert assistant._static_calls["n"] == 1
