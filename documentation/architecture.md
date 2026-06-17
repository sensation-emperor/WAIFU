# Architecture & Component Breakdown

This document outlines the software design, sub-systems, and directory-wide components of the WAIFU system.

---

## 1. Sub-system Topology

The WAIFU architecture is divided into two primary node environments: the **Laptop Backend** (managing heavy model inferences, relational event logging, and vector context lookups) and the **Android Frontend** (collecting real-time camera frames and audio inputs, rendering animated eye expressions, and playing synthesized audio).

```mermaid
graph TD
    subgraph Frontend [Android Frontend Application]
        UI[EyesUi Canvas] <--> VM[MainScreenViewModel]
        VM <--> WS_C[WebSocketManager]
        VM --> AR[AudioRecorder]
        VM --> AP[AudioTrackPlayer]
        VM --> SR[SensorReader]
        VM --> CM[CameraManager]
        CM --> VP[VisionProcessor]
        AR --> W_STT[WhisperSTT]
    end

    subgraph Backend [Laptop Orchestrator Backend]
        WS_S[server.py websockets] <--> WS_C
        WS_S <--> BC[brain_client.py]
        WS_S <--> DB[db_manager.py]
        WS_S <--> TTS[tts_engine.py]
        WS_S <--> VLM[vlm_engine.py]
        WS_S <--> SCH[scheduler.py]
        
        DB <--> SQL[(SQLite3 waifu_memory.db)]
        DB <--> CHR[(ChromaDB Vector Store)]
        
        BC <--> LLAMA_S[llama-server.exe GGUF]
        TTS <--> SOVITS_API[api_v2.py GPT-SoVITS]
    end

    WS_C -- "Control JSON & Audio Binary" --> WS_S
```

---

## 2. Laptop Backend Component Description (Python)

### A. Core Scripts
- **[server.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/server.py)**:
  Acts as the primary application gateway. It establishes a WebSocket listener on port `8765`, handles protocol handshake verification, throttles and coordinates VLM surroundings checks, handles notifications allowlists, checks active windows titles using `pygetwindow`, and routes incoming transcribes to LLM generation scripts.
- **[brain_client.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/brain_client.py)**:
  Interfaces with the local GGUF server. It constructs composite system instruction templates containing safety restrictions, character guidelines (Tsundere, Dandere, Yandere), user facts extracted via DB lookups, and chronological session logs. It handles prompt queries and formats JSON response packets.
- **[db_manager.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/db_manager.py)**:
  Executes structured storage and semantic memory queries. It inserts rows into SQLite event tables, logs conversational turns, updates session summaries, extracts new user facts using Chroma embedding collections, and clears tables on wipe commands.
- **[tts_engine.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/tts_engine.py)**:
  Orchestrates audio streaming. It normalizes transcript strings (NFKC Unicode normalization), strips unsupported symbol sequences (like emojis), posts payloads to local SoVITS APIs, converts decoded WAV responses using `librosa`, and yields 16kHz PCM chunks.
- **[vlm_engine.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/vlm_engine.py)**:
  Coordinates local visual intelligence. It loads Moondream2 weights on target GPU/CPU threads and returns descriptions of incoming base64 camera frames.
- **[scheduler.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/scheduler.py)**:
  Runs timers inside background threads checking active queues for due reminders. It generates proactive alerts asking LLMs to voice notifications naturally.
- **[protocol_utils.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/protocol_utils.py)**:
  Sanitizes generated strings. It maps incorrect emotion and eye animation strings (emitted by LLMs) to valid schema states.
- **[schemas.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/schemas.py)**:
  Defines strict Pydantic parameters validating incoming/outgoing socket JSON packets.
- **[validate_env.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/validate_env.py)**:
  Performs diagnostics checks verifying file paths, port bindings, GGUF dependencies, and library versions.
- **[log_panel.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/log_panel.py)**:
  A custom Tkinter (`customtkinter`) dashboard monitor that displays active subprocess connections, server logs, database tables, and reminders.

### B. Utility & Testing Scripts
- **[convert_audio.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/convert_audio.py)**:
  Uses the `av` and `wave` libraries to convert voice MP3 logs to reference WAV profiles.
- **[transcribe.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/transcribe.py)**:
  Helper script testing Google WebSpeech transcript operations.
- **[test_api_directly.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/test_api_directly.py)**:
  TTS synthesis test script posting directly to the local GPT-SoVITS API endpoint (`http://127.0.0.1:9880/tts`) and saving the response to `raw_response.wav`.
- **[test_tts.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/test_tts.py)**:
  TTS engine stream synthesis test script that instantiates `TTSEngine`, calls `generate_speech_stream()`, and saves raw PCM data to `test_output.pcm`.
