# Release notes

This repository has no tagged or published releases yet. Keep changes under
**Unreleased** until the first release version is chosen and published.

## Bug hunt — systematic review of Batches E–I (2026-12-17)

Findings and fixes from a full review of the new code plus pattern
sweeps (artifacts, `== None`, blocking sleeps in async, pyflakes over
every touched file, YAML/TOML/JS validation, double suite runs):

**Real bugs fixed**

1. `_speak_text` added the *running total* of synth time to `tts_ms`
   once per sentence — quadratic over-count once sentence-TTS landed.
   Now each sentence contributes its own duration.
2. Barge-in called `interrupt()` directly on the mic capture thread;
   `interrupt()` touches Qt widgets (`write_log`, `set_state`).
   Now dispatched via `loop.call_soon_threadsafe` — same path as the
   phone-stop button.
3. WebSocket reconnect kept a detached live-bubble reference after
   clearing the feed (later partials updated an invisible node), and
   retried forever on close code 4001 (expired token — the server can
   only reject it). Both fixed.
4. Device-panel populate could fire its change handlers on a
   re-populate and save `None` over the configured device — signals
   now blocked during refill.

**Stale code removed** — unused `chat` import in `_chat_turn`,
dead `any_audio`, `last_err` assigned-but-never-read in `chat_stream`
(now logged on fallback), unused `CONFIG_FILE` import, test imports.

**Verified clean** — no `if False` editing artifacts, no `== None`,
all `time.sleep` only in worker threads, `compileall` over the whole
tree exits 0, ci.yml/release.yml parse as YAML, pyproject parses as
TOML, app.html JS parses, suite run twice (371 passed both), ruff
gate green, CI 16/16 on the batch head.

## Batch I — barge-in: talk over the assistant to stop it (2026-12-17)

Item B1 — final item of the two 12-item improvement lists:

- **Barge-in** — while the assistant is speaking, a LOUD voice held
  for 0.5 s cancels the answer (`interrupt()`, same path as ESC/⏹).
  The trigger bar is 2.5× the configured speech threshold with a floor
  of 1800 RMS because the capture path has no echo cancellation — the
  assistant's own speaker output must never self-interrupt.
  Configurable: `"barge_in": false` in `api_keys.json` disables it
  (default on).
- Tests: +3 → 371 pass, ruff gate green.

With this entry, all 12 + 12 items from both improvement lists are
shipped (Batches E–I).

## Batch H — ops hardening: failover, persistence, gates (2026-12-17)

Items B5 + B7–B12:

- **Transient provider failover (B8)** — rate limits (429), 5xx and
  dropped connections now fall back to the built-in brain instead of
  killing the turn; auth/config errors still raise so the user hears
  the real cause. Tested both directions.
- **Chat history persistence (B5)** — dashboard history is backed by
  `data/history.jsonl` (audio excluded): last 300 entries replayed
  after restart, file compacted at boot if it grows past 4000 lines.
- **Memory viewer (B7)** — new `GET /api/memory` (auth) + a 📖 memory
  button in the learned-fixes overlay rendering categories/entries.
- **WebSocket auto-reconnect (B9)** — the phone UI reconnects with
  exponential backoff (1s→10s), clears old chat lines before server
  replay so messages don't duplicate, and keeps buttons working
  against the live socket.
- **Corrupt-config quarantine (B10)** — an unparsable primary config
  is renamed `.corrupt` (evidence preserved) before falling back to
  `.bak`.
- **Lint gate (B11)** — `Adhithiya AI-main/pyproject.toml` is the
  single source of truth for ruff (`E9,F63,F7,F82,F541`); CI runs
  plain `ruff check .` so local and CI can't diverge. The 8 empty
  f-strings (F541) were auto-fixed.
- **Coverage floor (B12)** — `fail_under = 35` (suite currently ~40%):
  a collapse guard for deleted suites/import breakage, verified to
  fail a low-coverage run locally.
- Tests: +10 → 368 pass, ruff gate green.

## Batch G — streaming LLM, sentence TTS, live phone UX (2026-12-17)

Items A1 + B2/B3/B6:

- **Sentence-wise TTS (A1)** — `_speak_text` now synthesises the answer
  sentence-by-sentence: the first sentence starts playing while the
  rest is still generating. First-audio latency ≈ synth(sentence 1)
  instead of synth(everything). Each sentence is relayed to phones as
  it finishes; turn state is always released even if a sentence fails.
