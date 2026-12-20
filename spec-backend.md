# Spec — Backend (`spec-backend.md`)

> Server-side behavior of WAIFU: the WebSocket protocol, memory systems, engines, and the configuration surface. Deeper analysis lives in the preserved [`documentation/`](documentation/architecture.md); this spec records verified facts + the security-critical seams.

## 1. WebSocket server (`laptop/server.py`, 32 KB)

- **Bind:** `websocket_host: "0.0.0.0"`, port **8765** (config `websocket_port`) — **all interfaces, no auth** (protocol has Hello/Heartbeat frames; no credential exchange verified) ([security.md](security.md) S1).
- **Protocol:** JSON control frames + binary audio frames; frames documented in `laptop/docs/protocol_schema.json` and `documentation/api_reference.md` (preserved). Payload schemas (`schemas.py`): Hello, Heartbeat, Speech, Notification, Interrupt, Command, AudioStart, AudioEnd, Error, Health.
- **Loop:** Speech → (STT on phone) → text → `BrainClient` (llama-server/OpenAI-compatible) → `TTSEngine` (GPT-SoVITS :9880 or edge-tts) → binary audio back.
- **Suppression logic present:** quiet hours (config 22:00–08:00 default), focus-app suppression, meeting-app suppression, DND, notification allowlist — scheduler-driven proactivity.

## 2. Engines

| Engine | File | Verified facts |
| --- | --- | --- |
| LLM (`BrainClient`) | `laptop/brain_client.py` (14.6 KB) | Talks to llama-server (`llm_port: 8080`) or OpenAI-compatible; config-driven model path |
| TTS | `laptop/tts_engine.py` (9 KB) | GPT-SoVITS HTTP (:9880 `/tts`, reference-audio cloning) + edge-tts fallback; `convert_audio.py` helper |
| VLM | `laptop/vlm_engine.py` (6.9 KB) | moondream2 via transformers, **default off** (`vlm_enabled: false`) |
| Monitor | `laptop/log_panel.py` (67 KB) | customtkinter system monitor; `pygetwindow` active-window tracking (Windows) |

## 3. Memory (`laptop/db_manager.py`, 15 KB)

- **SQLite** (`waifu_memory.db` — committed!): tables `events`, `sessions`, `user_facts` (schema per `documentation/database_memory.md`).
- **ChromaDB** (`laptop/chroma_db/` — committed `chroma.sqlite3`): sentence-transformers embeddings for semantic recall.
- Both are **user-data-bearing stores committed into the repo** — a privacy violation-if-accidental (roadmap #2 purge; [privacy-policy.md](privacy-policy.md) §4).

## 4. Configuration (`config.json.template`)

- `websocket_host/port`, `llm_model_path` (**leaks author path `C:\Users\kaush\…`** — S4), `llama_server_exe`, `gpt_sovits_dir/python/url`, `reference_audio_path`, voice `prompt_text` (English personality prompt), `vlm_enabled`, `behavior_intensity`, `personality` (`tsundere` default), `prefix_prompt`, `proactive_frequency` (6), quiet hours, suppression toggles, focus/meeting app lists, `dnd_enabled`, `coding_companion_enabled`, notification allowlist.
- **Runs from CWD**: `config.json` expected in the working directory (relative paths like `config.json`, not module-relative).

## 5. HTTP-adjacent services

| Service | Port | Role |
| --- | --- | --- |
| llama-server (llama.cpp) | 8080 | Local LLM inference (user-launched) |
| GPT-SoVITS | 9880 | Voice-clone TTS API |

All localhost by convention — but the WebSocket server is not (0.0.0.0).

## 6. Concurrency

- AsyncIO single-process server (documented in `documentation/concurrency_model.md`); sessions per phone; scheduler loop; no multi-user isolation guarantees observed — LAN exposure means any client can talk to the brain.

## Related
- Engine details: [spec-engine.md](spec-engine.md) · Protocol: `documentation/api_reference.md` · Security: [security.md](security.md)