"""Capture a confirmed desktop screenshot to the user's Desktop."""

from datetime import datetime
from pathlib import Path

from . import _windows as windows
from ._common import confirmed, finish

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_screenshot",
    "description": (
        "Capture the Windows screen to the Desktop with a timestamped PNG. "
        "Requires confirmed=true."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "confirmed": {"type": "BOOLEAN", "description": "Confirm taking a screenshot."},
        },
        "required": [],
    },
}


def _windows_screenshot(path: Path) -> None:
    try:
        from PIL import ImageGrab
    except ImportError as exc:
        raise windows.WindowsPluginError("Windows screenshots need the Pillow package.") from exc
    try:
        image = ImageGrab.grab(all_screens=True)
        image.save(path, format="PNG")
    except Exception as exc:
        raise windows.WindowsPluginError(f"Could not capture the Windows desktop: {exc}") from exc


def run(parameters: dict, player=None, session_memory=None) -> str:
    parameters = parameters if isinstance(parameters, dict) else {}
    if not confirmed(parameters):
        return finish(player, "Please confirm before taking a screenshot.")
    if not windows.is_windows():
        return finish(player, "Windows screenshots are available on Windows only.")
    desktop = Path.home() / "Desktop"
    if not desktop.is_dir():
        return finish(player, "The Desktop folder was not found.")
    filename = f"Screenshot-{datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    path = desktop / filename
    try:
        _windows_screenshot(path)
        return finish(player, f"Saved screenshot to Desktop as {filename}.")
    except windows.WindowsPluginError as exc:
        return finish(player, f"windows_screenshot failed: {exc}")
