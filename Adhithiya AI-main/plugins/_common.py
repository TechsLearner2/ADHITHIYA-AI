"""Shared, platform-neutral helpers for built-in plugins."""


def log(player, message: str) -> None:
    if player is None:
        return
    writer = getattr(player, "write_log", None)
    if not callable(writer):
        return
    try:
        writer(f"ADHITHIYA: {message}")
    except (AttributeError, TypeError, RuntimeError, OSError):
        return


def text_value(parameters: dict, key: str, default: str = "") -> str:
    value = parameters.get(key, default)
    return value.strip() if isinstance(value, str) else default


def confirmed(parameters: dict) -> bool:
    return parameters.get("confirmed") is True


def finish(player, message: str) -> str:
    log(player, message)
    return message
