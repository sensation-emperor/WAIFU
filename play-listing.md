# Play Listing (`play-listing.md`)

> Showcase listing for WAIFU — a **privacy-heavy local AI companion**. Present the magic honestly, and the exposure honestly. This is the portfolio's "wow plus caution" repo.

---

## Catalog entry

| Field | Value |
| --- | --- |
| **Title** | WAIFU (Whisper-based Avatar & Interface Frontend Utility) |
| **Repo** | `sensation-emperor/WAIFU` (public, **master**) |
| **Tagline** | A local AI companion who hears, sees, remembers, and speaks with a cloned voice — running entirely on your own machines. |
| **Type** | Personal companion system (Android client + Python backend) |
| **Stack** | Kotlin/Compose · whisper.cpp JNI · MediaPipe · Python asyncio · llama.cpp · GPT-SoVITS · SQLite + ChromaDB |
| **Status** | Active prototype — substantial code, extensive docs, serious hygiene debt |
| **Runs** | `setup_backend.bat` (or manual) + `python server.py`; Android Studio build for `phone/` |

### Short description (catalog blurb)

> WAIFU splits real-time capture on Android (on-device whisper STT, MediaPipe face/pose landmarking, sensors, notification awareness) from reasoning on a workstation (local LLM, long-term SQLite + ChromaDB memory, GPT-SoVITS cloned-voice TTS, opt-in moondream2 VLM, proactive scheduling with quiet hours and meeting/focus suppression). All inference is local; an animated-eyes avatar reacts in Compose. Eight deep docs live in `documentation/`.

### What it demonstrates

- **A full real-time companion loop** — voice → thought → voice with memory and personality, genuinely local.
- **On-device-first ML plumbing** — whisper.cpp JNI + vendored ggml; MediaPipe tasks; CameraX; foreground mic service.
- **Two-stack engineering** — Kotlin/Compose client + Python asyncio server with a documented wire protocol (`laptop/docs/protocol_schema.json`).
- **Real product thinking** — personalities, proactive scheduler, quiet hours, focus/meeting suppression, desktop monitor.

### Honest caveats (read before use)

- **Cleartext, unauthenticated WebSocket on 0.0.0.0:8765** — LAN-only, and even then sniffable ([security.md](security.md) S1).
- **Privacy-heavy permissions** — notification reader, camera/face, mic, overlay, battery-ignore ([privacy-policy.md](privacy-policy.md) §2).
- **~57 MB committed artifacts** incl. a 31.7 MB code dump, memory DBs, logs, audio; personal path leak in `config.json.template` ([roadmap.md](roadmap.md) #2/#4).
- **No LICENSE, no CI.** Voice-clone sample (`reference_audio.wav`) rights undocumented.
- **Memory has no TTL/wipe controls**; long-term recall is the point — plan accordingly.

### What it is NOT

- Not a published app (Play-policy heavy); not a cloud service; not multi-user; not a support-backed product.

---

## Guided demo (≈30 min, LAN with a GPU-ish workstation optional)

1. **Backend:** `cd laptop && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && cp config.json.template config.json` — **edit `llm_model_path`/paths** (template leaks an author path), run `python validate_env.py`, start llama-server + GPT-SoVITS (or rely on edge-tts), then `python server.py`.
2. **Android:** open `phone/` in Android Studio (NDK/CMake), point the WebSocket host at your workstation IP (cleartext is off-by-default in modern Android — the manifest enables it), run on a device; grant mic/notifications permissions and enable the notification listener in system settings.
3. Talk to it; watch memory accumulate (`waifu_memory.db`); check `log_panel.py` on the desktop.

## Talking points

1. **"What is it?"** — A local voice/vision companion with cloned voice, memory, and personality — no cloud.
2. **"What's interesting?"** — On-device whisper/MediaPipe plumbing, documented wire protocol, dual-memory design, and 65 KB of architecture docs.
3. **"What's the catch?"** — Cleartext LAN server, sensitive permissions, 57 MB of committed runtime junk, no license/CI — all documented with evidence and a fix order ([roadmap.md](roadmap.md)).
4. **"What's next?"** — Artifact purge + LICENSE, TLS+auth, consent flows, retention controls, then tests/CI.

## Media & assets

- None bundled. The avatar-eyes screen and log_panel deserve screenshots after a local run (add to the catalog later).

## Related
- Overview: [README.md](README.md) · Engine: [spec-engine.md](spec-engine.md) · Data: [spec-data.md](spec-data.md)
- Caveats: [security.md](security.md), [privacy-policy.md](privacy-policy.md) · Fixes: [roadmap.md](roadmap.md)