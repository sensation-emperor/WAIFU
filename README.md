# WAIFU (Whisper-based Avatar & Interface Frontend Utility)

**A local-first AI voice and vision companion**: a Python asyncio backend (`laptop/`) + a native Kotlin/Jetpack Compose Android client (`phone/`). The phone captures voice/camera/sensors; the workstation does LLM reasoning, memory, and TTS over WebSockets.

[![Status: Active Prototype](https://img.shields.io/badge/Status-Active%20Prototype-yellow)](README.md)

> **Status: Active prototype — feature-rich, artifact-heavy, and legally/privacy-sensitive.** Verified (2026-12-20, master): the backend (WebSocket server, dual-memory, TTS/VLM engines, scheduler, desktop monitor) and Android client (whisper.cpp JNI, MediaPipe landmarking, notification listener, foreground mic service) are **real and substantial**, with an excellent existing `documentation/` directory (8 files). But: **privacy-heavy permissions** (notification reading, camera/face tracking, mic), **cleartext WebSocket**, **no LICENSE**, **no CI**, and **~57 MB of committed runtime artifacts** (31.7 MB `project_code_dump.txt`, logs, databases, audio, models, pyc) — plus a **personal machine path leaked in `config.json.template`** (`C:\Users\kaush\…`). Read [security.md](security.md) and [privacy-policy.md](privacy-policy.md) before use.

## Architecture

```mermaid
flowchart LR
    Phone["Android Client (phone/)<br/>Kotlin + Compose + MediaPipe + Whisper JNI"] <-->|"WebSocket JSON + binary (cleartext!)"| Server["Python Backend (laptop/server.py)<br/>AsyncIO + Pydantic + Scheduler"]
    Server --> Brain["LLM (laptop/brain_client.py)<br/>llama-server / OpenAI-compatible"]
    Server --> TTS["TTS (laptop/tts_engine.py)<br/>GPT-SoVITS / edge-tts"]
    Server --> VLM["VLM (laptop/vlm_engine.py)<br/>moondream2 (opt-in)"]
    Server --> Mem["Memory (laptop/db_manager.py)<br/>SQLite + ChromaDB"]
    Server --> Monitor["Desktop monitor (laptop/log_panel.py)<br/>windows/notifications via pygetwindow"]
```

## Key capabilities (verified in source)

- **Android client:** Compose UI with animated avatar eyes (`EyesUi.kt` 27 KB, `MainScreen.kt` 26 KB); on-device STT via **whisper.cpp JNI** (`whisper-jni.cpp`, vendored ggml headers) + Android `SpeechRecognizer` fallback; **MediaPipe face/pose landmarkers** (13 MB `.task` assets) with `CameraManager`/`VisionProcessor`; **notification listener**; sensors; audio foreground service; WebSocket client.
- **Backend:** async WebSocket protocol (documented JSON frames in `laptop/docs/protocol_schema.json` + `documentation/api_reference.md`); dual memory — SQLite (`events`, `sessions`, `user_facts`) + **ChromaDB** vector store (sentence-transformers); **personalities** (`personalities.json`, e.g. `tsundere`); proactive **scheduler** (quiet hours, focus/meeting suppression, DND, notification allowlist); **system monitor** (`log_panel.py`, customtkinter) reading active windows via `pygetwindow`.
- **TTS:** GPT-SoVITS voice cloning (reference audio, local server :9880) with edge-tts fallback; VLM (moondream2) opt-in.
- **Docs:** substantial existing `documentation/` (architecture 11.7 KB, api_reference 8 KB, concurrency 10.5 KB, data_flow 9.6 KB, database_memory 4.4 KB, setup_guide 7.4 KB, troubleshooting 8.9 KB, codebase_reference 13.3 KB) — preserved and cross-linked by this documentation system.

## Verified gaps & risks (summary — full detail in specs)

| # | Gap | Detail |
| --- | --- | --- |
| W1 | **No LICENSE file** | Root tree has none (unknown reuse rights) |
| W2 | **No CI** | `.github/` = issue template only; nothing builds/tests either track |
| W3 | **Privacy-heavy permissions, no guardrails doc** | NotificationListener (all notifications), camera/face, mic, `SYSTEM_ALERT_WINDOW`, `allowBackup=true`, `usesCleartextTraffic=true` ([spec-backend.md](spec-backend.md)) |
| W4 | **Cleartext WebSocket** (ws://, no auth) on `0.0.0.0:8765` | Anyone on the LAN can connect; `android:usesCleartextTraffic="true"` ([security.md](security.md) S1) |
| W5 | **~57 MB committed artifacts** | `project_code_dump.txt` 31.7 MB, `waifu_server.log.3` 1 MB, `chroma.sqlite3` 188 KB, `waifu_memory.db` 28 KB, `raw_response.wav`, `reference_audio.wav` 6 MB, `.task` models 13 MB, `__pycache__/*.pyc`, `slt_embedding.npy` ([roadmap.md](roadmap.md) #2) |
| W6 | **Personal path leak** | `config.json.template` ships `C:\Users\kaush\.lmstudio\…` ([security.md](security.md) S4) |
| W7 | **Voice cloning asset** | `reference_audio.wav` (6 MB) — whose voice? Consent/rights undocumented ([privacy-policy.md](privacy-policy.md) §2) |
| W8 | **Unpinned Python deps** | `requirements.txt` uses `>=` ranges incl. `torch`, `transformers`, `chromadb` ([spec-start.md](spec-start.md)) |

## Quickstart (summary — full: [spec-start.md](spec-start.md))

```bash
# Backend (Windows-oriented; setup_backend.bat exists)
cd laptop
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
cp config.json.template config.json     # EDIT paths (llm_model_path etc.)
python validate_env.py
python server.py                        # WebSocket on 0.0.0.0:8765 — see security W4

# Android: open phone/ in Android Studio (NDK/CMake for whisper JNI);
# point WebSocket config at your workstation's LAN IP.
```

## Documentation index (this 22-file system)

README · [plan](plan.md) · [roadmap](roadmap.md) · [changelog](changelog.md) · [play-listing](play-listing.md) · [spec-start](spec-start.md) · [spec-data](spec-data.md) · [spec-ux](spec-ux.md) · [spec-delivery](spec-delivery.md) · [spec-visual](spec-visual.md) · [spec-errors](spec-errors.md) · [spec-i18n](spec-i18n.md) · [spec-backend](spec-backend.md) · [spec-ci](spec-ci.md) · [spec-engine](spec-engine.md) · [security](security.md) · [privacy-policy](privacy-policy.md) · [terms-of-service](terms-of-service.md) · [research-log](research-log.md) · [glossary](glossary.md) · [decisions](decisions.md) · [commits](commits.md)

**Pre-existing deep docs (preserved):** [`documentation/`](documentation/README.md) — architecture, API reference, concurrency model, data-flow pipelines, database/memory, setup guide, troubleshooting, codebase reference.

## License

**None present.** Until a LICENSE is added (roadmap #1), default "all rights reserved" applies. Third-party components: whisper.cpp (MIT), MediaPipe Tasks (Apache-2.0), GPT-SoVITS (MIT), edge-tts (unofficial Google binding — ToS), sentence-transformers (Apache-2.0) — each applies separately ([terms-of-service.md](terms-of-service.md)).