- **Streaming chat (B2)** — new `core.llm.chat_stream()` yields
  `{"delta"}` chunks then one authoritative final result; falls back to
  non-streaming `chat()` on any failure (tested: mid-stream drops,
  non-streaming backends). The tool loop consumes it and forwards
  throttled `{"type":"partial"}` messages to the dashboard; the web UI
  renders a live typing bubble that is cleared before the final log.
- **Phone stop button (B3)** — ⏹ in the dashboard footer sends
  `{"type":"stop"}` → `set_stop_callback` → `interrupt()` (same
  semantics as desktop ESC).
- **Live state (B6)** — `{"type":"state"}` broadcasts (thinking before
  each LLM call, speaking/idle from `set_speaking`); the status pill
  shows Thinking…/Speaking… and restores Active/Sleeping on idle.
- Tests: +10 → 358 pass, ruff clean; app.html JS parse-checked.

## Batch F — speaker selector, stable device identity, hotplug recovery (2026-12-17)

Items A8–A12 from the device list:

- **Speaker (output) selector** — `get/save_audio_output_device` in
  config, a second combo in the audio diagnostics panel, `device=` on
  the playback `RawOutputStream` (applies next turn — the stream is
  per-turn), and the test tone now honours the selection too.
- **Name-based device identity** — combos store the device NAME as the
  stable ID (indexes shift on USB replug → wrong-device bugs); legacy
  numeric configs still resolve on first load. Entry 0 is always
  "System default"; labels show channel counts.
- **Live apply + hotplug recovery** — mic loop reopens when the
  configured input device changes (no restart), falls back to the
  system default when a device vanishes (retrying the real device
  after 60 s), and reopens on stream errors instead of dying until
  relaunch (previously any mic exception killed voice permanently).
- **Device visibility** — `/api/health` now carries `devices`
  (selected input/output + device counts, null when no audio stack).
- Tests: +7 → 348 pass, ruff clean.

## Batch E — latency quick-wins + per-stage metrics (2026-12-17)

Items A2–A7 + B4 from the delay/device lists:

- **Adaptive end-of-speech silence** (`_end_silence_seconds`, main.py):
  the fixed 0.8 s wait is now ~0.55 s after a strong, clean stop and
  ~0.85 s only when the last voiced frame was fading near the VAD
  threshold (a trailing word that would be chopped). `end_silence_ms`
  in config overrides the base (300–2000).
- **Faster speech-start on calibrated mics** — a user-calibrated VAD
  threshold now opens the mic after ONE ~64 ms frame; the auto
  noise-floor path keeps its 2-frame confirmation.
- **Whisper prewarm** — `_ensure_offline_hearing` now instantiates the
  faster-whisper model in a background daemon thread, so utterance #1
  no longer pays the multi-second cold load (and any download happens
  during startup, not mid-sentence).
- **Interactive STT/TTS timeouts** — Groq STT 60 s → 12 s per request
  (max_retries 2 → 1), cloud TTS bounded at 30 s, Orpheus chunks at
  30 s each: a stalled provider now fails over in seconds instead of
  feeling like a hang.
- **Parallel Orpheus TTS** — the200-char chunks fan out over a bounded
  ThreadPoolExecutor (order preserved by map): N sequential round-trips
  → ~N/4 wall time on multi-sentence answers.
- **Urgent speech pre-emption** — `_speak_text(urgent=True)`: alerts
  and errors from the speaker queue now stop in-flight speech instead
  of waiting up to 120 s behind a long answer (`_wait_playback_idle`
  stays the polite default for conversation turns).
- **Per-stage latency metrics** (`core/metrics.py`): stt/llm/tts/
  first_audio ms accumulated per turn, snapshot in `/api/health`
  (`latency` field), exception-safe everywhere.
- Tests: +11 → 341 pass (one VAD regression test updated to the new
  calibrated-1-frame contract), ruff clean.

## Tier 4 — browser smoke test, failure clustering (2026-12-17)

- **Playwright UI smoke test** (`tests/test_ui_smoke.py` + `ui-smoke` CI
  job): boots the real dashboard on a free port with the REAL app.html,
  launches chromium, seeds the session token before any JS runs, asserts
  the composer/status pill render, opens the 🧠 panel, and waits for the
  learned list to actually fill (health line / entries / empty state).
  `importorskip` locally; the CI job installs chromium `--with-deps`.
