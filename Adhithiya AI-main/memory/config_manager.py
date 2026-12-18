import json
import sys
from pathlib import Path

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        # PyInstaller: bundled data lives in sys._MEIPASS (the app bundle's
        # internal dir), not next to the executable.
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent

def get_data_dir() -> Path:
    """User-writable directory for config and state.

    Always ~/.adhithiya — whether run from source (the double-click .command)
    or the frozen .app. Each re-downloaded ZIP is a brand-new folder, so a
    repo-local config would silently wipe the API key, provider choice, memory
    and self-learned procedures on every update. ~/.adhithiya survives all of
    that.
    """
    data_dir = Path.home() / ".adhithiya"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir

BASE_DIR    = get_base_dir()
CONFIG_DIR  = get_data_dir() / "config"
CONFIG_FILE = CONFIG_DIR / "api_keys.json"
DEFAULT_ASSISTANT_NAME = "ADHITHIYA"
DEFAULT_WAKE_WORD = "ADHITHIYA"
FREELLMAPI_BASE_URL = "http://127.0.0.1:31415/v1"
FREELLMAPI_MODEL = "auto"
DEFAULT_SELF_RECOVERY_CONFIG = {
    "enabled": True,
    "max_attempts": 2,
    "timeout": 30,
}

def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

def _atomic_save(data: dict) -> None:
    """Write the config so a crash can never leave a half-written file, and
    keep it private (0600) — it holds API keys.

    write→chmod→os.replace: the temp file sits in the same directory (same
    filesystem), so the final rename is atomic; readers either see the old
    file or the complete new one, never a truncated mix.
    """
    import os
    import shutil

    ensure_config_dir()
    # Keep the previous file as .bak BEFORE replacing it — the backup is the
    # crash-recovery source if the new write is ever corrupted.
    if CONFIG_FILE.exists():
        try:
            shutil.copy2(CONFIG_FILE,
                         CONFIG_FILE.with_name(CONFIG_FILE.name + ".bak"))
        except OSError:
            pass
    tmp = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)          # no-op-ish on Windows; tight elsewhere
    except OSError:
        pass
    os.replace(tmp, CONFIG_FILE)

def _harden_existing_permissions() -> None:
    """Tighten an already-saved config to 0600 (best-effort, one shot per
    session) so keys saved by older builds stop being group/world-readable."""
    import os

    global _PERMS_HARDENED
    if _PERMS_HARDENED:
        return
    _PERMS_HARDENED = True
    try:
        if CONFIG_FILE.exists():
            os.chmod(CONFIG_FILE, 0o600)
    except OSError:
        pass

_PERMS_HARDENED = False

def config_exists() -> bool:
    return CONFIG_FILE.exists()

def save_api_keys(api_key: str, provider: str | None = None, *,
                  gateway_base_url: str | None = None,
                  gateway_model: str | None = None,
                  os_system: str | None = None,
                  assistant_name: str | None = None,
                  persist_provider: bool | None = None) -> None:
    """Save credentials without replacing unrelated settings.

    If ``provider`` is omitted, infer it from the key prefix or a supplied
    gateway URL. Gateway credentials use the same private atomic config file
    as the other cloud keys. Existing explicit-provider callers remain valid.
    """
    ensure_config_dir()

    # Include legacy-file settings too so saving a provider does not silently
    # discard a user's older preferences when migrating to the primary file.
    data = load_api_keys()
    requested_provider = str(provider or "").strip().lower()
    explicit_provider = requested_provider not in ("", "auto")
    p = requested_provider
    if not p or p == "auto":
        key = api_key.strip().lower()
        if gateway_base_url and gateway_base_url.strip():
            p = "gateway"
        elif key.startswith(("gsk_", "gsk-")):
            p = "groq"
        elif key.startswith(("sk-or-", "or-v1-")):
            p = "gateway"
        elif key.startswith("sk-"):
            p = "openai"
        else:
            raise ValueError(
                "Cannot infer the provider from this API key. Pass a provider "
                "or a custom gateway_base_url."
            )
    if p not in {"groq", "openai", "gateway", "local", "builtin"}:
        raise ValueError(f"Unsupported provider: {p!r}")
    if persist_provider is None:
        persist_provider = explicit_provider
    if persist_provider:
        data["provider"] = p
    else:
        data.pop("provider", None)
    if p == "groq":
        data["groq_api_key"] = api_key.strip()
    elif p == "openai":
        data["openai_api_key"] = api_key.strip()
    elif p == "gateway":
        data["gateway_api_key"] = api_key.strip()
        if gateway_base_url is not None:
            data["gateway_base_url"] = gateway_base_url.strip()
        if gateway_model is not None:
            if gateway_model.strip():
                data["gateway_model"] = gateway_model.strip()
            else:
                data.pop("gateway_model", None)
    # When setup inferred the provider from a pasted key, omit the provider
    # field if that key is unique. Keep an explicit choice only when older
    # saved keys would otherwise make routing ambiguous.
    if not persist_provider:
        cloud_key_fields = ("groq_api_key", "openai_api_key", "gateway_api_key")
        if sum(bool(str(data.get(field) or "").strip())
               for field in cloud_key_fields) != 1:
            data["provider"] = p
    # local / builtin need no key — the provider flag alone is the config.
    if os_system is not None:
        data["os_system"] = os_system
    if assistant_name is not None and not data.get("assistant_name"):
        data["assistant_name"] = assistant_name.strip() or DEFAULT_ASSISTANT_NAME

    _atomic_save(data)


