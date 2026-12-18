# WAIFU (Whisper-based Avatar & Interface Frontend Utility)

**A local-first AI voice and vision companion combining a Python asyncio backend (`laptop/`) with a native Kotlin/Jetpack Compose Android client (`phone/`).**

> **Status:** Active Prototype · **Backend:** Python 3.12 (AsyncIO, WebSockets, SQLite, ChromaDB) · **Mobile Client:** Android (Kotlin, Jetpack Compose, MediaPipe, Whisper.cpp JNI)

---

## Overview

**WAIFU** splits real-time sensor/audio capture and on-device wake/speech processing on Android from LLM reasoning, long-term memory, and TTS synthesis on a local workstation over WebSockets.

## Architecture

```mermaid
flowchart LR
    Phone["Android Client (phone/)<br/>Kotlin + Compose + MediaPipe + Whisper JNI"] <-->|WebSocket JSON & Binary Frames| Server["Python Backend (laptop/server.py)<br/>AsyncIO + Pydantic + Scheduler"]
    Server --> Brain["LLM Client (laptop/brain_client.py)<br/>OpenAI-compatible / Local LLM"]
    Server --> TTS["TTS Engine (laptop/tts_engine.py)<br/>Edge-TTS / Qwen-TTS"]
    Server --> VLM["VLM Engine (laptop/vlm_engine.py)"]
    Server --> Memory["Memory (laptop/db_manager.py)<br/>SQLite + ChromaDB"]
```

## Key Capabilities

- **Native Android Client (`phone/`)**:
  - Jetpack Compose UI with animated avatar eyes (`EyesUi.kt`, `MainScreen.kt`).
  - On-device speech recognition via `whisper.cpp` JNI (`whisper-jni.cpp`, `WhisperSTT.kt`) and Android `SpeechRecognizerManager.kt`.
  - Camera & MediaPipe landmarking (`CameraManager.kt`, `VisionProcessor.kt`, `face_landmarker.task`, `pose_landmarker.task`).
  - Foreground audio service (`AudioForegroundService.kt`), notification listener (`WaifuNotificationListener.kt`), and device sensors (`SensorReader.kt`).
- **Python AsyncIO Backend (`laptop/`)**:
  - WebSocket server (`server.py`, `protocol_utils.py`, `schemas.py`) with documented JSON control frames (`laptop/docs/protocol_schema.json`).
  - Dual memory persistence (`db_manager.py`): SQLite (`events`, `sessions`, `user_facts`) + ChromaDB vector search (`sentence-transformers`).
  - Configurable personalities (`personalities.json`), proactive scheduler (`scheduler.py`), and desktop system monitor (`log_panel.py`).

## Quickstart

### 1. Python Backend (`laptop/`)

```bash
cd laptop
python -m venv .venv
# Activate your virtual environment, then:
pip install -r requirements.txt
cp config.json.template config.json
python validate_env.py
python server.py
```

### 2. Android Client (`phone/`)

Open `phone/` in Android Studio (or build with Gradle) with NDK/CMake enabled for `phone/app/src/main/cpp/CMakeLists.txt`, and point the app's WebSocket configuration to your workstation's local IP.

## Documentation

Detailed system documentation lives in [`documentation/`](documentation/README.md):

- [`documentation/architecture.md`](documentation/architecture.md) — Sub-system topologies and component breakdown
- [`documentation/api_reference.md`](documentation/api_reference.md) — WebSocket JSON frames and binary protocol
- [`documentation/database_memory.md`](documentation/database_memory.md) — SQLite schemas and ChromaDB collections
- [`documentation/setup_guide.md`](documentation/setup_guide.md) — Environment, `config.json`, and Android NDK setup
- [`documentation/concurrency_model.md`](documentation/concurrency_model.md) — AsyncIO event loop and Kotlin coroutines
- [`documentation/troubleshooting.md`](documentation/troubleshooting.md) — Diagnostics and common fixes

## License

No repository-level `LICENSE` file is currently present. Reuse permissions should be confirmed with the repository owner.