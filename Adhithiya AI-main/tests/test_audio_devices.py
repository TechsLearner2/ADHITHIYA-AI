"""Device selection: identity, config, hotplug helpers, health exposure."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory import config_manager as cm  # noqa: E402


@pytest.fixture(autouse=True)
def _cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)


def test_output_device_roundtrip_by_name():
    # stable identity: names survive replugs, indexes don't
    cm.save_audio_output_device("USB Headset Analog Stereo")
    assert cm.get_audio_output_device() == "USB Headset Analog Stereo"
    cm.save_audio_output_device(None)
    assert cm.get_audio_output_device() is None


def test_output_device_rejects_junk():
    cm.save_audio_output_device(True)      # bool is not a device
    assert cm.get_audio_output_device() is None


def test_input_device_still_works():
    cm.save_audio_input_device("Built-in Audio Stereo")
    assert cm.get_audio_input_device() == "Built-in Audio Stereo"


def test_playback_uses_selected_output_device():
    """_play_audio must pass the configured device to RawOutputStream."""
    src = (Path(__file__).resolve().parent.parent / "main.py").read_text(
        encoding="utf-8")
    idx = src.find("sd.RawOutputStream(")
    assert idx != -1, "RawOutputStream call not found"
    block = src[idx:idx + 400]
    assert 'device=getattr(self.ui, "audio_output_device", None)' in block


def test_mic_loop_recovers_and_reopens():
    """The mic loop must contain the hotplug/live-change machinery."""
    src = (Path(__file__).resolve().parent.parent / "main.py").read_text(
        encoding="utf-8")
    assert "falling back to the system default" in src
    assert 'audio_input_device", None) != opened_device' in src
    assert "Reopening…" in src


def test_health_exposes_devices(tmp_path, monkeypatch):
    from dashboard.server import DashboardServer
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
    cm._atomic_save({"audio_input_device": "Mic X",
                     "audio_output_device": "Speaker Y"})
    server = DashboardServer.__new__(DashboardServer)
    server._tokens = {"t"}
    server._token_expiry = {"t": 9e18}
    server._token_keys = {}
    server._login_fails = []
    server._pending_keys = {}
    app = DashboardServer._build_app(server)
    from fastapi.testclient import TestClient
    r = TestClient(app).get("/api/health",
                            headers={"authorization": "Bearer t"})
    assert r.status_code == 200
    dev = r.json()["devices"]
    assert dev["input"] == "Mic X"
    assert dev["output"] == "Speaker Y"
    # counts are None or ints (sounddevice may be absent in CI)
    assert dev["inputs"] is None or isinstance(dev["inputs"], int)


def test_panel_saves_names_not_indexes():
    """The diagnostics combo must store NAME strings as stable identity."""
    src = (Path(__file__).resolve().parent.parent / "ui.py").read_text(
        encoding="utf-8")
    assert 'combo.addItem(f"{index}: {name} ({channels}ch)", name)' in src
    assert 'combo.addItem("System default", None)' in src
    assert "save_audio_output_device(self.selected_output_device)" in src
