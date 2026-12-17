"""Reminder integration through classic Outlook Tasks on Windows."""

from datetime import datetime

from . import _windows as windows
from ._common import (
    confirmed,
    finish,
    text_value,
)

PLUGIN = {
    "platforms": ["Windows"],
    "name": "windows_reminders",
    "description": (
        "List incomplete reminders or create a task in classic Outlook on Windows. "
        "Creating requires confirmed=true; requires classic Outlook and pywin32."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "list or create (default list)."},
            "title": {"type": "STRING", "description": "Reminder text for create."},
            "due": {"type": "STRING", "description": "Optional ISO 8601 due date/time."},
            "list": {"type": "STRING", "description": "Reminders list or Outlook task folder (default Reminders)."},
            "confirmed": {"type": "BOOLEAN", "description": "Confirm creating the reminder."},
        },
        "required": [],
    },
}


def _outlook_due(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise windows.WindowsPluginError(
            "Use an ISO 8601 due date/time, for example 2026-09-01T17:00:00."
        ) from exc
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed


def _run_outlook(parameters: dict, action: str) -> str:
    if action in {"create", "add"}:
        title = text_value(parameters, "title")
        if not title:
            return "Please provide reminder text."
        if not confirmed(parameters):
            return "Please confirm before creating that reminder."
        due_text = text_value(parameters, "due")
        due = _outlook_due(due_text) if due_text else None
    elif action != "list":
        return "Use reminders action list or create."
    else:
        due = None

    _, namespace = windows.outlook_namespace()
    list_name = text_value(parameters, "list", "Reminders")
    folder = windows.outlook_folder(
        namespace, 13, list_name, default_names=("Reminders", "Tasks")
    )
    if action in {"create", "add"}:
        try:
            task = folder.Items.Add()
            task.Subject = title
            if due is not None:
                task.DueDate = due
                task.ReminderTime = due
                task.ReminderSet = True
            task.Save()
        except Exception as exc:
            raise windows.WindowsPluginError(f"Outlook could not save the task: {exc}") from exc
        return f"Created Outlook task: {title}."

    try:
        items = folder.Items
        items.Sort("[DueDate]")
        rows = []
        count = min(int(items.Count), 2000)
        for index in range(1, count + 1):
            task = items.Item(index)
            try:
                is_complete = bool(task.Complete) or int(task.Status) == 2
            except Exception:
                is_complete = False
            if is_complete:
                continue
            title = str(getattr(task, "Subject", "") or "").strip()
            if not title:
                continue
            try:
                due_at = task.DueDate
                due_label = f" — due {due_at.strftime('%Y-%m-%d %H:%M')}" if due_at.year < 4500 else ""
            except Exception:
                due_label = ""
            rows.append(f"{title}{due_label}")
            if len(rows) == 10:
                break
        return "\n".join(rows) if rows else "No incomplete reminders."
    except Exception as exc:
        raise windows.WindowsPluginError(f"Outlook could not list tasks: {exc}") from exc


def run(parameters: dict, player=None, session_memory=None) -> str:
    parameters = parameters if isinstance(parameters, dict) else {}
    action = text_value(parameters, "action", "list").lower()
    try:
        return finish(player, _run_outlook(parameters, action))
    except windows.WindowsPluginError as exc:
        return finish(player, f"windows_reminders failed: {exc}")
