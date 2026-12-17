"""Best-effort Windows Focus Assist / Do not disturb toggle."""

from . import _windows as windows
from ._common import (
    confirmed,
    finish,
    text_value,
)

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_focus",
    "description": (
        "Toggle Windows Focus Assist / Do not disturb through Quick Settings UI "
        "automation. Requires confirmed=true and pywinauto; may depend on the "
        "Windows UI version."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "toggle (default toggle)."},
            "confirmed": {"type": "BOOLEAN", "description": "Confirm toggling Focus."},
        },
        "required": [],
    },
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    parameters = parameters if isinstance(parameters, dict) else {}
    action = text_value(parameters, "action", "toggle").lower()
    if action != "toggle":
        return finish(player, "Use focus action toggle.")
    if not confirmed(parameters):
        return finish(player, "Please confirm before toggling Focus.")
    if windows.is_windows():
        try:
            windows.toggle_focus_assist()
            return finish(player, "Toggled Windows Focus Assist / Do not disturb.")
        except windows.WindowsPluginError as exc:
            return finish(player, f"windows_focus failed: {exc}")
    return finish(player, "Windows Focus Assist is available on Windows only.")
