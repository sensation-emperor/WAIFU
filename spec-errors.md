# Spec — Errors (`spec-errors.md`)

> Failure behavior of WAIFU across backend, Android, and setup flows. The backend has error frame support in the protocol; the gap is *coverage* (no tests) and *visibility* (logs are committed artifacts, not managed).

## 1. Protocol-level errors (backend)

- `ErrorPayload` frame exists in the schema (`schemas.py`); `documentation/api_reference.md` documents error framing (preserved).
- `validate_env.py` preflights: missing models/servers/config → actionable messages.
- `setup_backend.bat` checks python presence, pip install (warns, continues), config existence, then validate_env; documented exit codes.

## 2. Runtime failure inventory (source-informed)

| # | Scenario | Behavior |
| --- | --- | --- |
| E1 | llama-server down | BrainClient connect failure → likely error frame/retry (unverified — no dedicated retry/backoff verified) |
| E2 | GPT-SoVITS down | TTS fallback to edge-tts (engine has fallback branch) |
| E3 | edge-tts offline | TTS failure propagates as error frame |
| E4 | Phone disconnect mid-audio | WS close handling; session teardown (concurrency doc) |
| E5 | Chroma/SQLite corrupt | db_manager exceptions → logged; recovery manual |
| E6 | Config parse error | `load_config` logs error, continues with empty CONFIG (silent defaults!) |
| E7 | Whisper model missing on phone | falls back to `SpeechRecognizer` (by design) |
| E8 | Notification listener not enabled | device-level denial; no in-app promotion verified (U2) |

## 3. Logging

- RotatingFileHandler (`waifu_server.log` — 0 B current, `.3` 1 MB old committed) — **logs accumulate without management policy**; committed logs = hygiene + privacy risk (roadmap #2).
- No structured logging (JSON) — grep-based debugging.

## 4. Gaps & targets

| Gap | Fix (roadmap) |
| --- | --- |
| Unhandled E6-silent-default | Fail-fast on invalid config; #5/#11 |
| No retries on LLM/TTS | #11 (tests + backoff) |
| Logs policy | #2 (rotate off-repo, gitignore) |
| No error telemetry UI in app | #15 (polish) |

## Related
- Protocol: `documentation/api_reference.md` · Backend: [spec-backend.md](spec-backend.md) · CI: [spec-ci.md](spec-ci.md)