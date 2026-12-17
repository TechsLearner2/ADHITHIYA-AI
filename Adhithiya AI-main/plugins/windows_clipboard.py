"""Clipboard read/write on Windows through pyperclip."""

from . import _windows as windows
from ._common import (
    confirmed,
    finish,
    text_value,
)

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_clipboard",
    "description": (
        "Get or set the Windows system clipboard. Use action 'get' for reading "
        "or 'set' with text; setting requires confirmed=true."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "get or set (default get)."},
            "text": {"type": "STRING", "description": "Clipboard text for set."},
            "confirmed": {"type": "BOOLEAN", "description": "Confirm replacing clipboard contents."},
        },
        "required": [],
    },
}


def _windows_clipboard(parameters: dict, action: str) -> str:
    try:
        import pyperclip
    except ImportError as exc:
        raise windows.WindowsPluginError("Windows clipboard access needs the pyperclip package.") from exc
    try:
        if action == "get":
            value = pyperclip.paste()
            if not value:
                return "The clipboard is empty."
            if len(value) > 2000:
                value = value[:2000] + "…"
            return f"Clipboard: {value}"
        if action == "set":
            if not confirmed(parameters):
                return "Please confirm before replacing the clipboard."
            if "text" not in parameters or not isinstance(parameters.get("text"), str):
                return "Please provide clipboard text."
            pyperclip.copy(parameters["text"])
            return "Clipboard updated."
        return "Use clipboard action get or set."
    except Exception as exc:
        raise windows.WindowsPluginError(f"Windows clipboard access failed: {exc}") from exc


def run(parameters: dict, player=None, session_memory=None) -> str:
    parameters = parameters if isinstance(parameters, dict) else {}
    action = text_value(parameters, "action", "get").lower()
    if windows.is_windows():
        try:
            return finish(player, _windows_clipboard(parameters, action))
        except windows.WindowsPluginError as exc:
            return finish(player, f"windows_clipboard failed: {exc}")
    return finish(player, "Windows clipboard access is available on Windows only.")
