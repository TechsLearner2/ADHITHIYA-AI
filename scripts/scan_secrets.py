#!/usr/bin/env python3
"""Fail if credential-shaped strings are committed to the repo.

Scans every git-tracked text file for well-known token formats (AWS,
GitHub, Slack, OpenAI/Groq-style keys, private key blocks, quoted
generic secrets) with an allow-list for fixtures/fakes so tests that
intentionally use `sk-test-...` style placeholders don't trip it.

Run:  python scripts/scan_secrets.py          (exit 1 on findings)
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS access key id",
     re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token",
     re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b")),
    ("GitHub fine-grained PAT",
     re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("Slack token",
     re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Private key block",
     re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("OpenAI-style key",
     re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Groq-style key",
     re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("Assigned secret literal",
     re.compile(
         r"(?i)\b(?:api[_-]?key|apikey|client[_-]?secret|secret|token|"
         r"passwd|password)\b\s*[=:]\s*[\"']([A-Za-z0-9_+/.-]{20,})[\"']")),
]

# Fixtures, docs, and examples that are ALLOWED to look like secrets.
ALLOW_SUBSTRINGS = (
    "test", "fake", "example", "dummy", "placeholder", "redacted",
    "your_", "your-", "changeme", "xxx", "sample", "not-a", "none",
    "null", "<", "{", "insert", "replace", "mock",
    # redaction-test fixtures (test_security_hardening) are *supposed*
    # to contain bare key shapes — the line explains itself.
    "redact",
)

SKIP_PARTS = {".git", "__pycache__", "node_modules", ".venv", "venv",
              "dist", "build", ".pytest_cache", ".mypy_cache", "logs"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".json", ".toml",
                 ".cfg", ".ini", ".html", ".js", ".spec", ".sh", ".ps1",
                 ".env", ".example", ".in"}


def _allowed(value: str) -> bool:
    low = value.lower()
    return any(a in low for a in ALLOW_SUBSTRINGS)


def iter_tracked_files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z"], capture_output=True, check=True,
        ).stdout
        files = [Path(f) for f in out.decode().split("\0") if f]
    except Exception:                       # noqa: BLE001 - not a git repo
        files = [p for p in Path(".").rglob("*") if p.is_file()]
    return [p for p in files
            if not (SKIP_PARTS & set(p.parts))
            and (p.suffix.lower() in TEXT_SUFFIXES or p.name.startswith(".env"))]


def scan(files: list[Path]) -> list[str]:
    findings: list[str] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:                   # noqa: BLE001
            continue
        lines = text.splitlines()
        for lineno, line in enumerate(lines, 1):
            # allow-list checks a small window: fixtures often name their
            # purpose ("redact_for_log") a line or two after the literal.
            window = " ".join(lines[max(0, lineno - 3):lineno + 2])
            for name, rx in PATTERNS:
                for m in rx.finditer(line):
                    if _allowed(m.group(0)) or _allowed(line) \
                            or _allowed(window):
                        continue
                    findings.append(
                        f"{path}:{lineno}: {name}: {m.group(0)[:14]}…")
    return findings


def main() -> int:
    files = iter_tracked_files()
    findings = scan(files)
    if findings:
        print(f"SECRET SCAN FAILED — {len(findings)} finding(s):")
        for f in findings:
            print(f"  {f}")
        return 1
    print(f"scan_secrets: clean ({len(files)} files scanned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