- **[test_native_pipeline.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/test_native_pipeline.py)**:
  An integrated pipeline test script. It spawns the native `llama-server.exe` and `GPT-SoVITS` subprocesses, performs chat completions, and generates streaming audio.
- **[requirements.txt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/requirements.txt)**:
  Lists required python dependencies including `websockets`, `pydantic`, `openai`, `requests`, `librosa`, `soundfile`, `chromadb`, `sentence_transformers`, and `customtkinter`.

---

## 3. Android Frontend Component Description (Kotlin & C++)

### A. Core Navigation & Activity
- **[MainActivity.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/MainActivity.kt)**:
  Primary Android context coordinator. It registers ActivityResultContracts requesting Camera/Microphone permissions, adds LayoutParams flags preventing the screen from dimming, handles Picture-In-Picture lifecycle callbacks, and launches background services.
- **[Navigation.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/Navigation.kt)**:
  Application routing tree. Uses the Jetpack Navigation3 runtime to map navigation stack events to Jetpack Compose views.
- **[NavigationKeys.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/NavigationKeys.kt)**:
  Defines serializable navigation targets (e.g. `data object Main : NavKey`).

### B. Audio Subsystem
- **[AudioRecorder.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/AudioRecorder.kt)**:
  Captures raw microphone inputs. It records short frames using `AudioRecord` (16kHz, 16-bit PCM, Mono), computes Root Mean Square (RMS) volume levels, tracks noise floors, and executes barge-in interrupts when voice levels spike while the Waifu is speaking.
- **[AudioTrackPlayer.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/AudioTrackPlayer.kt)**:
  Streams voice outputs. It utilizes thread-safe unlimited channels to queue byte blocks, lazily instantiates `AudioTrack` objects on the first incoming packet, and handles stream-end sentinel drains.
- **[SpeechRecognizerManager.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/SpeechRecognizerManager.kt)**:
  Fallback speech recognizer implementing Android's native `SpeechRecognizer` and `RecognitionListener` interfaces on the main UI thread executor when local Whisper is disabled.
- **[WhisperSTT.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/WhisperSTT.kt)**:
  JNI bridge loading the local `whisper_jni` shared library and exposing native methods: `initContext`, `transcribe`, and `freeContext`.

### C. Network & Sensor Services
- **[WebSocketManager.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/network/WebSocketManager.kt)**:
  Coordinates socket connections. It configures OkHttpClient parameters (ping intervals, connection timeout bounds), handles text frames (commands/starts), unpacks binary headers, and manages exponential backoff reconnect loops.
- **[SensorReader.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/sensors/SensorReader.kt)**:
  Subclasses `SensorEventListener` to poll ambient light hardware sensors and maps raw lux values to descriptive strings ("dark", "indoor", "bright").
- **[AudioForegroundService.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/services/AudioForegroundService.kt)**:
  Launches foreground services with low-importance notification channels to keep the WebSocket thread running when the app is minimized.
- **[WaifuNotificationListener.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/services/WaifuNotificationListener.kt)**:
  Subclasses `NotificationListenerService` to intercept incoming notifications and forward metadata (title, text, package) to the laptop server.

### D. Vision & UI
- **[CameraManager.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/vision/CameraManager.kt)**:
  Configures CameraX front-camera configurations and analyst handlers (throttled to 1 frame per second).
- **[VisionProcessor.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/vision/VisionProcessor.kt)**:
  Interfaces with MediaPipe Task engines. It runs landmarker models, extracts facial blendshape expressions (happy, confused, wink), classifies user poses (sitting, standing), and resizes frames to low-res base64 strings for VLM queries.
- **[EyesUi.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/ui/EyesUi.kt)**:
  Jetpack Compose Canvas class. It draws vector coordinates representing cartoon eyes, dynamically modifies curves to mimic blinks and gazes, and overrides shapes based on commands (e.g. hearts, stars, dizzy spirals).
- **[MainScreen.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/ui/main/MainScreen.kt)**:
  UI widgets building settings sliders, tabs, subtitles, and HUDs.
- **[MainScreenViewModel.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/ui/main/MainScreenViewModel.kt)**:
  Coordinates data streams. It instantiates recorders, players, sensors, and websocket controllers. It routes camera frames to detector tasks, monitors OkHttp socket events, handles audio stream latency metrics, and runs heartbeat loops.

### E. Native C++ Linkage
- **[CMakeLists.txt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/cpp/CMakeLists.txt)**:
  NDK configuration file declaring `whisper` as an imported library and building `whisper_jni` from `whisper-jni.cpp` linked against standard Android log libraries.
- **[whisper-jni.cpp](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/cpp/whisper-jni.cpp)**:
  Native C++ JNI bridge source code. It exposes native methods that instantiate `whisper_context`, execute inferences on raw `jfloatArray` speech buffers, and release native model memory back to the OS.
