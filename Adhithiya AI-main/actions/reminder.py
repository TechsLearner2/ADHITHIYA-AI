import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape

_CNW: dict = (
    {"creationflags": subprocess.CREATE_NO_WINDOW}
    if platform.system() == "Windows" else {}
)

def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _get_os() -> str:
    _sys = platform.system()
    if _sys == "Darwin":
        return "mac"
    if _sys == "Linux":
        return "linux"
    return "windows"


def _scripts_dir() -> Path:
    d = Path.home() / ".adhithiya" / "reminders"
    legacy = Path.home() / ".jarvis" / "reminders"
    if not d.exists() and legacy.exists():
        try:
            legacy.rename(d)   # one-time migration from the pre-rebrand path
        except OSError:
            pass
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sanitise(text: str, max_len: int = 200) -> str:
    return (
        text.replace("\\", "")
            .replace('"', "")
            .replace("'", "")
            .replace("\n", " ")
            .replace("\r", "")
            .strip()
    )[:max_len]

def _script_interpreter() -> list[str] | None:
    """Command prefix that can run a generated ``.py`` notify script.

    Dev/source runs use the current interpreter (``pythonw`` on Windows so
    no console window pops). A frozen PyInstaller build must NOT use
    ``sys.executable`` — that is ADHITHIYA itself, which would just relaunch
    the app with the script as an ignored argv. Fall back to a real Python
    on PATH; ``None`` means "no interpreter here" → write a native script
    instead (see ``_write_native_script``).
    """
    if not getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        if _get_os() == "windows":
            pythonw = exe.parent / "pythonw.exe"
            if pythonw.exists():
                exe = pythonw
        return [str(exe)]
    import shutil as _sh
    if _get_os() == "windows":
        for name in ("pythonw.exe", "python.exe"):
            found = _sh.which(name)
            if found:
                return [found]
        found = _sh.which("py.exe")   # Python Launcher — needs -3
        if found:
            return [found, "-3"]
    else:
        for name in ("python3", "python"):
            found = _sh.which(name)
            if found:
                return [found]
    return None


def _write_native_script(task_name: str, message: str,
                         os_name: str) -> tuple[list[str], Path]:
    """Interpreter-free notify script for frozen builds on Python-less
    machines: a .vbs (Windows popup) or .sh (osascript / notify-send).

    The message is already sanitised (no quotes/backslashes/newlines), so
    it can be embedded literally. Each script also removes its scheduler
    job and itself after firing.
    """
    d = _scripts_dir()
    if os_name == "windows":
        path = d / f"{task_name}.vbs"
        body = (
            "Set sh = CreateObject(\"WScript.Shell\")\n"
            f"sh.Popup \"{message}\", 30, \"ADHITHIYA Reminder\", 64\n"
            "On Error Resume Next\n"
            f"sh.Run \"schtasks /Delete /TN {task_name} /F\", 0, False\n"
            "CreateObject(\"Scripting.FileSystemObject\")"
            ".DeleteFile WScript.ScriptFullName\n"
        )
        path.write_text(body, encoding="utf-8")
        wscript = shutil.which("wscript.exe") or "wscript.exe"
        return [wscript, str(path)], path

    path = d / f"{task_name}.sh"
    if os_name == "mac":
        body = (
            "#!/bin/sh\n"
            "osascript -e 'display notification \""
            f"{message}"
            "\" with title \"ADHITHIYA Reminder\"'\n"
            f"P=\"$HOME/Library/LaunchAgents/com.adhithiya.reminder.{task_name}.plist\"\n"
            "launchctl unload \"$P\" 2>/dev/null\n"
            "rm -f \"$P\" \"$0\"\n"
        )
    else:  # linux
        body = (
            "#!/bin/sh\n"
            "notify-send --urgency=normal --expire-time=15000 "
            f"'ADHITHIYA Reminder' '{message}'\n"
            "rm -f \"$0\"\n"
        )
    path.write_text(body, encoding="utf-8")
    path.chmod(0o700)
    return ["/bin/sh", str(path)], path


def _write_notify_script(task_name: str, message: str,
                         os_name: str) -> tuple[list[str], Path]:
    """(command prefix, script path) that fires one reminder."""
    interp = _script_interpreter()
    if interp is None:
        return _write_native_script(task_name, message, os_name)
    script_path = _scripts_dir() / f"{task_name}.py"
    msg_literal = json.dumps(message)

    if os_name == "windows":
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="ADHITHIYA Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        from win10toast import ToastNotifier
        ToastNotifier().show_toast("ADHITHIYA Reminder", message, duration=15, threaded=False)
        notified = True
    except Exception:
        pass

