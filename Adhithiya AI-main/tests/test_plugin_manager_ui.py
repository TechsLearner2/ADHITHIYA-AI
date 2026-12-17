import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

pytest.importorskip("PyQt6.QtWidgets", reason="UI toolkit / native Qt libs not installed")
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton

from ui import PluginManagerOverlay, SetupOverlay


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def test_plugin_manager_shows_health_summary_and_diagnostics(app):
    overlay = PluginManagerOverlay([
        {"name": "ready_tool", "valid": True, "enabled": True, "status": "ready"},
        {"name": "disabled_tool", "valid": True, "enabled": False, "status": "disabled"},
        {
            "name": "broken_tool",
            "file": "broken_tool.py",
            "valid": False,
            "status": "missing_dependency",
            "diagnostic": "Install the missing package.",
        },
    ])

    labels = [label.text() for label in overlay.findChildren(QLabel)]
    assert "1 ready  ·  1 disabled  ·  1 need attention" in labels
    assert "Install the missing package." in labels


def test_plugin_manager_updates_summary_when_a_plugin_is_toggled(app, monkeypatch):
    import memory.config_manager as config_manager

    enabled = {"ready_tool": True}
    monkeypatch.setattr(
        config_manager, "get_plugin_enabled", lambda name: enabled.get(name, False)
    )
    monkeypatch.setattr(
        config_manager, "save_plugin_enabled",
        lambda name, value: enabled.__setitem__(name, value),
    )
    plugin = {
        "name": "ready_tool", "valid": True, "enabled": True, "status": "ready",
    }
    overlay = PluginManagerOverlay([plugin])
    button = QPushButton()
    status = QLabel()

    overlay._toggle("ready_tool", button, status)

    assert plugin["status"] == "disabled"
    assert status.text() == "DISABLED"
    assert overlay._summary_label.text() == (
        "0 ready  ·  1 disabled  ·  0 need attention"
    )


def test_toggling_does_not_hide_a_missing_dependency(app, monkeypatch):
    import memory.config_manager as config_manager

    monkeypatch.setattr(config_manager, "get_plugin_enabled", lambda _name: True)
    monkeypatch.setattr(config_manager, "save_plugin_enabled", lambda _name, _value: None)
    plugin = {
        "name": "optional_tool",
        "valid": True,
        "enabled": True,
        "status": "missing_dependency",
    }
    overlay = PluginManagerOverlay([plugin])
    status = QLabel()

    overlay._toggle("optional_tool", QPushButton(), status)

    assert status.text() == "MISSING DEPENDENCY"
    assert overlay._summary_label.text() == (
        "0 ready  ·  0 disabled  ·  1 need attention"
    )


def test_setup_can_select_freellmapi_cloud_first_hybrid(app):
    overlay = SetupOverlay()
    overlay._provider_input.setCurrentIndex(
        overlay._provider_input.findData("freellmapi")
    )
    overlay._key_input.setText("sk-test-key")
    overlay._gateway_model_input.setText("freellmapi/high-quality")
    emitted = []
    overlay.done_builtin.connect(lambda *args: emitted.append(args))

    overlay._submit_builtin()

    assert emitted == [(
        overlay._sel_os, "gateway", "sk-test-key",
        "http://127.0.0.1:31415/v1", "freellmapi/high-quality",
    )]


def test_setup_requires_freellmapi_for_hybrid_mode(app):
    overlay = SetupOverlay()
    overlay._provider_input.setCurrentIndex(
        overlay._provider_input.findData("openai")
    )
    emitted = []
    overlay.done_builtin.connect(lambda *args: emitted.append(args))

    overlay._submit_builtin()

    assert not emitted
    assert "SELECT FREELLMAPI ABOVE" in overlay._key_label.text()
