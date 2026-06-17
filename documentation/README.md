# WAIFU Documentation Index

Welcome to the official system documentation for the **WAIFU** (Whisper-based Avatar & Interface Frontend Utility) project. This folder contains detailed documentation on the architecture, communication protocols, database configurations, and setup guides for this project, grounded directly in the implementation files.

## Documentation Modules

### 1. [Architecture & Component Breakdown](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/architecture.md)
Contains sub-system topologies, and component descriptions for all Python scripts in `laptop/` and all Kotlin classes/JNI interfaces in `phone/`.

### 2. [WebSocket API Reference](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/api_reference.md)
Detailed mappings of all WebSocket JSON control frames (`HelloPayload`, `HeartbeatPayload`, `SpeechPayload`, `CommandPayload`, `NotificationPayload`, `InterruptPayload`), binary formats, and interaction sequences.

### 3. [Database & Memory Engine](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/database_memory.md)
Detailed SQLite table schemas (`events`, `sessions`, `user_facts`) and ChromaDB semantic vector search collections (`session_summaries`, `user_facts`) using SentenceTransformers `all-MiniLM-L6-v2`.

### 4. [System Setup & Deployment Guide](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/setup_guide.md)
Detailed setup instructions for python virtual environments, descriptions of all `config.json` keys, `validate_env.py` diagnostic checklists, NDK compiler assets (`face_landmarker.task`, `pose_landmarker.task`, `ggml-tiny.bin`), and JNI method specifications.

### 5. [Concurrency & Execution Model](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/concurrency_model.md)
Detailed breakdown of Python's single-threaded async event loop, background thread offloading (`asyncio.to_thread`), Android coroutines, dispatchers (`Main`, `IO`, `Default`), SupervisorJobs, and thread-safe audio pipeline Channels.

### 6. [Troubleshooting & Diagnostics Guide](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/troubleshooting.md)
Systematic debugging instructions covering local WebSocket connection failures, permission denials, native JNI compilation issues, AudioTrack underruns, LLM regex failures, and Unicode-safe TTS sanitization rules.

### 7. [Codebase Class & API Reference](file:///c:/Users/kaush/Downloads/Projects/WAIFU/documentation/codebase_reference.md)
Literal API specifications, constructors, properties, and function signatures of all custom Python backend classes and Android Kotlin components.
