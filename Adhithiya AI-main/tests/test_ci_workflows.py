"""Every GitHub workflow must be parseable YAML (a bad `name:` colon once
took down ALL CI for the repo — this guard keeps that impossible)."""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent.parent / ".github" / "workflows"


def test_all_workflows_parse():
    files = sorted(ROOT.glob("*.yml")) + sorted(ROOT.glob("*.yaml"))
    assert files, f"no workflows found under {ROOT}"
    for f in files:
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        assert isinstance(data, dict), f"{f.name} is not a mapping"
        assert "jobs" in data and data["jobs"], f"{f.name} has no jobs"
        for name, job in data["jobs"].items():
            assert isinstance(job, dict) and "runs-on" in job or "uses" in job, \
                f"{f.name}:{name} has no runs-on"


def test_release_workflow_is_tag_gated_with_write_permission():
    data = yaml.safe_load((ROOT / "release.yml").read_text(encoding="utf-8"))
    trigger = data.get("on", data.get(True))   # YAML 1.1: `on` -> True key
    assert trigger["push"]["tags"] == ["v*"]
    assert data["permissions"]["contents"] == "write"
    steps = data["jobs"]["release"]["steps"]
    assert any("PyInstaller" in str(s.get("run", "")) for s in steps)
    assert any("gh release" in str(s.get("run", "")) for s in steps)


def test_dependabot_covers_pip_and_actions():
    dep = Path(__file__).resolve().parent.parent.parent / \
        ".github" / "dependabot.yml"
    data = yaml.safe_load(dep.read_text(encoding="utf-8"))
    assert data["version"] == 2
    ecos = {u["package-ecosystem"]: u["directory"] for u in data["updates"]}
    assert ecos["pip"] == "/Adhithiya AI-main"
    assert ecos["github-actions"] == "/"
    for u in data["updates"]:
        assert u["schedule"]["interval"] == "weekly"


def test_ci_has_audit_and_secrets_jobs():
    data = yaml.safe_load((ROOT / "ci.yml").read_text(encoding="utf-8"))
    assert data["jobs"]["audit"]["continue-on-error"] is True
    assert "pip_audit" in " ".join(
        str(s.get("run", "")) for s in data["jobs"]["audit"]["steps"])
    assert any("scan_secrets" in str(s.get("run", ""))
               for s in data["jobs"]["secrets"]["steps"])


def test_ci_has_windows_and_coverage():
    data = yaml.safe_load((ROOT / "ci.yml").read_text(encoding="utf-8"))
    assert "tests-windows" in data["jobs"]
    run = " ".join(str(s.get("run", ""))
                   for s in data["jobs"]["tests"]["steps"])
    assert "--cov=" in run and "pipefail" in run
