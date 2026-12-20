# Glossary (`glossary.md`)

> Terms used across the WAIFU documentation, defined as used here.

## Companion domain

- **WAIFU** — "Whisper-based Avatar & Interface Frontend Utility"; the local AI voice/vision companion ([README.md](README.md)).
- **Backend (`laptop/`)** — Python asyncio server: WebSocket, LLM/TTS/VLM engines, memory, scheduler, monitor ([spec-backend.md](spec-backend.md)).
- **Android client (`phone/`)** — Kotlin/Compose UI with avatar eyes, STT, camera landmarking, notification listener ([spec-engine.md](spec-engine.md)).
- **BrainClient** — the LLM client (llama-server / OpenAI-compatible) ([spec-backend.md](spec-backend.md) §2).
- **TTS engine** — GPT-SoVITS (few-shot cloning, MIT) + edge-tts fallback ([spec-backend.md](spec-backend.md) §2).
- **VLM engine** — moondream2 captions, default off ([spec-backend.md](spec-backend.md) §2).
- **GPT-SoVITS** — open-source few-shot voice cloning (≈5 s reference) ([research-log.md](research-log.md) B.2).
- **whisper.cpp / ggml** — on-device STT core, MIT, vendored via JNI ([spec-engine.md](spec-engine.md) §1).
- **MediaPipe landmarker** — on-device face/pose keypoint tasks (13 MB assets) ([spec-engine.md](spec-engine.md) §1).
- **Personality** — personas (e.g. `tsundere`) in `personalities.json` influencing prompts ([spec-engine.md](spec-engine.md) §2).
- **Scheduler** — proactive message cadence + quiet hours/focus/meeting suppression ([spec-backend.md](spec-backend.md) §1).
- **log_panel** — customtkinter desktop monitor/window-awareness hub ([spec-backend.md](spec-backend.md) §2).

## Data & privacy

- **Memory** — SQLite (`events`/`sessions`/`user_facts`) + ChromaDB vector store (sentence-transformers) ([spec-data.md](spec-data.md)).
- **Notification listener** — Android service reading the device's full notification stream (sensitive; Play-restricted) ([security.md](security.md) S2).
- **Cleartext WebSocket** — unencrypted `ws://` on `0.0.0.0:8765` without auth (S1) ([security.md](security.md)).
- **reference_audio.wav** — the 6 MB voice-cloning sample; rights undocumented ([privacy-policy.md](privacy-policy.md) §2).
- **Committed artifacts** — ~57 MB of runtime data in-repo (code dump, DBs, logs, audio, pyc, tasks) ([spec-data.md](spec-data.md) §2).
- **Prompt injection** — notification/speech text reaching LLM prompts untrusted (S6) ([security.md](security.md)).
- **validate_env.py / setup_backend.bat** — preflight + Windows bootstrap helpers ([spec-start.md](spec-start.md)).

## Shared vocabulary

- **Implemented / Defective / Absent / Proposed** — [plan.md](plan.md) §4.
- **Source-informed** — claims mapped from source, not executed ([research-log.md](research-log.md) A.3).
- **`documentation/`** — the pre-existing 8-file deep docs (architecture, API, concurrency, data flow, DB/memory, setup, troubleshooting, codebase reference), preserved and cross-linked ([README.md](README.md)).

## Related
- Deep dives: [spec-backend.md](spec-backend.md), [spec-data.md](spec-data.md), [security.md](security.md)
- Evidence: [research-log.md](research-log.md) · Decisions: [decisions.md](decisions.md)