if not notified:
    try:
        import subprocess
        subprocess.run(["msg", "*", "/TIME:30", message], check=False)
    except Exception:
        pass

try:
    import winsound
    for freq in [800, 1000, 1200]:
        winsound.Beep(freq, 180)
        import time; time.sleep(0.08)
except Exception:
    pass
"""

    elif os_name == "mac":
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="ADHITHIYA Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        import subprocess
        script = 'display notification "{{}}" with title "ADHITHIYA Reminder"'.format(
            message.replace('"', '')
        )
        subprocess.run(["osascript", "-e", script], check=False)
    except Exception:
        pass
"""

    else:  # linux
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="ADHITHIYA Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        import subprocess
        subprocess.run(
            ["notify-send", "--urgency=normal", "--expire-time=15000",
             "ADHITHIYA Reminder", message],
            check=False
        )
    except Exception:
        pass
"""

    script_body = f"""# Auto-generated by ADHITHIYA reminder — do not edit
import sys, os, pathlib
{notify_block}
# Self-delete after firing: scheduler job first, then the script.
# (Without this, fired reminders left dead Task Scheduler / launchd entries
# behind forever.)
try:
    import subprocess as _sp
    _stem = pathlib.Path(__file__).stem
    if {os_name!r} == "windows":
        _sp.run(["schtasks", "/Delete", "/TN", _stem, "/F"],
                capture_output=True)
    elif {os_name!r} == "mac":
        _plist = (pathlib.Path.home() / "Library" / "LaunchAgents"
                  / ("com.adhithiya.reminder." + _stem + ".plist"))
        _sp.run(["launchctl", "unload", str(_plist)], capture_output=True)
        _plist.unlink(missing_ok=True)
except Exception:
    pass
try:
    pathlib.Path(__file__).unlink(missing_ok=True)
except Exception:
    pass
"""
    script_path.write_text(script_body, encoding="utf-8")
    script_path.chmod(0o600)   # owner read/write only
    return [*interp, str(script_path)], script_path

def _schedule_windows(target_dt: datetime, task_name: str,
                      cmd: list[str], script_path: Path) -> str:
    """Register the reminder with Task Scheduler.

    ``cmd`` is the full command prefix (interpreter + script, or a native
    wscript/sh fallback). Paths are XML-escaped — a user directory with
    ``&`` or ``<`` in it previously produced invalid task XML.
    """
    command, arguments = cmd[0], " ".join(f'"{a}"' for a in cmd[1:])

    xml_path = _scripts_dir() / f"{task_name}.xml"
    xml_content = (
        '<?xml version="1.0" encoding="UTF-16"?>\n'
        '<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">\n'
        '  <RegistrationInfo><Description>ADHITHIYA Reminder</Description></RegistrationInfo>\n'
        '  <Triggers><TimeTrigger>\n'
        f'    <StartBoundary>{target_dt.strftime("%Y-%m-%dT%H:%M:%S")}</StartBoundary>\n'
        '    <Enabled>true</Enabled>\n'
        '  </TimeTrigger></Triggers>\n'
        '  <Actions><Exec>\n'
        f'    <Command>{_xml_escape(command)}</Command>\n'
        f'    <Arguments>{_xml_escape(arguments)}</Arguments>\n'
        '  </Exec></Actions>\n'
        '  <Settings>\n'
        '    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>\n'
        '    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>\n'
        '    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>\n'
        '    <StartWhenAvailable>true</StartWhenAvailable>\n'
        '    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>\n'
        '    <Enabled>true</Enabled>\n'
        '  </Settings>\n'
        '  <Principals><Principal>\n'
        '    <LogonType>InteractiveToken</LogonType>\n'
        '    <RunLevel>LeastPrivilege</RunLevel>\n'
        '  </Principal></Principals>\n'
        '</Task>'
    )

    xml_path.write_text(xml_content, encoding="utf-16")

    result = subprocess.run(
        ["schtasks", "/Create", "/TN", task_name, "/XML", str(xml_path), "/F"],
        capture_output=True, text=True, **_CNW,
    timeout=30 )

    try:
        xml_path.unlink(missing_ok=True)
    except Exception:
        pass

    if result.returncode != 0:
        script_path.unlink(missing_ok=True)
        err = (result.stderr or result.stdout).strip()
        print(f"[Reminder] ❌ schtasks: {err}")
        return ""  

    return task_name


def _schedule_mac(target_dt: datetime, task_name: str,
                  cmd: list[str], script_path: Path) -> str:
    agents_dir = Path.home() / "Library" / "LaunchAgents"
    agents_dir.mkdir(parents=True, exist_ok=True)

    label     = f"com.adhithiya.reminder.{task_name}"
    plist_path = agents_dir / f"{label}.plist"

    # XML-escape each argv element — paths may contain &, <, > …
    args_xml = "".join(f"    <string>{_xml_escape(a)}</string>\n"
                       for a in cmd)
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>             <string>{label}</string>
  <key>ProgramArguments</key>
  <array>
{args_xml}  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Year</key>   <integer>{target_dt.year}</integer>
    <key>Month</key>  <integer>{target_dt.month}</integer>
    <key>Day</key>    <integer>{target_dt.day}</integer>
    <key>Hour</key>   <integer>{target_dt.hour}</integer>
    <key>Minute</key> <integer>{target_dt.minute}</integer>
  </dict>
  <key>RunAtLoad</key>         <false/>
  <key>StandardOutPath</key>   <string>/dev/null</string>
  <key>StandardErrorPath</key> <string>/dev/null</string>
</dict>
</plist>
"""
    plist_path.write_text(plist_content, encoding="utf-8")
    plist_path.chmod(0o644)

    result = subprocess.run(
        ["launchctl", "load", str(plist_path)],
        capture_output=True, text=True,
    timeout=30 )

    if result.returncode != 0:
        plist_path.unlink(missing_ok=True)
        script_path.unlink(missing_ok=True)
        print(f"[Reminder] ❌ launchctl: {result.stderr.strip()}")
        return ""

    return label


