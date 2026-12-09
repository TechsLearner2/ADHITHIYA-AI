"""Windows system volume and settings launcher."""

import math

from . import _windows as windows

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_system_control",
    "description": (
        "Set system output volume or open a sound, display, network, Bluetooth, "
        "or security settings pane on Windows. Volume control uses pycaw; setting "
        "panes are chosen from a fixed allowlist."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["set_volume", "open_setting_pane"],
                "description": "The type of system command to execute."
            },
            "volume_level": {
                "type": "INTEGER",
                "description": "Volume level from 0 to 100 (used when action is 'set_volume')."
            },
            "setting_pane": {
                "type": "STRING",
                "enum": ["sound", "displays", "network", "bluetooth", "security"],
                "description": "Which settings pane to open (used when action is 'open_setting_pane')."
            }
        },
        "required": ["action"]
    }
}

_WINDOWS_PANES = {
    "sound": "ms-settings:sound",
    "displays": "ms-settings:display",
    "network": "ms-settings:network-status",
    "bluetooth": "ms-settings:bluetooth",
    "security": "ms-settings:windowsdefender",
}


def _volume(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return max(0, min(100, int(value)))


def run(action, volume_level=None, setting_pane=None):
    """Run one allowlisted system action using the host platform's API."""
    if isinstance(action, dict):
        params = action
        action = params.get("action", "")
        volume_level = params.get("volume_level", volume_level)
        setting_pane = params.get("setting_pane", setting_pane)
    if not isinstance(action, str):
        return "Invalid action provided."
    action = action.strip().lower()

    if not windows.is_windows():
        return "Windows system controls are available on Windows only."
    if action == "set_volume":
        volume = _volume(volume_level)
        if volume is None:
            return "Please specify a volume level between 0 and 100."
        try:
            windows.set_master_volume(volume)
            return f"System volume set to {volume}%."
        except windows.WindowsPluginError as exc:
            return f"Failed to set Windows volume: {exc}"
    if action == "open_setting_pane":
        pane = setting_pane.strip().lower() if isinstance(setting_pane, str) else ""
        uri = _WINDOWS_PANES.get(pane)
        if not uri:
            return "Choose a settings pane: sound, displays, network, bluetooth, or security."
        try:
            windows.open_settings(uri)
            return f"Opened the Windows {pane} settings page."
        except windows.WindowsPluginError as exc:
            return f"Failed to open Windows settings: {exc}"
    return "Invalid action provided."
