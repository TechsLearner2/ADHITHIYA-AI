"""File-backed logging that keeps the console experience intact.

The app is print()-based; frozen Windows builds already redirect stdout to
`app.log`, but everything else (source runs, CI, the dashboard box) loses
diagnostics the moment the terminal closes. `log()`/`log_error()` dual-write:
the SAME line still goes to the console (so UX and any output assertions
stay identical) and to a rotating file under `<data_dir>/logs/app.log`.
"""
import logging
import threading
from logging.handlers import RotatingFileHandler

_MAX_BYTES = 5 * 1024 * 1024     # 5 MB per file
_BACKUP_COUNT = 3                # keep app.log.1..3

_lock = threading.Lock()
_ready = False
_logger = logging.getLogger("adhithiya")
_logger.setLevel(logging.INFO)
_logger.propagate = False


def setup_log() -> None:
    """Attach the rotating file handler once (safe to call repeatedly)."""
    global _ready
    if _ready:
        return
    with _lock:
        if _ready:
            return
        try:
            from memory.config_manager import get_data_dir
            log_dir = get_data_dir() / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(
                log_dir / "app.log", maxBytes=_MAX_BYTES,
                backupCount=_BACKUP_COUNT, encoding="utf-8")
            handler.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s %(message)s"))
            handler._adhithiya_owned = True   # never touch pytest's handlers
            _logger.addHandler(handler)
        except Exception:        # noqa: BLE001 - logging must never break app
            pass
        _ready = True


def log(message: object) -> None:
    """Console + rotating file (info level)."""
    print(message)
    try:
        setup_log()
        _logger.info("%s", message)
    except Exception:            # noqa: BLE001
        pass


def log_error(message: object) -> None:
    """Console + rotating file (error level)."""
    print(message)
    try:
        setup_log()
        _logger.error("%s", message)
    except Exception:            # noqa: BLE001
        pass


def _reset_for_tests() -> None:
    """Drop OUR handler so a test can point get_data_dir somewhere else."""
    global _ready
    with _lock:
        for h in list(_logger.handlers):
            if not getattr(h, "_adhithiya_owned", False):
                continue        # leave pytest's LogCaptureHandler alone
            try:
                h.close()
            except Exception:    # noqa: BLE001
                pass
            _logger.removeHandler(h)
        _ready = False
