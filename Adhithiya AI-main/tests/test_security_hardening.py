"""Batch-3 hardening: console redaction + dashboard_host config."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.self_learning import redact_for_log  # noqa: E402


class TestRedaction:
    def test_labelled_secrets(self):
        out = redact_for_log('{"api_key": "abcd1234efgh"}')
        assert "abcd1234efgh" not in out and "api_key=***" in out
        out = redact_for_log("Authorization: Bearer qwerty123456")
        assert "qwerty123456" not in out

    def test_bare_key_shapes(self):
        for secret in ("sk-live-Abc123456789", "ghp_ABCdef123456",
                       "xoxb-1234567890-abcdef"):
            out = redact_for_log(f"posting {secret} now")
            assert secret not in out, secret
            assert "***" in out

    def test_plain_text_untouched(self):
        msg = "open the browser and search for weather"
        assert redact_for_log(msg) == msg

    def test_ansi_stripped_and_limit(self):
        out = redact_for_log("\x1b[31mhello\x1b[0m " + "x" * 500, limit=100)
        assert "\x1b" not in out and len(out) <= 100

    def test_dict_args_str(self):
        out = redact_for_log(str({"text": "hi", "token": "secretvalue99"}))
        assert "secretvalue99" not in out and "token=***" in out


class TestDashboardHost:
    @pytest.fixture()
    def hostfn(self, tmp_path, monkeypatch):
        import memory.config_manager as cm
        monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
        monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
        from dashboard import server as ds
        return ds._dashboard_host

    def test_default_when_unset(self, hostfn):
        assert hostfn() == "0.0.0.0"

    def test_config_value_used(self, hostfn):
        import memory.config_manager as cm
        cm.save_api_keys("sk-test123456789", provider="openai",
                         )  # ensure file exists
        data = cm.load_api_keys()
        data["dashboard_host"] = "127.0.0.1"
        cm._atomic_save(data)
        assert hostfn() == "127.0.0.1"

    def test_invalid_value_falls_back(self, hostfn):
        import memory.config_manager as cm
        cm._atomic_save({"dashboard_host": "not a host; rm -rf /"})
        assert hostfn() == "0.0.0.0"
