"""Session-wide test stubs.

sounddevice and ui.AdhithiyaUI are desktop-only (PyQt6 is broken
headless), but several tests import `main`, which pulls them in at
module level. Stub them ONLY when the real module is unavailable, so a
machine with working audio still exercises the real thing.
"""
import sys
import types
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    import sounddevice  # noqa: F401
except Exception:  # noqa: BLE001
    sys.modules["sounddevice"] = types.ModuleType("sounddevice")

try:
    import ui  # noqa: F401
except Exception:  # noqa: BLE001
    _ui = types.ModuleType("ui")

    class _HeadlessUI:
        def __init__(self, *a, **k):
            pass

        def __getattr__(self, name):
            def _noop(*a, **k):
                return None
            return _noop

    _ui.AdhithiyaUI = _HeadlessUI
    sys.modules["ui"] = _ui