- **Failure clustering** (`cause_signature` in memory/self_learning.py):
  every learned issue now carries a normalized `cause` key — uuids,
  hex addresses, numbers (ports/codes), and file paths are stripped so
  "connection refused on port 8080" and "…port 9090" group together.
  Tagged at creation (new-issue + merge branches of `learn_from_failure`);
  `consolidate_learned()` backfills legacy issues, sorts each tool's list
  so identical causes sit adjacent, and returns a `causes` count;
  `summarize_learned()` appends "Grouped into N distinct failure causes."
  when there is more than one; `learned_entries()` exposes `cause` per fix.
- Tests: +7 → 330 pass (3 skipped: UI smoke needs chromium), ruff clean.

## Tier 3 — dependency audit, secret scanning, CSP, dependabot (2026-12-17)

- **pip-audit CI job** (run locally first, as always): the audit found
  **3 known vulns in soupsieve 2.10** (CVE-2026-126190/126191/126193,
  fixed in 3.0.2/4.0.0) as a beautifulsoup4 transitive dep — so the CI job
  ships **report-only** (`continue-on-error: true`) with a comment
  explaining exactly when to flip it to blocking. Command:
  `pip_audit -r "Adhithiya AI-main/requirements.txt"`.
- **Secret scanning** (`scripts/scan_secrets.py`): scans all git-tracked
  text files for AWS/GitHub/Slack/OpenAI/Groq token shapes, private-key
  blocks, and quoted generic secrets; ±3-line allow-list window spares
  redaction-test fixtures and `sk-test…`/`fake`/`example` placeholders.
  Verified both ways: repo clean (123 files) AND a planted
  `api_key = "…"` is caught. Wired as a blocking CI job.
- **CSP + security headers** on every dashboard response: `default-src
  'self'`, `script-src` allow-listing `'unsafe-inline'` (the panel's
  inline onclick handlers) and cdn.jsdelivr.net (CryptoJS fallback),
  `frame-ancestors 'none'` + `X-Frame-Options: DENY`,
  `base-uri/form-action 'self'`, `object-src 'none'`, `nosniff`,
  `Referrer-Policy: no-referrer`.
- **Dependabot** (`.github/dependabot.yml`): weekly PRs for pip
  (`/Adhithiya AI-main`) and github-actions (`/`).
- Tests: +9 → 323 pass (CSP headers, scanner catch/spare/repo-clean,
  workflow+dependabot guards), ruff clean.

## Tier 2 — rotating logs, /api/health, crash guard, release automation (2026-12-17)

- **Structured logging with rotation** (`core/log.py`): `log()`/`log_error()`
  dual-write — the SAME line still prints (console UX and any output
  assertions unchanged) and lands in `<data_dir>/logs/app.log` via a
  RotatingFileHandler (5 MB × 3 backups). Migrated the high-value
  diagnostics: all 10 `[LLM]` fallback/model prints, main.py turn/learn
  errors, dashboard lifecycle errors. Frozen Windows builds already
  redirect stdout — this covers source runs, the dashboard box, and CI.
- **`GET /api/health`** (auth): provider, model, learned fix/proven counts,
  uptime — no network calls. The 🧠 panel now shows
  `provider · model · N fixes (P proven) · up Xm` as a status line.
- **Crash guard**: `sys.excepthook` + `threading.excepthook` →
  `[CRASH]` + traceback into app.log for BOTH the main thread and every
  worker thread (dashboard server, tts, research, stt) — uncaught
  exceptions no longer vanish with the console.
- **Tag → Release automation** (`.github/workflows/release.yml`): pushing a
  `v*` tag builds the Windows exe (same PyInstaller steps as
  windows-package.yml) and attaches it to a GitHub Release
  (`gh release create`, `contents: write`; re-runs upload with `--clobber`).
- **Workflow YAML guard**: tests parse every `.github/workflows/*.yml`,
  assert jobs/runs-on exist, release is tag-gated with write permission,
  and CI keeps pipefail+coverage — the unquoted-colon class of bug can
  never silently return.
- Tests: +9 → 314 pass, ruff clean.

## Tier 1 — LLM consolidation, /help, live learn events, backup/restore (2026-12-17)

