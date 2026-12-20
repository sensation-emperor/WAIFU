# Spec — Engine (`spec-engine.md`)

> The WAIFU engine surfaces: STT/VLM on-device and LLM/TTS/memory on the backend. Deep analysis exists in [`documentation/`](documentation/README.md) — this spec records verified seams + runtime-sensitive facts.

## 1. On-device (Android)

| Component | File | Verified facts |
| --- | --- | --- |
| whisper.cpp JNI | `whisper-jni.cpp` (3 KB) + vendored `ggml.h`/`ggml-backend.h` etc. | MIT-licensed upstream core vendored; **model file not in repo** (must be supplied); `WhisperSTT.kt` wrapper |
| SpeechRecognizer fallback | `SpeechRecognizerManager.kt` (7.9 KB) | Android built-in STT when whisper unavailable |
| MediaPipe vision | `VisionProcessor.kt` (12.3 KB) + `face_landmarker.task` (3.7 MB) + `pose_landmarker.task` (9.4 MB) | On-device landmarking; frames from `CameraManager` (CameraX) — **raw frames not persisted** (verified no writes in VisionProcessor? — runtime-unknown; treat as unverified) |
| Audio | `AudioRecorder.kt` (11 KB), `AudioTrackPlayer.kt` (11.4 KB), foreground mic service | Streaming loop to WebSocket |
| Sensors | `SensorReader.kt` (2.9 KB) | Accel/rotation-style context |
| Notifications | `WaifuNotificationListener.kt` (2.3 KB) | Reads notification content — **sensitive** ([spec-backend.md](spec-backend.md) R10) |

## 2. Backend reasoning (laptop/)

- `BrainClient`: OpenAI-compatible chat loop; personality + prefix prompts injected (config); **prompt injection surface** = phone text + notifications feed the LLM — treat notification text as untrusted input (S6, [security.md](security.md)).
- `TTSEngine`: GPT-SoVITS few-shot cloning (5s+ reference audio; MIT) or edge-tts (unofficial Google endpoint — ToS caution). Voice `prompt_text`/`prompt_lang` from config.
- `VLMEngine`: moondream2 captioning — **default disabled**; enable in config.
- `Scheduler`: proactive message cadence (`proactive_frequency`), quiet hours, meeting/focus suppression — pure-local config logic (testable; roadmap #11).

## 3. Determinism & state

- LLM sampling unseeded → responses vary; memory recall is embedding-similarity based (`sentence-transformers`), not deterministic.
- Memory writes: every session/event/fact lands in SQLite + Chroma — **persistent user data** (privacy-critical, [privacy-policy.md](privacy-policy.md) §4).

## 4. Engine-level risks (mapped to security)

| Risk | Security ref |
| --- | --- |
| Untrusted notification/speech content fed to LLM | S6 (prompt injection) |
| Voice cloning output = impersonation risk | S5/GPT-SoVITS |
| VLM sees camera frames when enabled | S7 (data minimization) |
| Unpinned torch/transformers versions | S8 (supply chain) |

## 5. Test matrix (roadmap #11)

1. Protocol frame schemas (hello/heartbeat/speech/audio) round-trip.
2. Quiet-hours boundary logic (crossing midnight).
3. Scheduler suppression (focus/meeting lists, allowlist).
4. db_manager CRUD + vector recall determinism.
5. TTS fallback decision (GPT-SoVITS down → edge-tts).
6. Token/transport handshake once auth lands (roadmap #3).

## Related
- Backend: [spec-backend.md](spec-backend.md) · Data: [spec-data.md](spec-data.md) · Deep docs: [`documentation/`](documentation/README.md)