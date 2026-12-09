import sys
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from actions import system_monitor


class FakeProcess:
    def __init__(self, pid, name, memory_bytes):
        self.info = {"pid": pid, "name": name}
        self._memory_bytes = memory_bytes

    def memory_info(self):
        return SimpleNamespace(rss=self._memory_bytes)


def test_top_memory_processes_are_sorted_and_limited(monkeypatch):
    monkeypatch.setattr(
        system_monitor.psutil,
        "process_iter",
        lambda attrs: [
            FakeProcess(1, "small", 1024 ** 2),
            FakeProcess(2, "large", 50 * 1024 ** 2),
            FakeProcess(3, "medium", 10 * 1024 ** 2),
        ],
    )

    result = system_monitor.get_top_memory_processes(limit=2)

    assert result == [
        {"pid": 2, "name": "large", "memory_mb": 50.0},
        {"pid": 3, "name": "medium", "memory_mb": 10.0},
    ]


def test_top_memory_processes_skip_inaccessible_processes(monkeypatch):
    class InaccessibleProcess(FakeProcess):
        def memory_info(self):
            raise psutil.AccessDenied(self.info["pid"])

    monkeypatch.setattr(
        system_monitor.psutil,
        "process_iter",
        lambda attrs: [InaccessibleProcess(1, "hidden", 0), FakeProcess(2, "visible", 1024 ** 2)],
    )

    assert system_monitor.get_top_memory_processes() == [
        {"pid": 2, "name": "visible", "memory_mb": 1.0},
    ]


def test_top_memory_processes_reject_nonpositive_limit():
    with pytest.raises(ValueError, match="at least 1"):
        system_monitor.get_top_memory_processes(limit=0)


def test_system_status_includes_top_memory_processes(monkeypatch):
    monkeypatch.setattr(system_monitor.psutil, "cpu_percent", lambda **kwargs: 12.0)
    monkeypatch.setattr(
        system_monitor.psutil,
        "virtual_memory",
        lambda: SimpleNamespace(percent=30.0, used=3 * 1024 ** 3, total=10 * 1024 ** 3),
    )
    monkeypatch.setattr(system_monitor, "_get_cpu_temp", lambda: -1.0)
    monkeypatch.setattr(system_monitor, "_get_gpu_usage", lambda: -1.0)
    monkeypatch.setattr(system_monitor.psutil, "boot_time", lambda: 0)
    monkeypatch.setattr(system_monitor.time, "time", lambda: 3600)
    monkeypatch.setattr(system_monitor.psutil, "pids", lambda: [1, 2])
    monkeypatch.setattr(
        system_monitor,
        "get_top_memory_processes",
        lambda: [{"pid": 2, "name": "browser", "memory_mb": 512.0}],
    )

    result = system_monitor.get_system_status()

    assert result["top_memory_processes"] == [
        {"pid": 2, "name": "browser", "memory_mb": 512.0},
    ]