def save_builtin_hybrid_settings(
    os_system: str,
    cloud_provider: str | None = None,
    api_key: str = "",
    *,
    gateway_base_url: str = "",
    gateway_model: str = "",
    assistant_name: str | None = None,
) -> None:
    """Configure FreeLLMAPI-first routing with the local brain as fallback."""
    data = load_api_keys()
    selected = str(cloud_provider or "").strip().lower()
    key = str(api_key or "").strip()
    base_url = str(gateway_base_url or "").strip()
    model_id = str(gateway_model or "").strip() or FREELLMAPI_MODEL
    if len(model_id) > 128:
        raise ValueError("FreeLLMAPI model ID must be 128 characters or fewer.")

    if selected == "freellmapi":
        selected = "gateway"
    if selected in ("", "auto"):
        if base_url.rstrip("/") == FREELLMAPI_BASE_URL.rstrip("/") and key:
            selected = "gateway"
        else:
            selected = ""
    if selected and selected != "gateway":
        raise ValueError("Hybrid setup supports FreeLLMAPI only.")
    if selected and base_url and base_url.rstrip("/") != FREELLMAPI_BASE_URL.rstrip("/"):
        raise ValueError("Hybrid setup supports the FreeLLMAPI endpoint only.")
    if selected:
        data["gateway_base_url"] = FREELLMAPI_BASE_URL
        data["gateway_model"] = model_id
        if key:
            data["gateway_api_key"] = key
    else:
        existing_url = str(
            data.get("gateway_base_url") or data.get("gateway_url") or ""
        ).strip().rstrip("/")
        if (existing_url == FREELLMAPI_BASE_URL.rstrip("/")
                and (data.get("gateway_api_key") or data.get("api_key"))):
            selected = "gateway"
        elif base_url.rstrip("/") == FREELLMAPI_BASE_URL.rstrip("/"):
            generic_key = str(data.get("api_key") or "").strip()
            if generic_key:
                data["gateway_api_key"] = generic_key
                data["gateway_base_url"] = FREELLMAPI_BASE_URL
                data["gateway_model"] = model_id
                selected = "gateway"

    data["provider"] = "builtin"
    data["builtin_hybrid"] = "true"
    if selected and (data.get("gateway_api_key") or data.get("api_key")):
        data["builtin_hybrid_provider"] = selected
    else:
        data.pop("builtin_hybrid_provider", None)
    data["os_system"] = os_system
    if assistant_name is not None and not data.get("assistant_name"):
        data["assistant_name"] = assistant_name.strip() or DEFAULT_ASSISTANT_NAME
    _atomic_save(data)


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    # Primary missing or corrupt (e.g. crash mid-write from an old build) —
    # quarantine the corrupt file as `.corrupt` (evidence for diagnosis;
    # the next save then starts from a clean slate) and fall back to the
    # last-known-good backup written on every save.
    if path.exists():
        try:
            path.replace(path.with_name(path.name + ".corrupt"))
        except OSError:
            pass
    bak = path.with_name(path.name + ".bak")
    try:
        data = json.loads(bak.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_api_keys() -> dict:
    """Merged view of the user's config.

    Primary source is ~/.adhithiya/config/api_keys.json. A legacy repo-local
    config (older builds wrote there) is also read so a key the user already
    entered is never lost. The most recently modified file wins on conflicts;
    the others only fill gaps (so a stale file can't clobber a newer choice).
    """
    _harden_existing_permissions()
    candidates = [CONFIG_FILE]
    legacy = get_base_dir() / "config" / "api_keys.json"
    try:
        if legacy.exists() and legacy.resolve() != CONFIG_FILE.resolve():
            candidates.append(legacy)
    except Exception:
        pass
    try:
        candidates.sort(key=lambda c: c.stat().st_mtime, reverse=True)
    except Exception:
        pass

    data: dict = {}
    for path in candidates:
        for k, v in _read_json(path).items():
            if k not in data and v not in (None, "", [], {}):
                data[k] = v
    return data

def get_openai_key() -> str | None:
    return load_api_keys().get("openai_api_key")


def get_groq_key() -> str | None:
    return load_api_keys().get("groq_api_key")


def is_configured() -> bool:
    data = load_api_keys()
    keys = (data.get("groq_api_key"), data.get("openai_api_key"),
            data.get("gateway_api_key"), data.get("api_key"))
    return any(len(str(key or "").strip()) > 15 for key in keys)


def get_assistant_name() -> str:
    """Return the configured assistant name, or ADHITHIYA if not set."""
    return load_api_keys().get("assistant_name", DEFAULT_ASSISTANT_NAME) or DEFAULT_ASSISTANT_NAME


def get_user_name() -> str:
    """Return the configured user name for addressing."""
    return load_api_keys().get("user_name", "")


def get_voice_lock_enabled() -> bool:
    """Return whether the fail-closed local voice gate is enabled."""
    return bool(load_api_keys().get("voice_lock_enabled", False))


def get_wake_word() -> str:
    """Return the configured local wake word."""
    value = load_api_keys().get("wake_word", DEFAULT_WAKE_WORD)
    return str(value or DEFAULT_WAKE_WORD).strip() or DEFAULT_WAKE_WORD


def get_voice_profile_status() -> str:
    """Return dynamic local profile status without importing optional models."""
    try:
        from core.voice_gate import voice_profile_status
        return voice_profile_status(load_api_keys().get("voice_profile_path"))
    except (OSError, ValueError, TypeError):
        return "invalid"


def get_voice_profile_path() -> str:
    """Return the configured local voice profile path."""
    value = load_api_keys().get("voice_profile_path")
    if isinstance(value, str) and value.strip():
        return str(Path(value).expanduser())
    try:
        from core.voice_gate import DEFAULT_PROFILE_PATH
        return str(DEFAULT_PROFILE_PATH)
    except (ImportError, OSError):
        return str(Path.home() / ".adhithiya" / "voice_profile.json")


def get_audio_input_device():
    """Return the configured sounddevice input index/name, if any."""
    value = load_api_keys().get("audio_input_device")
    return value if isinstance(value, (int, str)) and not isinstance(value, bool) else None


def get_audio_output_device():
    """Return the configured sounddevice output index/name, if any."""
    value = load_api_keys().get("audio_output_device")
    return value if isinstance(value, (int, str)) and not isinstance(value, bool) else None


def save_audio_output_device(device) -> None:
    """Persist the chosen speaker (index or stable name); None = default."""
    try:
        data = load_api_keys()
        if device is None:
            data.pop("audio_output_device", None)
        else:
            data["audio_output_device"] = device
        _atomic_save(data)
    except Exception:            # noqa: BLE001 - selection must never crash
        pass


def get_barge_in() -> bool:
    """Barge-in: cancel a spoken answer with your own voice (B1).

    Default ON; set `"barge_in": false` in api_keys.json to require the
    stop button / ESC instead. The mic-loop threshold sits well above
    normal speech so the assistant's own speaker output doesn't
    self-interrupt (no AEC on the capture path).
    """
    try:
        data = load_api_keys()
    except Exception:        # noqa: BLE001
        return True
    v = data.get("barge_in", True)
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in {"true", "yes", "1", "on"}


def get_end_silence_ms() -> int | None:
    """Return the end-of-speech trailing-silence budget in ms, if set.

    Controls how long the mic loop waits after the last voiced chunk
    before finalising an utterance (adaptive around this base value).
    """
    value = load_api_keys().get("end_silence_ms")
    if isinstance(value, int) and not isinstance(value, bool) \
            and 300 <= value <= 2000:
        return value
    return None


def get_voice_activity_threshold() -> int | None:
    """Return a calibrated microphone RMS threshold, if one is configured."""
    value = load_api_keys().get("voice_activity_threshold")
    if isinstance(value, int) and not isinstance(value, bool) and 100 <= value <= 10000:
        return value
    return None


def save_voice_activity_threshold(threshold: int) -> None:
    """Persist a calibrated microphone RMS threshold."""
    if isinstance(threshold, bool) or not isinstance(threshold, int) or not 100 <= threshold <= 10000:
        raise ValueError("Voice activity threshold must be an integer from 100 to 10000.")
    ensure_config_dir()
    data = load_api_keys()
    data["voice_activity_threshold"] = threshold
    _atomic_save(data)


def save_audio_input_device(device) -> None:
    """Persist a sounddevice input index or name without touching other config."""
    ensure_config_dir()
    data = load_api_keys()
    if device is None or device == "":
        data.pop("audio_input_device", None)
    else:
        data["audio_input_device"] = device
    _atomic_save(data)


def save_assistant_config(assistant_name: str, user_name: str) -> None:
    """Persist assistant name and user name to config."""
    ensure_config_dir()
    data: dict = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["assistant_name"] = assistant_name.strip() or DEFAULT_ASSISTANT_NAME
    data["user_name"] = user_name.strip()
    _atomic_save(data)


def get_brief_enabled() -> bool:
    return load_api_keys().get("morning_brief_enabled", True)


def save_brief_enabled(enabled: bool) -> None:
    ensure_config_dir()
    data: dict = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["morning_brief_enabled"] = enabled
    _atomic_save(data)


def get_plugin_enabled(plugin_name: str) -> bool:
    """Plugins are enabled by default the moment they're discovered (opt-out model)."""
    return load_api_keys().get("plugins_enabled", {}).get(plugin_name, True)


def save_plugin_enabled(plugin_name: str, enabled: bool) -> None:
    ensure_config_dir()
    data: dict = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    plugins_cfg = data.get("plugins_enabled")
    if not isinstance(plugins_cfg, dict):
        plugins_cfg = {}
    plugins_cfg[plugin_name] = enabled
    data["plugins_enabled"] = plugins_cfg
    _atomic_save(data)


def get_agent_mode_enabled() -> bool:
    """Project agent is always available by default (no opt-in "mode").

    Kept as a small helper so an explicit opt-out in config is still honoured,
    but the default is enabled — project work is part of ADHITHIYA's nature.
    """
    data = load_api_keys()
    config = data.get("agent_mode", {}) if isinstance(data, dict) else {}
    if isinstance(config, dict):
        return bool(config.get("enabled", True))
    return bool(data.get("agent_mode_enabled", True)) if isinstance(data, dict) else True


def default_agent_workspace_root() -> Path:
    """A sensible workspace when the user hasn't chosen one: their home folder.

    The safety boundary requires the workspace to contain the app itself, so a
    home-folder default lets the agent work on any of the user's projects while
    still being contained and approval-gated.
    """
    try:
        home = Path.home().expanduser().resolve()
        if home.is_dir():
            return home
    except (OSError, RuntimeError):
        pass
    return BASE_DIR


def get_agent_workspace_root(default: Path | None = None) -> Path:
    """Return a configured workspace boundary, falling back safely to default."""
    try:
        fallback = Path(default or BASE_DIR).expanduser().resolve()
    except (OSError, RuntimeError):
        fallback = BASE_DIR
    data = load_api_keys()
    config = data.get("agent_mode", {}) if isinstance(data, dict) else {}
    configured = config.get("workspace_root") if isinstance(config, dict) else None
    if configured is None and isinstance(data, dict):
        configured = data.get("agent_workspace_root")
    if not isinstance(configured, str) or not configured.strip():
        return fallback
    try:
        candidate = Path(configured).expanduser().resolve()
    except (OSError, RuntimeError):
        return fallback
    # A configured root must contain the application itself. This prevents a
    # typo or an overly broad setting from silently changing the safety boundary.
    try:
        fallback.relative_to(candidate)
    except ValueError:
        return fallback
    return candidate


def get_self_recovery_config() -> dict:
    """Return bounded local recovery settings with safe defaults."""
    data = load_api_keys()
    agent = data.get("agent_mode", {}) if isinstance(data, dict) else {}
    recovery = agent.get("self_recovery", {}) if isinstance(agent, dict) else {}
    if not isinstance(recovery, dict):
        recovery = {}
    try:
        max_attempts = int(recovery.get("max_attempts", DEFAULT_SELF_RECOVERY_CONFIG["max_attempts"]))
    except (TypeError, ValueError):
        max_attempts = 2
    try:
        timeout = int(recovery.get("timeout", DEFAULT_SELF_RECOVERY_CONFIG["timeout"]))
    except (TypeError, ValueError):
        timeout = 30
    return {
        "enabled": bool(recovery.get("enabled", DEFAULT_SELF_RECOVERY_CONFIG["enabled"])),
        "max_attempts": max(1, min(max_attempts, 5)),
        "timeout": max(1, min(timeout, 300)),
    }