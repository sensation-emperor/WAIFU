# Research Log (`research-log.md`)

> Evidence trail for WAIFU. Part A = primary-source audit. Part B = web research. Part C = conclusions; Part D = limits.

## Part A — Primary-source audit (remote, via GitHub API; default branch **master**)

### A.1 Repository shape
- Public (`sensation-emperor/WAIFU`), **default branch `master`** (initial tree query on `main` 404'd — branch gotcha recorded), created 2026-06-17; pushed 2026-12-18.
- 112 blobs; tracks: `laptop/` (Python backend incl. server.py 32 KB, log_panel.py 67 KB, brain_client, db_manager, tts_engine, vlm_engine, scheduler, schemas, protocol_utils, personalities.json, requirements.txt, config.json.template), `phone/` (Android: Kotlin Compose, whisper JNI + vendored ggml headers, MediaPipe tasks 13 MB, gradle catalog), `documentation/` (8 pre-existing docs ≈ 65 KB), root helpers (`setup_backend.bat`, `export_project.py`, `project_code_dump.txt` 31.7 MB, `reference_audio.wav` 6 MB).
- Commits: `a0dbae5` "e" (2026-06-17), PR #1 (`9e2d42e` chroma schema), PR #2 (`4321f6d` config+database), README showcase PR #3 (`5d50cb9`), CONTRIBUTING/SECURITY/issue-template (2026-12-18).

### A.2 Verified code facts
- **Manifest permissions:** INTERNET, CAMERA, RECORD_AUDIO, KILL_BACKGROUND_PROCESSES, REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, SYSTEM_ALERT_WINDOW, FOREGROUND_SERVICE(+MICROPHONE); `BIND_NOTIFICATION_LISTENER_SERVICE`; `usesCleartextTraffic="true"`; `allowBackup="true"`; sensorLandscape + PiP.
- **Backend:** `websocket_host: "0.0.0.0"`, port 8765; `load_config` silent-continue on parse error; quiet-hours boundary logic; pygetwindow optional import.
- **Config template leaks `C:\Users\kaush\…`** (author path); GPT-SoVITS :9880, llama-server :8080, moondream2 (`vlm_enabled: false`), personality `tsundere`, `prompt_lang: "en"`.
- **Committed artifacts:** `project_code_dump.txt` 31,692,360 B; `waifu_server.log.3` 1,032,149 B; `chroma.sqlite3` 188,416 B; `waifu_memory.db` 28,672 B; `raw_response.wav` 32,044 B; `reference_audio.wav` 6,133,292 B; `slt_embedding.npy` 15 B; 7 pyc files; `face_landmarker.task` 3.7 MB + `pose_landmarker.task` 9.4 MB.
- `.gitignore` covers `*.wav`, `*.sqlite3`, `chroma_db/` — artifacts predate it (or were force-added).
- `.github/` = `ISSUE_TEMPLATE/bug_report.yml` **only** (no CI, no dependabot).
- No LICENSE file (root listing).

### A.3 Not verifiable
- Runtime loop behavior (no backend run; no Android build — remote-first); LLM/TTS/VLM live inference; whether committed DBs contain real memory content (do not download personal data — recommend purge).

## Part B — Web research (1 round)

- **NotificationListenerService security (PTKD Journal)** — https://ptkd.com/journal/android-notification-listener-service-security — notification listeners read the full notification stream (sensitive), granted via a special settings screen, and restricted/scrutinized by Google Play. *Applied:* [security.md](security.md) S2; roadmap #6.
- **whisper.cpp (ggml-org)** — https://github.com/ggml-org/whisper.cpp — MIT-licensed Whisper port in C/C++ with quantization. *Applied:* license notes, [terms-of-service.md](terms-of-service.md) §3.
- **GPT-SoVITS** — https://gpt-sovits.org/ and https://forkalt.com/tools/gpt-sovits/ — open-source few-shot voice cloning (≈5 s reference; MIT per forkalt). *Applied:* voice-cloning facts/license; roadmap #8.
- **MediaPipe Face Landmarker (Google AI Edge)** — https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker — on-device face landmark/expression detection; base for the eyes/pose features. *Applied:* [spec-engine.md](spec-engine.md) §1.

## Part C — Conclusions applied

1. WAIFU is the **privacy-heaviest repo** in the portfolio: notification + camera + mic + voice cloning + long-term memory → the docs lead with consent and exposure facts.
2. The **artifacts problem is acute** (57 MB incl. possible memory DBs and a code dump) — roadmap #2 with a CI guard.
3. **Cleartext 0.0.0.0 WebSocket** with no auth is the top security finding (S1).
4. Existing `documentation/` is genuinely good — preserved and cross-linked rather than duplicated.
5. No LICENSE and no CI round out the missing baseline.

## Part D — Limits

- No runtime execution (Python/Android); permission-behavior and error-path claims are source-informed.
- Committed DB contents deliberately not inspected (personal data); purge recommended regardless.
- Android build (AGP 9.0.1/Kotlin 2.3.20 future versions) not executed.

## Related
- Findings land in: [security.md](security.md), [privacy-policy.md](privacy-policy.md), [spec-data.md](spec-data.md), [roadmap.md](roadmap.md)