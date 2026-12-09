"""Launch allowlisted apps or system actions on an Infinix Android phone from Windows."""

from . import _windows as windows

PLUGIN = {
    "platforms": ["Windows"],
    "name": "phone_launcher",
    "description": (
        "Launch an allowlisted app or system action on the connected Infinix phone "
        "using Android Debug Bridge (ADB). USB or wireless debugging must be enabled. "
        "Provide device_serial if multiple phones are connected."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "target": {
                "type": "STRING",
                "enum": ["youtube", "whatsapp", "camera", "settings", "chrome", "lock_screen", "home_screen"],
                "description": "The target app or system command to execute on the phone."
            },
            "device_serial": {
                "type": "STRING",
                "description": "Optional ADB serial when more than one Android device is connected."
            },
        },
        "required": ["target"]
    }
}

COMMAND_INDEX = {
    "youtube": 0,
    "whatsapp": 1,
    "camera": 2,
    "settings": 3,
    "chrome": 4,
    "lock_screen": 5,
    "home_screen": 6
}

_ANDROID_PACKAGES = {
    "youtube": "com.google.android.youtube",
    "whatsapp": "com.whatsapp",
    "chrome": "com.android.chrome",
}

_ANDROID_INTENTS = {
    "camera": ["shell", "am", "start", "-a", "android.media.action.STILL_IMAGE_CAMERA"],
    "settings": ["shell", "am", "start", "-a", "android.settings.SETTINGS"],
    "lock_screen": ["shell", "input", "keyevent", "KEYCODE_SLEEP"],
    "home_screen": ["shell", "input", "keyevent", "KEYCODE_HOME"],
}


def _launch_android(target: str, device_serial: str) -> str:
    if target in _ANDROID_PACKAGES:
        package = _ANDROID_PACKAGES[target]
        command = [
            "shell", "am", "start", "-a", "android.intent.action.MAIN",
            "-c", "android.intent.category.LAUNCHER", "-p", package,
        ]
    else:
        command = _ANDROID_INTENTS[target]
    output = windows.run_adb(command, serial=device_serial, timeout=20)
    if output.strip():
        return f"ADB requested '{target}' on the connected Android phone.\n{output[:500]}"
    return f"ADB requested '{target}' on the connected Android phone."


def run(target, device_serial=""):
    """Run one preset Android action through Windows ADB."""
    if isinstance(target, dict):
        params = target
        target = params.get("target", "")
        device_serial = params.get("device_serial", device_serial) or ""
    if not isinstance(target, str):
        return f"Target '{target}' is not configured."
    target = target.strip().lower()
    if target not in COMMAND_INDEX:
        return f"Target '{target}' is not configured."

    if windows.is_windows():
        try:
            return _launch_android(target, str(device_serial or "").strip())
        except windows.WindowsPluginError as exc:
            return f"Failed to run phone command: {exc}"
    return "Android app launching through ADB is available on Windows only."