- **LLM-assisted consolidation** (`consolidate_learned_llm` in
  memory/self_learning.py) — the deferred "deep clean": one model call
  merges overlapping **proven** fixes into canonical notes. Gated like every
  other learning action: ≥2 proven fixes required, 24h cooldown persisted
  in `_meta` (consumed up-front so a failing model can't cause a startup
  retry storm), proposed merges are index/text-validated, and any bad JSON
  or exception changes nothing. Runs once in the background runner thread
  right after the mechanical pass.
- **`/help` command** — `/help` (aliases `/commands`, `/?`) recites every
  local text command; nothing listed them before.
- **Live learn events** — when a verified fix is saved, the dashboard
  websocket now pushes `{"type":"learn"}`; the phone shows a 🧠 toast and
  refreshes the learned panel if it's open (dashboard/server.py broadcast
  already existed — main.py now emits, app.html consumes).
- **Backup / restore** — `GET /api/backup` streams a zip of
  `config/api_keys.json` + `memory/*.json` + `core/prompt.txt`;
  `POST /api/restore` validates every member (paths + JSON) BEFORE writing
  anything, with a 50 MB cap, zip-slip guard, and allow-listed paths only.
  ⬇ backup / ⬆ restore buttons live in the 🧠 panel header.
- Session-wide `tests/conftest.py` (prefer-real audio/UI stubs) so every
  test file can import `main`.
- Tests: +15 → 305 pass.

## Testing & DX — real chat e2e, coverage in CI, pre-commit hook (2026-12-08)

- **Chat-ladder end-to-end test** (`tests/test_chat_e2e.py`) — a local
  fake OpenAI-compatible HTTP server plays the gateway: model `m1` returns
  HTTP 404 `model_not_found`, `m2` answers normally. The test drives the
  REAL stack (`llm.chat()` → OpenAI SDK → HTTP) and asserts the ladder
  hits m1, falls back to m2, and returns its text; a second test proves an
  unreachable gateway raises the friendly "Couldn't reach the gateway"
  RuntimeError instead of a raw stack trace.
- **Coverage in CI** — the ubuntu test job now installs `pytest-cov` and
  prints a `term-missing` report. Report-only by design (no fail-under
  gate — a threshold would incentivise meaningless tests).
- **Pre-commit hook** (`.githooks/pre-commit`) — ruff critical rules
  (E9/F63/F7/F82) + `py_compile` on exactly the staged .py files; spaces
  in "Adhithiya AI-main/" handled. Enable once per clone with
  `git config core.hooksPath .githooks` (already enabled in this sandbox).
- Tests: +2 → 282 pass.

## Security — console redaction + configurable dashboard bind (2026-12-08)

- **Credential redaction on every console print** — the tool-call echo
  (`🔧 args`), the tool result echo (`📤 result`), the circuit-breaker
  message, and the `save_memory` value log now pass through
  `redact_for_log()` (memory/self_learning.py). The secret regex was also
  widened: quoted `api_key": "…"` forms plus bare `sk-` / `ghp_` / `xox…` /
  `AIza…` key shapes — learned-fix extraction and logs share the same
  protection.
- **`dashboard_host` config** — the dashboard bind address (both HTTPS
  listeners) is read from config instead of a hardcoded `0.0.0.0`; set
  `127.0.0.1` for local-only access on shared machines. Values are
  validated (IP/hostname characters only) and fall back to the default.
  Documented in the readme config table.
- Tests: +8 (`test_security_hardening.py`) → 280 pass.

## Reliability — circuit breaker, subprocess timeouts, prompt cache, Windows CI (2026-12-08)

- **Per-tool circuit breaker** (`core/circuit.py`) — 3 failures within a
  60 s streak open the circuit for 120 s: `_execute_tool` blocks the call
  before dispatch with a friendly cooling-down message (plus the attached
  learned fix). Half-open after the cooldown lets exactly one probe through;
  any success closes the circuit. Stops a flaky tool from death-spiralling
  inside one turn.
- **Subprocess timeouts everywhere** — AST splice
  (`add_subprocess_timeouts` in core/dev_agent.py) added `timeout=` to **78**
  `subprocess.run/check_output/check_call/call` sites that had none
  (budgets: builtin_brain 1800 s, file_processor/game_updater 600 s,
  llm 60 s, default 30 s; `Popen` intentionally untouched). A repo-guard
  test fails if a NEW unprotected call ever appears, and an idempotency
  test proves the pass is stable.