def _schedule_linux(target_dt: datetime, task_name: str,
                    cmd: list[str], script_path: Path) -> str:

    if shutil.which("systemd-run"):
        on_calendar = target_dt.strftime("%Y-%m-%d %H:%M:00")
        result = subprocess.run(
            [
                "systemd-run",
                "--user",
                f"--on-calendar={on_calendar}",
                f"--unit={task_name}",
                "--",
                *cmd,
            ],
            capture_output=True, text=True,
        timeout=30 )
        if result.returncode == 0:
            return task_name
        print(f"[Reminder] ⚠️ systemd-run failed: {result.stderr.strip()}, trying 'at'")

    if shutil.which("at"):
        at_time = target_dt.strftime("%H:%M %Y-%m-%d")
        cmd_str = shlex.join(cmd) + "\n"
        result  = subprocess.run(
            ["at", at_time],
            input=cmd_str, capture_output=True, text=True,
        timeout=30 )
        if result.returncode == 0:
            return task_name
        print(f"[Reminder] ❌ at: {result.stderr.strip()}")
        return ""

    print("[Reminder] ❌ Neither systemd-run nor at found on this Linux system.")
    return ""

def reminder(
    parameters: dict,
    response=None,
    player=None,
    session_memory=None,
) -> str:

    date_str = parameters.get("date", "").strip()
    time_str = parameters.get("time", "").strip()
    message  = parameters.get("message", "Reminder").strip()

    if not date_str or not time_str:
        return "I need both a date and a time to set a reminder."

    try:
        target_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        return "I couldn't parse that date or time. Please use YYYY-MM-DD and HH:MM."

    if target_dt <= datetime.now():
        return "That time has already passed — I can't set a reminder in the past."

    os_name    = _get_os()
    safe_msg   = _sanitise(message)
    task_name  = f"ADHITHIYAReminder_{target_dt.strftime('%Y%m%d_%H%M%S')}"

    try:
        cmd, script_path = _write_notify_script(task_name, safe_msg, os_name)
    except Exception as e:
        return f"Could not prepare the reminder script: {e}"

    try:
        if os_name == "windows":
            job_id = _schedule_windows(target_dt, task_name, cmd, script_path)
        elif os_name == "mac":
            job_id = _schedule_mac(target_dt, task_name, cmd, script_path)
        else:
            job_id = _schedule_linux(target_dt, task_name, cmd, script_path)
    except Exception as e:
        script_path.unlink(missing_ok=True)
        print(f"[Reminder] ❌ Scheduling exception: {e}")
        return "Something went wrong while scheduling the reminder."

    if not job_id:
        return "I couldn't register the reminder with the system scheduler."

    if player:
        player.write_log(f"[Reminder] ✅ {date_str} {time_str} — {safe_msg[:40]}")

    friendly_time = target_dt.strftime("%B %d at %I:%M %p")
    return f"Reminder set for {friendly_time}."