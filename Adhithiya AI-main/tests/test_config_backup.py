"""Config .bak: previous file kept on save, read back when primary breaks."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.config_manager as cm  # noqa: E402


@pytest.fixture()
def cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
    return tmp_path / "api_keys.json"


def test_save_writes_backup_of_previous(cfg):
    cm.save_api_keys("sk-first", provider="openai")
    assert cfg.exists()
    assert not cfg.with_name(cfg.name + ".bak").exists()  # nothing to back up yet

    cm.save_api_keys("sk-second", provider="openai")
    bak = cfg.with_name(cfg.name + ".bak")
    assert bak.exists()
    assert json.loads(bak.read_text())["openai_api_key"] == "sk-first"
    assert json.loads(cfg.read_text())["openai_api_key"] == "sk-second"


def test_load_falls_back_when_primary_corrupt(cfg):
    cm.save_api_keys("sk-good", provider="openai")
    cm.save_api_keys("sk-newer", provider="openai")       # creates .bak=sk-good
    cfg.write_text("{ this is not json", encoding="utf-8")  # simulate crash

    data = cm.load_api_keys()
    assert data.get("openai_api_key") == "sk-good"        # restored from .bak"


def test_load_falls_back_when_primary_missing(cfg):
    cm.save_api_keys("sk-one", provider="openai")
    cm.save_api_keys("sk-two", provider="openai")
    cfg.unlink()                                           # file vanished

    data = cm.load_api_keys()
    assert data.get("openai_api_key") == "sk-one"
