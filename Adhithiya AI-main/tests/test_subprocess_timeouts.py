"""Subprocess timeout splice: unit cases + repo-wide guard (idempotency)."""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.dev_agent import (  # noqa: E402
    add_subprocess_timeouts, _TIMEOUT_FUNCS,
)

ROOT = Path(__file__).resolve().parent.parent


def _compile(src: str) -> None:
    compile(src, "<splice>", "exec")


class TestSplice:
    def test_basic_run_gets_timeout(self):
        out, n = add_subprocess_timeouts('import subprocess\nsubprocess.run(["x"])\n')
        assert n == 1 and "timeout=30" in out
        _compile(out)

    def test_existing_timeout_untouched(self):
        src = 'import subprocess\nsubprocess.run(["x"], timeout=5)\n'
        out, n = add_subprocess_timeouts(src)
        assert n == 0 and out == src

    def test_popen_and_starred_skipped(self):
        src = ('import subprocess\n'
               'subprocess.Popen(["x"])\n'
               'subprocess.run(*args)\n')
        out, n = add_subprocess_timeouts(src)
        assert n == 0 and out == src

    def test_multiline_call_no_double_comma(self):
        src = 'import subprocess\nsubprocess.run(\n    ["x"],\n)\n'
        out, n = add_subprocess_timeouts(src)
        assert n == 1
        _compile(out)                       # would raise on ",,"
        assert ",," not in out              # no doubled comma anywhere
        assert "timeout=30" in out

    def test_trailing_comma_line(self):
        out, n = add_subprocess_timeouts('import subprocess\nsubprocess.run(["x"],)\n')
        assert n == 1
        _compile(out)

    def test_nested_calls_both_hardened(self):
        src = ('import subprocess\n'
               'subprocess.run(subprocess.check_output(["y"]))\n')
        out, n = add_subprocess_timeouts(src)
        assert n == 2 and out.count("timeout=") == 2
        _compile(out)

    def test_budget_by_filename(self):
        out, n = add_subprocess_timeouts('import subprocess\nsubprocess.run(["x"])\n',
                                         "llm.py")
        assert n == 1 and "timeout=60" in out
        out, n = add_subprocess_timeouts('import subprocess\nsubprocess.run(["x"])\n',
                                         "file_processor.py")
        assert n == 1 and "timeout=600" in out


class TestRepoGuard:
    def test_every_repo_call_is_hardened(self):
        """Guard: a NEW unprotected subprocess call fails this test."""
        violations = []
        for path in sorted(ROOT.rglob("*.py")):
            if set(path.parts) & {"tests", ".venv", "venv", "node_modules",
                                  "__pycache__"}:
                continue
            try:
                src = path.read_text(encoding="utf-8")
                tree = ast.parse(src)
            except (OSError, UnicodeDecodeError, SyntaxError):
                continue
            if "subprocess." not in src:
                continue
            _, pending = add_subprocess_timeouts(src, path.name)
            if pending:
                violations.append(f"{path.relative_to(ROOT)}: {pending}")
        assert not violations, (
            "subprocess calls without timeout (run "
            "apply_repo_subprocess_timeouts() to fix): " + ", ".join(violations))

    def test_splice_is_idempotent_over_repo(self):
        for path in sorted(ROOT.rglob("*.py")):
            if set(path.parts) & {"tests", ".venv", "venv", "__pycache__"}:
                continue
            try:
                src = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if "subprocess." not in src:
                continue
            out, n = add_subprocess_timeouts(src, path.name)
            assert n == 0, f"{path} not idempotent ({n} pending)"
            assert out == src