- **Prompt caching** — `_build_system_prompt` now splits the always-fresh
  time context from the static half (config/memory/learned/prompt/identity),
  which is built once and reused until one of the four source files' mtimes
  moves (`_prompt_static_sig`). The method runs before EVERY API call, so
  this removes most of that per-turn rebuild cost.
- **Config crash-recovery** — `api_keys.json` now keeps a `.bak` of the
  previous file on every save; reads fall back to `.bak` when the primary is
  corrupt or missing (keys survive a mid-write crash).
- **Windows CI job** — new `tests-windows` job (`windows-latest`) runs the
  suite where the `cmd /c`/PowerShell learning paths actually execute.
- Tests: +20 (`test_circuit`, `test_subprocess_timeouts`,
  `test_config_backup`, `test_prompt_cache`) → 272 pass.

## Learning v3 — stats, recipes, consolidation, curation (2026-12-08)

- **Tool reliability in the prompt** — `format_tool_stats_for_prompt`
  (memory/adaptive_learning.py) finally surfaces the `tool_*` counters that
  were being collected but silently skipped: tools with ≥3 runs and a <70%
  success rate are flagged so the model warns the user instead of failing
  repeatedly.
- **Proven success recipes (Voyager-style)** — a clean autonomous run that
  used ≥2 distinct tools commits its flow to `memory/success_recipes.json`
  (`save_recipe`, support-counted near-dup merge, cap 30); recent recipes are
  injected into both the task-runner and main prompts as
  `[PROVEN RECIPES …]` — outcome-verified, explicitly contrasted with
  untrusted web guidance.
- **Startup consolidation** — `consolidate_learned()` runs once in the
  background runner thread: physically drops 3-strike-retired fixes older
  than 30 days, never-tried entries older than 180 days, duplicate guidance,
  and enforces the per-tool/global caps (deterministic, no LLM call).
- **Dashboard curation (human-in-the-loop)** — `GET/DELETE /api/learned`
  (401 without a valid token) plus a 🧠 header panel in the web UI listing
  every fix with PROVEN/retired/unverified badges and a per-fix delete —
  overrides the auto-retry lifecycle by design.
- **`/learned` command** — `/learned` (aliases `/fixes`, `/recipes`) speaks
  a digest: fix counts, proven/retired breakdown, top proven fixes, recipe
  count (transparency without prompting the model).
- Tests: +15 (`test_learned_v3.py`, `test_dashboard_learned.py`) → 250 pass.

## Unreleased

### Python runtime

- Accept any 64-bit Python 3.11+ on Windows (3.14 and 3.15 both work): the
  `run_adhithiya.bat` / `build_windows.bat` launchers no longer hard-require
  exactly 3.14.10+, the offline-hearing install gate covers Windows 3.11–3.15,
  and CI tests and byte-compiles on 3.11–3.15. Windows executable builds stay
  on Python 3.14 in CI for offline Whisper support.

### Windows delivery

- Rename the application folder to `Adhithiya AI-main` and align project and CI
  paths with the new name.
- Add a Windows source launcher (`run_adhithiya.bat`) and a Windows-only build
  path (`build_windows.bat`, `ADHITHIYA-windows.spec`) for a single-file
  `ADHITHIYA.exe`.
- Add a Windows GitHub Actions workflow that builds the executable and uploads
  it as an `ADHITHIYA-Windows` workflow artifact. This is a CI artifact, not a
  published release asset or installer.
- Route system speech through Windows SAPI and add regression coverage for
  platform-specific speech routing and packaging support.

### Provider setup

- Add provider selection from recognized API-key formats and explicit support
  for Groq, OpenAI, and OpenAI-compatible gateways.
- Preserve gateway URL and API-key configuration, with an optional gateway
  model override. A custom or unrecognized key may require an explicit provider
  selection; multiple configured provider keys also require an explicit choice.
- Provider model defaults remain in effect; this change does not add automatic
  model discovery.

### FreeLLMAPI gateway

- Auto-detect FreeLLMAPI unified keys (`freellmapi-…`) as the gateway provider
  in setup's AUTO mode.
- Boot-time gateway health probe (`GET /models` with Bearer auth): the startup
  log now distinguishes "gateway not running", "key rejected", and
  "N models ready" instead of surfacing a raw connection error later.
- Friendlier runtime errors when the gateway is unreachable mid-session.
- One-click **🌐 FREELLMAPI** preset in the setup overlay (provider, base URL
  `http://localhost:3001/v1`, model `auto`).
