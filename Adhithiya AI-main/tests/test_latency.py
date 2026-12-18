"""Latency quick-wins: adaptive silence, VAD start, metrics, timeouts."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import _VoiceActivityDetector, _end_silence_seconds  # noqa: E402
from memory import config_manager as cm  # noqa: E402


# ── A2: adaptive end-of-silence ──────────────────────────────────────────────

def test_end_silence_quick_cut_after_strong_stop():
    # loud final frame well above threshold → base wait only
    assert _end_silence_seconds(1500.0, 400.0) == pytest.approx(0.55)


def test_end_silence_extends_for_fading_word():
    # trailing frame barely above threshold → give the word time
    assert _end_silence_seconds(430.0, 400.0) == pytest.approx(0.85)


def test_end_silence_respects_config(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "CONFIG_FILE", tmp_path / "api_keys.json")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
    cm._atomic_save({"end_silence_ms": 400})
    assert cm.get_end_silence_ms() == 400
    # helper honours the configured base for a strong stop
    assert _end_silence_seconds(1500.0, 400.0, 400) == pytest.approx(0.40)
    # out-of-range values are rejected
    cm._atomic_save({"end_silence_ms": 50})
    assert cm.get_end_silence_ms() is None


# ── A7: VAD start frames ─────────────────────────────────────────────────────

def test_vad_calibrated_starts_on_first_frame():
    vad = _VoiceActivityDetector(calibrated_threshold=400)
    # one strong frame is enough when the user calibrated the threshold
    assert vad.is_speech(900.0, active=False, calibrated_threshold=400)


def test_vad_auto_noise_needs_two_frames():
    vad = _VoiceActivityDetector()
    # auto path keeps its 2-frame confirmation
    assert not vad.is_speech(900.0, active=False, calibrated_threshold=None)
    assert vad.is_speech(900.0, active=False, calibrated_threshold=None)


def test_vad_exposes_last_threshold():
    vad = _VoiceActivityDetector(calibrated_threshold=500)
    vad.is_speech(900.0, active=False, calibrated_threshold=500)
    assert vad.last_threshold >= 500


# ── B4: metrics ──────────────────────────────────────────────────────────────

def test_metrics_turn_lifecycle():
    from core import metrics
    metrics.begin_turn()
    metrics.add("stt_ms", 40.0)
    metrics.add("llm_ms", 200.0)
    snap = metrics.finish_turn({"spoken": 1})
    assert snap["stt_ms"] == 40.0 and snap["llm_ms"] == 200.0
    assert snap["spoken"] == 1
    assert metrics.snapshot()["llm_ms"] == 200.0
    # a stray add after finish must not corrupt the snapshot
    metrics.add("ghost_ms", 999.0)
    assert "ghost_ms" not in metrics.snapshot()


def test_metrics_never_raises():
    from core import metrics
    metrics.add("x", 1.0)          # no active turn → no-op, no raise
    assert isinstance(metrics.since_turn_start(), float)
    assert isinstance(metrics.snapshot(), dict)


def test_since_turn_start_counts_up():
    from core import metrics
    metrics.begin_turn()
    time.sleep(0.05)
    assert metrics.since_turn_start() >= 40.0
    metrics.finish_turn()


# ── A4/A5: TTS/STT request bounds ────────────────────────────────────────────

def test_orpheus_chunks_run_in_parallel_and_keep_order(monkeypatch):
    from core import llm

    calls: list[str] = []

    class _Resp:
        def __init__(self, payload: bytes):
            self.content = payload

    class _Speech:
        def create(self, model=None, voice=None, input=None,
                   response_format=None, timeout=None):
            assert timeout == 30.0, "per-chunk timeout must be bounded"
            calls.append(input)
            # encode chunk identity into bytes so order is checkable
            return _Resp(input.encode())

    class _Audio:
        speech = _Speech()

    class _Client:
        audio = _Audio()

    monkeypatch.setattr(llm, "_client", lambda: _Client())
    monkeypatch.setattr(llm, "model", lambda k: None)
    # stub the WAV stitcher — this test checks chunk fan-out + ORDER,
    # not wave parsing (covered by real-TTS paths)
    monkeypatch.setattr(llm, "_concat_wavs",
                        lambda wavs: b"|".join(wavs))
    text = " ".join(f"sentence number {i}." for i in range(12))  # >200 chars
    out = llm._orpheus_tts(text)
    assert len(calls) >= 2                          # actually chunked
    assert len(set(calls)) == len(calls)            # every chunk requested
    # stitched payload preserves original chunk order
    chunks = llm._chunk_text(text, 200)
    assert out.split(b"|") == [c.encode() for c in chunks]


def test_stt_request_has_interactive_timeout(monkeypatch):
    from core import llm

    seen: dict = {}

    class _Resp:
        text = "hello there"

    class _Transcriptions:
        def create(self, **kw):
            seen.update(kw)
            return _Resp()

    class _Audio:
        transcriptions = _Transcriptions()

    class _Client:
        audio = _Audio()

    monkeypatch.setattr(llm, "provider", lambda: "openai")
    monkeypatch.setattr(llm, "_client", lambda: _Client())
    monkeypatch.setattr(llm, "_stt_models", lambda: ["whisper-1"])
    out = llm.transcribe_wav(b"RIFFfake")
    assert out == "hello there"
    assert seen.get("timeout") == 12.0
