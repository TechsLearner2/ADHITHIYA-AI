"""scripts/scan_secrets.py must catch real-shaped secrets and spare fakes."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(ROOT))

from scripts.scan_secrets import scan  # noqa: E402


def _scan_text(tmp_path, text, name="sample.txt"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return scan([p])


def test_catches_aws_key(tmp_path):
    findings = _scan_text(
        tmp_path, 'id = "AKIAIOSFODNN7QWERTY1"\n')
    assert findings and "AWS" in findings[0]


def test_catches_assigned_secret(tmp_path):
    findings = _scan_text(
        tmp_path, 'password = "Hunter2SecretValue9999"\n')
    assert findings and "Assigned secret" in findings[0]


def test_catches_private_key_block(tmp_path):
    findings = _scan_text(
        tmp_path, "-----BEGIN RSA PRIVATE KEY-----\nMIIE\n")
    assert findings and "Private key" in findings[0]


def test_spares_test_fixtures(tmp_path):
    text = (
        'cfg = {"openai_api_key": "sk-test-fixture123456789012345"}\n'
        'for secret in ("xoxb-1234567890-abcdef"):\n'
        '    out = redact_for_log(secret)\n'
        'assert secret not in out\n'
    )
    assert _scan_text(tmp_path, text) == []


def test_repo_scan_is_clean():
    """The real repo must stay secret-free (CI runs the same entrypoint)."""
    import scripts.scan_secrets as ss
    files = ss.iter_tracked_files()
    assert len(files) > 50          # sanity: it actually found the tree
    assert scan(files) == []