- README: FreeLLMAPI setup section plus corrected `image_model` /
  `tts_voice` / `stt_model` rows and a new `tts_model` row.

### Self-learning (learn → auto-execute)

- Failed tools and plugins now receive their **on-file verified fix at failure
  moment**: `attach_learned_fix()` appends the evidence-backed guidance for
  that tool/error to the result, so the model retries the same task once with
  the learned approach instead of repeating the broken one (same turn, same
  confirmation gates).
- When background research (`learn_from_failure`) saves a fresh verified fix,
  ADHITHIYA now announces it and queues **one automatic retry turn**
  (`[AUTO-RETRY]`, guarded per tool per session — a failing retry can never
  loop, muted sessions never auto-retry). Previously the fix was saved but the
  action was explicitly never retried.
- Guidance lookup (`find_guidance_for`) matches stored issues to the current
  error by term overlap, surfaces source URLs, and never applies legacy
  entries that lack recorded evidence.
- The autonomous task runner (`core/task_runner.py`) now carries learned
  procedures in its system prompt, so multi-step jobs don't rediscover the
  same failed approach.
- New tests: `tests/test_learned_fix.py` (4).

#### Self-learning v2 (research-backed upgrade)

Grounded in Reflexion (NeurIPS 2023), PALADIN, AgentDebug, Voyager, and 2025–26
memory-consolidation research:

- **Outcome grading loop** — every execution's *real* result now grades the
  fix that was attached on the previous failure (`note_execution_outcome`,
  environment signal, never model self-report). Each issue tracks
  `applied / confirmed / missed` plus a bounded episodic `log`
  ("2026-12-08 ok/miss") that gets cited in later attachments.
- **Proven vs retired** — 2 confirmations → `PROVEN Nx` (ranked first in
  prompts and retrieval); 3 misses with 0 confirmations → **retired** and
  never applied again (anti self-reinforcing-error gate).
- **Confidence-ranked retrieval** — scoring = term relevance + Bayesian
  confidence + proven bonus + recency decay − miss penalty (replaces
  first-term-match-wins).
- **Structured reflection in retries** — attachments now demand a one-line
  diagnosis ("WHY the previous attempt failed") before the retry, and carry
  a warning when the same fix already failed (with the episodic log line)
  or a `PROVEN` marker when it has worked before.
- **Consolidation** — near-duplicate guidance merges into the existing
  issue with a `support` count instead of appending copies (support-conserving
  dedup); `format_learned_for_prompt` tags every entry
  `[PROVEN Nx | previously failed — verify | unverified]` and sorts proven first.
- Tests: +8 (`test_learned_fix.py` now 12) — 235 passed, 3 skipped.

### Safety and security

- `desktop_control` `action=task` (executes model-generated code) now requires
  explicit user confirmation, closing a prompt-injection path to code execution.
- Remove all `shell=True` subprocess calls: xrandr brightness is parsed
  in-process, the VS Code launcher resolves binaries via `shutil.which` with
  correct batch-file quoting (and no longer reports success when VS Code is
  missing), and the dashboard firewall helper runs through `cmd /c` with a
  hidden window.
- Reminders: fired Task Scheduler entries and launchd plists are deleted after
  firing (no more dead jobs), task XML paths are escaped, and frozen builds
  schedule a real interpreter (or a native `.vbs`/`.sh` fallback) instead of
  relaunching the app itself.
- Dashboard: session tokens expire (sliding 12 h) and are pruned; logins lock
  for repeated key guesses (429 after 5 failures / 5 min); `esc()` in the web
  UI now escapes quotes; CryptoJS is fetched lazily at server start instead of
  at import time.
- `tempfile.mktemp` → `mkstemp` for the wallpaper temp file; drop the
  abandoned `win10toast` dependency.
- Replace deprecated `asyncio.get_event_loop()` with `get_running_loop()`
  at all call sites (policies are removed in Python 3.16).

### Testing and CI

- New ruff lint job (E9/F63/F7/F82 — syntax, comparison, and undefined-name
  errors only) so real bugs fail CI without a full style migration.
- New tests: gateway health probe (4), reminder scheduler internals (3),
  dashboard auth — login lockout, token expiry, one-time key replay (4).
  Suite now at 223 passed / 3 skipped.

### Documentation

- Refresh the README and architecture documentation for the folder rename,
  provider/key setup, gateway configuration, and Windows source and `.exe`
  workflows.
