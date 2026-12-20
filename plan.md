# Plan — `WAIFU`

> Scope, objectives, boundaries, and per-requirement status for the local AI companion (Python backend + Android client). The plan spans two tracks and treats **privacy posture** as a first-class requirement given the permission set.

## 1. Original vision

A local-first AI companion: the phone always-listens/sees; the workstation reasons (LLM), remembers (SQLite + ChromaDB), speaks (cloned-voice TTS), and behaves like a persona (personalities, proactive scheduling, quiet hours, focus-aware suppression). All inference local; no cloud dependency.

## 2. Objectives

1. Real-time voice conversation loop (phone STT → backend LLM → TTS → playback).
2. Vision: camera landmarking (face/pose) + optional VLM descriptions.
3. Long-term memory (SQLite + ChromaDB semantic recall).
4. Proactive behavior (scheduler, notifications allowlist, meeting/focus suppression).
5. Desktop companion layer (window awareness, system monitor UI).
6. Local-only inference (llama.cpp/OpenAI-compatible; GPT-SoVITS/edge-tts).

## 3. Boundaries

**In scope:** the two tracks as built, docs.

**Out of scope (needs a decision):** cloud hosting of the backend, third-party data sharing, Play Store distribution (Play privacy policies for notification listeners would require major disclosure work), monetization, multi-user.

## 4. Requirements & status

Legend: ✅ verified in source · ⚠️ partial/risk · ❌ absent · 🔬 proposed.

| # | Requirement | Backend | Android |
| --- | --- | --- | --- |
| R1 | WebSocket protocol (JSON control + binary audio) | ✅ `server.py` + `protocol_schema.json` | ✅ `WebSocketManager.kt` |
| R2 | STT: whisper.cpp JNI on-device | — | ✅ (ggml vendored; `WhisperSTT.kt`) |
| R3 | STT fallback (Android SpeechRecognizer) | — | ✅ `SpeechRecognizerManager.kt` |
| R4 | LLM reasoning (llama-server / OpenAI-compatible) | ✅ `brain_client.py` + config | — |
| R5 | TTS: GPT-SoVITS + edge-tts fallback | ✅ `tts_engine.py` | — |
| R6 | VLM (moondream2, opt-in) | ✅ `vlm_engine.py` (`vlm_enabled: false` default) | ✅ `VisionProcessor.kt` |
| R7 | Memory: SQLite + ChromaDB | ✅ `db_manager.py` | — |
| R8 | Personalities + proactive scheduler | ✅ `personalities.json`, `scheduler.py` | — |
| R9 | Desktop monitor (windows/notifications) | ✅ `log_panel.py`, `pygetwindow` | — |
| R10 | Notification listener | — | ✅ `WaifuNotificationListener.kt` (**sensitive**) |
| R11 | Camera/face/pose landmarking | — | ✅ MediaPipe + CameraX |
| R12 | Sensors + foreground mic service | — | ✅ `SensorReader`, `AudioForegroundService` |
| R13 | Secure transport & auth | ❌ cleartext ws:// on 0.0.0.0, no auth | ❌ `usesCleartextTraffic="true"` |
| R14 | LICENSE | ❌ none | ❌ none |
| R15 | CI | ❌ none | ❌ none |
| R16 | Runtime-artifact hygiene | ❌ ~57 MB committed junk incl. 31.7 MB code dump | ❌ 13 MB `.task` models in-repo |
| R17 | Config secrets/paths hygiene | ⚠️ template leaks `C:\Users\kaush` path | — |
| R18 | Dependency pinning | ⚠️ `requirements.txt` all `>=` | ⚠️ version catalog present ✅ (libs.versions.toml) |
| R19 | Existing docs quality | ✅ `documentation/` (8 files) | ✅ same |

## 5. Functional summary

**Substantial and real:** the full companion loop exists across both tracks with a documented wire protocol and deep pre-existing docs.

**Risky/absent:** cleartext + unauthenticated WebSocket; notification-listener privacy weight; 57 MB artifacts; no LICENSE/CI; personal-path leak; voice-cloning asset without documented consent.

## 6. Success criteria

All 22 files on `master`; both-track statuses explicit; permission/privacy posture documented with evidence; existing `documentation/` preserved and cross-linked; no claim of built/tested without execution.

## 7. Related

- [roadmap.md](roadmap.md) · [security.md](security.md) · [privacy-policy.md](privacy-policy.md) · [spec-backend.md](spec-backend.md)