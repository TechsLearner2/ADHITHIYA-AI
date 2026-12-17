

# ── subprocess timeout injection (repo-wide hardening pass) ──────────────────
#
# A hung `subprocess.run(...)` with no timeout freezes a whole tool
# execution (and on Windows the console) forever. This pass finds every
# subprocess.run/check_output/check_call/call that lacks an explicit
# timeout and splices one in. timeout is keyword-only in all four APIs, so
# appending it can never collide with positional arguments.

_SUBPROCESS_TIMEOUTS = {
    "builtin_brain.py": 1800,   # long research loops need head-room
    "file_processor.py": 600,
    "game_updater.py": 600,     # big downloads/patches
    "llm.py": 60,
}
_DEFAULT_TIMEOUT = 30
_TIMEOUT_FUNCS = {"run", "check_output", "check_call", "call"}


def add_subprocess_timeouts(src: str, filename: str = "") -> tuple[str, int]:
    """Splice ``timeout=N`` into subprocess calls that lack one.

    Returns (new_source, count). Pure and idempotent — calling it on
    already-hardened source returns the input unchanged with count 0.
    """
    import ast
    from pathlib import Path as _P

    tree = ast.parse(src)
    budget = _SUBPROCESS_TIMEOUTS.get(_P(filename).name, _DEFAULT_TIMEOUT)
    ends: set[tuple[int, int]] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if not (isinstance(f, ast.Attribute)
                and isinstance(f.value, ast.Name)
                and f.value.id == "subprocess"
                and f.attr in _TIMEOUT_FUNCS):
            continue
        if any(kw.arg == "timeout" for kw in node.keywords):
            continue
        if any(isinstance(a, ast.Starred) for a in node.args):
            continue                     # *args — can't append safely
        if not node.args or node.end_lineno is None:
            continue
        if node.end_col_offset < 1:
            continue
        # end_col_offset sits just PAST the ')' — step back onto it so the
        # insertion lands before the closing paren.
        ends.add((node.end_lineno, node.end_col_offset - 1))
    if not ends:
        return src, 0

    lines = src.splitlines(keepends=True)
    count = 0
    for line_no, col in sorted(ends, reverse=True):
        idx = line_no - 1
        if not (0 <= idx < len(lines)):
            continue
        line_text = lines[idx]
        before, after = line_text[:col], line_text[col:]
        if not after.lstrip().startswith(")"):
            continue                     # unexpected — leave it alone
        # Look backwards past any whitespace (possibly onto previous lines)
        # for an existing trailing comma — `run(a,⏎)` must not become
        # `run(a,⏎, timeout=…)`.
        flat = "".join(lines)
        pos = sum(len(lines[i]) for i in range(idx)) + col
        k = pos - 1
        while k >= 0 and flat[k] in " \t\r\n":
            k -= 1
        if k >= 0 and flat[k] == ",":
            insertion = f"timeout={budget} "     # comma already there
        else:
            insertion = f", timeout={budget} "
        lines[idx] = before + insertion + after
        count += 1
    return "".join(lines), count


def apply_repo_subprocess_timeouts(root: str = ".") -> int:
    """Hardening pass over the whole source tree (skips tests/ and venvs)."""
    from pathlib import Path as _P
    total = 0
    for path in sorted(_P(root).rglob("*.py")):
        parts = set(path.parts)
        if parts & {"tests", ".venv", "venv", "node_modules", "__pycache__"}:
            continue
        try:
            src = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "subprocess." not in src:
            continue
        new_src, n = add_subprocess_timeouts(src, path.name)
        if n:
            path.write_text(new_src, encoding="utf-8")
            total += n
            print(f"[timeout] {path}: +{n}")
    print(f"[timeout] total: {total}")
    return total
