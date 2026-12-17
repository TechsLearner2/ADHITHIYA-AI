"""Config-persistence and local-provider regression tests."""

import json
import os

import pytest

from memory import config_manager as cm


def test_load_api_keys_merges_legacy_config(monkeypatch, tmp_path):
    """A key saved before the ~/.adhithiya change must survive; the newer
    file's provider choice must win."""
    primary = tmp_path / "home" / ".adhithiya" / "config" / "api_keys.json"
    primary.parent.mkdir(parents=True)
    primary.write_text(json.dumps(
        {"provider": "groq", "groq_api_key": "gsk_TESTKEY123456789"}))

    legacy = tmp_path / "repo" / "config" / "api_keys.json"
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps({"provider": "local", "os_system": "mac"}))

    # legacy is the user's most recent edit (newer mtime).
    os.utime(primary, (500, 500))
    os.utime(legacy, (1000, 1000))

    monkeypatch.setattr(cm, "CONFIG_FILE", primary)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")

    data = cm.load_api_keys()
    assert data.get("provider") == "local"          # newest choice wins
    assert data.get("os_system") == "mac"
    assert data.get("groq_api_key") == "gsk_TESTKEY123456789"  # key survives


def test_load_api_keys_primary_only(monkeypatch, tmp_path):
    primary = tmp_path / "c.json"
    primary.write_text(json.dumps({"provider": "local", "os_system": "mac"}))
    monkeypatch.setattr(cm, "CONFIG_FILE", primary)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "nope")
    assert cm.load_api_keys() == {"provider": "local", "os_system": "mac"}


def test_save_gateway_config_preserves_existing_settings(monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text(json.dumps({
        "provider": "groq", "temperature": 0.3,
        "assistant_name": "Ari",
    }))
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    cm.save_api_keys(
        "test-gateway-key", "gateway",
        gateway_base_url="https://gateway.example/v1",
        gateway_model="example/chat-model",
        os_system="windows",
    )
    saved = json.loads(config_file.read_text(encoding="utf-8"))
    assert saved["provider"] == "gateway"
    assert saved["gateway_api_key"] == "test-gateway-key"
    assert saved["gateway_base_url"] == "https://gateway.example/v1"
    assert saved["gateway_model"] == "example/chat-model"
    assert saved["os_system"] == "windows"
    assert saved["temperature"] == 0.3
    assert saved["assistant_name"] == "Ari"


def test_save_builtin_hybrid_settings_rejects_other_cloud_providers(
        monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text(json.dumps({"assistant_name": "Ari", "theme": "cyan"}))
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    with pytest.raises(ValueError, match="FreeLLMAPI only"):
        cm.save_builtin_hybrid_settings(
            "windows", "openai", "sk-test-key", assistant_name="Ari")
    assert json.loads(config_file.read_text(encoding="utf-8")) == {
        "assistant_name": "Ari", "theme": "cyan",
    }


def test_save_builtin_hybrid_settings_rejects_other_gateway_endpoints(
        monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    with pytest.raises(ValueError, match="FreeLLMAPI endpoint only"):
        cm.save_builtin_hybrid_settings(
            "windows", "gateway", "gateway-key",
            gateway_base_url="https://openrouter.ai/api/v1",
            gateway_model="openrouter/auto")


def test_save_builtin_hybrid_settings_selects_freellmapi(
        monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    cm.save_builtin_hybrid_settings(
        "windows", "gateway", "freellmapi-test-key",
        gateway_base_url="http://127.0.0.1:31415/v1",
        gateway_model="freellmapi/high-quality")

    saved = json.loads(config_file.read_text(encoding="utf-8"))
    assert saved["builtin_hybrid_provider"] == "gateway"
    assert saved["gateway_api_key"] == "freellmapi-test-key"
    assert saved["gateway_base_url"] == "http://127.0.0.1:31415/v1"
    assert saved["gateway_model"] == "freellmapi/high-quality"


def test_save_api_key_infers_provider_without_storing_default(monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    cm.save_api_keys("gsk_test_only")
    saved = json.loads(config_file.read_text(encoding="utf-8"))
    assert saved["groq_api_key"] == "gsk_test_only"
    assert "provider" not in saved


def test_voice_activity_threshold_is_persisted_and_validated(monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text(json.dumps({"provider": "groq", "unrelated": "kept"}))
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)

    cm.save_voice_activity_threshold(525)

    assert cm.get_voice_activity_threshold() == 525
    saved = json.loads(config_file.read_text(encoding="utf-8"))
    assert saved["provider"] == "groq"
    assert saved["unrelated"] == "kept"
    with pytest.raises(ValueError):
        cm.save_voice_activity_threshold(99)


def test_gateway_key_counts_as_configured(monkeypatch, tmp_path):
    config_file = tmp_path / "home" / "config" / "api_keys.json"
    config_file.parent.mkdir(parents=True)
    config_file.write_text(json.dumps({"gateway_api_key": "gateway-key-long-enough"}))
    monkeypatch.setattr(cm, "CONFIG_FILE", config_file)
    monkeypatch.setattr(cm, "get_base_dir", lambda: tmp_path / "repo")
    monkeypatch.setattr(cm, "_PERMS_HARDENED", False)
    assert cm.is_configured()


def test_local_unreachable_classification(monkeypatch):
    from core import llm

    class _Timeout(Exception):
        pass

    assert llm._local_unreachable(_Timeout("Request timed out"))
    assert llm._local_unreachable(ConnectionError("Connection refused"))
    assert not llm._local_unreachable(RuntimeError("model not found"))


def test_local_stt_raises_without_any_source(monkeypatch):
    from core import llm
    monkeypatch.setattr(llm, "_cfg", lambda: {})
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "faster_whisper":
            raise ImportError("no faster-whisper")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(RuntimeError, match="No speech-to-text available"):
        llm._transcribe_local(b"RIFFfakewav")
