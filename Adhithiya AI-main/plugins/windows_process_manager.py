"""Inspect running Windows processes and safely terminate a selected process."""

from . import _windows as windows
from ._common import confirmed, finish, text_value

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_process_manager",
    "description": (
        "Show the highest-memory Windows processes, request a normal window close, "
        "or force-terminate a selected process by exact PID and name. Both close "
        "actions require confirmed=true; force termination can discard unsaved work."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "list, close, or force_terminate (default list).",
            },
            "limit": {
                "type": "INTEGER",
                "description": "Number of top memory processes to list, from 1 to 20.",
            },
            "pid": {
                "type": "INTEGER",
                "description": "Exact process ID to terminate.",
            },
            "process_name": {
                "type": "STRING",
                "description": "Exact process name shown in the process listing.",
            },
            "confirmed": {
                "type": "BOOLEAN",
                "description": "Confirm closing or force-terminating this exact process.",
            },
        },
        "required": [],
    },
}

_PROTECTED_NAMES = {
    "csrss.exe", "lsass.exe", "services.exe", "smss.exe",
    "system", "system idle process", "wininit.exe", "winlogon.exe",
}


def _psutil():
    try:
        import psutil
    except ImportError as exc:
        raise windows.WindowsPluginError(
            "Windows process management needs the psutil package."
        ) from exc
    return psutil


def _list_processes(limit: int) -> str:
    if not 1 <= limit <= 20:
        return "Choose a process-list limit from 1 to 20."
    try:
        from actions.system_monitor import get_top_memory_processes
        processes = get_top_memory_processes(limit=limit)
    except Exception as exc:
        raise windows.WindowsPluginError(f"Could not list Windows processes: {exc}") from exc
    if not processes:
        return "No accessible Windows processes were found."
    rows = [
        f"{item['name']} (PID {item['pid']}) — {item['memory_mb']:.1f} MB"
        for item in processes
    ]
    return "Top processes by memory:\n" + "\n".join(rows)


def _process_target(pid, expected_name: str):
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 4:
        return None, "Provide a valid non-system process PID from the process listing."
    if not expected_name:
        return None, "Provide the exact process_name shown in the process listing."
    psutil = _psutil()
    try:
        if pid == psutil.Process().pid:
            return None, "The assistant's own process cannot be closed by this plugin."
        process = psutil.Process(pid)
        actual_name = process.name()
        if actual_name.casefold() != expected_name.casefold():
            return None, (
                f"PID {pid} now belongs to '{actual_name}', not '{expected_name}'. "
                "List processes again and confirm the current target."
            )
        if actual_name.casefold() in _PROTECTED_NAMES:
            return None, f"Refusing to close protected Windows process '{actual_name}'."
        return process, ""
    except psutil.NoSuchProcess:
        return None, f"Process PID {pid} is no longer running."
    except psutil.AccessDenied as exc:
        raise windows.WindowsPluginError(
            f"Windows denied access to process PID {pid}."
        ) from exc
    except windows.WindowsPluginError:
        raise
    except Exception as exc:
        raise windows.WindowsPluginError(
            f"Could not inspect process PID {pid}: {exc}"
        ) from exc


def _close_process(pid, expected_name: str, is_confirmed: bool) -> str:
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 4:
        return "Provide a valid non-system process PID from the process listing."
    if not expected_name:
        return "Provide the exact process_name shown in the process listing."
    if not is_confirmed:
        return (
            f"Confirm asking '{expected_name}' (PID {pid}) to close with "
            "confirmed=true. The app may prompt you to save unsaved work."
        )
    process, error = _process_target(pid, expected_name)
    if error:
        return error

    posted = windows.request_process_close(pid)
    if not posted:
        return (
            f"No visible window was found for '{expected_name}' (PID {pid}); "
            "nothing was closed. Use force_terminate only if you intend to stop it."
        )
    psutil = _psutil()
    try:
        process.wait(timeout=5)
        return f"'{expected_name}' (PID {pid}) closed normally."
    except psutil.TimeoutExpired:
        return (
            f"Windows asked '{expected_name}' (PID {pid}) to close, but it is still running. "
            "Use action force_terminate only if you accept losing unsaved work."
        )
    except psutil.NoSuchProcess:
        return f"'{expected_name}' (PID {pid}) closed normally."
    except psutil.AccessDenied as exc:
        raise windows.WindowsPluginError(
            f"Windows denied access while waiting for PID {pid} to close."
        ) from exc


def _force_terminate_process(pid, expected_name: str, is_confirmed: bool) -> str:
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 4:
        return "Provide a valid non-system process PID from the process listing."
    if not expected_name:
        return "Provide the exact process_name shown in the process listing."
    if not is_confirmed:
        return (
            f"Force-terminating '{expected_name}' (PID {pid}) can discard unsaved work. "
            "Confirm this exact process with confirmed=true."
        )
    process, error = _process_target(pid, expected_name)
    if error:
        return error
    psutil = _psutil()
    try:
        process.kill()
        process.wait(timeout=3)
        return f"Force-terminated '{expected_name}' (PID {pid})."
    except psutil.NoSuchProcess:
        return f"Process PID {pid} is no longer running."
    except psutil.AccessDenied as exc:
        raise windows.WindowsPluginError(
            f"Windows denied permission to terminate PID {pid}."
        ) from exc
    except psutil.TimeoutExpired:
        return f"'{expected_name}' (PID {pid}) is still running after termination was requested."
    except Exception as exc:
        raise windows.WindowsPluginError(
            f"Could not force-terminate PID {pid}: {exc}"
        ) from exc


def run(parameters: dict, player=None, session_memory=None) -> str:
    parameters = parameters if isinstance(parameters, dict) else {}
    if not windows.is_windows():
        return finish(player, "Windows process management is available on Windows only.")

    action = text_value(parameters, "action", "list").lower()
    try:
        if action == "list":
            limit = parameters.get("limit", 10)
            if isinstance(limit, bool) or not isinstance(limit, int):
                result = "Process-list limit must be a whole number from 1 to 20."
            else:
                result = _list_processes(limit)
        elif action == "close":
            result = _close_process(
                parameters.get("pid"),
                text_value(parameters, "process_name"),
                confirmed(parameters),
            )
        elif action == "force_terminate":
            result = _force_terminate_process(
                parameters.get("pid"),
                text_value(parameters, "process_name"),
                confirmed(parameters),
            )
        else:
            result = "Use process action list, close, or force_terminate."
        return finish(player, result)
    except windows.WindowsPluginError as exc:
        return finish(player, f"windows_process_manager failed: {exc}")
