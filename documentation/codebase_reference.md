# Codebase Class & API Reference

This document provides a complete, grounded API reference of all custom classes, structures, constructors, properties, and function signatures implemented in the WAIFU project.

---

## 1. Laptop Backend API Reference (Python)

### server.py (WebSockets Hub)
- **Global Variables**:
  - `active_websocket: websockets.server.WebSocketServerProtocol` — Track active client.
  - `last_heartbeat_time: float` — Timestamp of last received client heartbeat.
  - `conversation_history: list[dict]` — List of current session's user/assistant dialog turns.
  - `CONFIG: dict` — Dict holding properties loaded from `config.json`.
- **Functions**:
  - `load_config() -> dict` — Reads and parses settings from `config.json`.
  - `is_in_quiet_hours(config: dict) -> bool` — Returns True if the system is currently between `quiet_hours_start` and `quiet_hours_end` bounds.
  - `check_focus_active(config: dict, window_title: str) -> bool` — Matches `window_title` against `focus_apps` to verify if developer suppression is needed.
  - `check_meeting_active(config: dict, window_title: str) -> bool` — Matches `window_title` against `meeting_apps` to determine if total proactive suppression is active.
  - `is_coding_companion_active(config: dict, window_title: str) -> bool` — Matches titles to activate coding companion prompts.
  - `get_active_window_info() -> str` — Native OS call using `pygetwindow.getActiveWindowTitle()` offloaded to thread.
  - `generate_proactive_response(prompt: str, request_id: str = None, session_id: str = "default_session") -> None` — Queries LLM for proactive speech lines and routes them down.
  - `monitor_active_window() -> None` — Async task polling OS window states every 3 seconds.
  - `send_response_and_audio(websocket, command: dict, cancel_event: asyncio.Event = None, response_id: str = None, session_id: str = "default_session") -> None` — Coordinates synthesis, transmits command frame, and streams binary audio blocks.
  - `handle_heartbeat(payload_dict: dict, websocket, cancel_event, session_id: str = "default_session") -> dict` — Parses heartbeat states, triggers VLM, and schedules tasks.
  - `handle_speech(payload_dict: dict, websocket, cancel_event, session_id: str = "default_session") -> None` — Primary speech-to-text response callback fetching memory contexts.
  - `ws_handler(websocket, path) -> None` — Primary WebSocket connection task managing handshakes and timeouts.
  - `shutdown() -> None` — Clean closure of subprocesses and files.
  - `main() -> None` — Async program startup configuration binding host sockets.

### brain_client.py (BrainClient)
- **Class**: `BrainClient(base_url: str = None, api_key: str = "llama.cpp")`
- **Instance Variables**:
  - `client: openai.OpenAI` — OpenAI client compatibility wrapper.
  - `model_name: str` — Constant model ID representation (`"qwen3-4b"`).
  - `system_prompt: str` — Instructs LLM to return strict JSON matching Pydantic formats.
- **Methods**:
  - `load_personalities() -> dict[str, str]` — Reads descriptions from `personalities.json` or returns default mappings.
  - `generate_response(prompt: str, history: list = None, personality: str = "tsundere") -> dict` — Stacks RAG memory and templates, queries llama-server, and returns JSON dict.
  - `parse_json_response(text: str) -> dict` — Regex JSON parser extracting clean dictionaries.
  - `get_fallback_response(text: str) -> dict` — Helper returning basic response dict on failures.

### db_manager.py (DBManager)
- **Class**: `DBManager(db_path: str = "waifu_memory.db", chroma_path: str = "chroma_db")`
- **Instance Variables**:
  - `db_path: str` — SQLite database file location.
  - `chroma_path: str` — ChromaDB database folder location.
  - `chroma_client: chromadb.PersistentClient` — Vector store connection wrapper.
  - `memory_collection: chromadb.Collection` — Collection containing session summaries.
  - `facts_collection: chromadb.Collection` — Collection containing user factual profiles.
  - `emb_fn: SentenceTransformerEmbeddingFunction` — Embedding generator (`all-MiniLM-L6-v2`).
- **Methods**:
  - `_init_chroma() -> None` — Persistent collections initializer.
  - `_init_db() -> None` — Creates tables `events`, `sessions`, `user_facts` if missing.
  - `log_event(event_type: str, payload: dict, session_id: str = "default_session") -> None` — Writes event logs as JSON strings.
  - `save_session_summary(session_id: str, summary: str) -> None` — Saves summaries to both SQL and Chroma collections.
  - `query_memory(prompt: str, n_results: int = 3) -> list[str]` — Similarity search for past summaries.
  - `get_recent_summaries(limit: int = 3) -> list[dict]` — Reads summaries sorted by timestamp.
  - `add_user_fact(fact: str, source_session: str, confidence: float = 1.0) -> None` — SQLite insert with fallback update on IntegrityError, updating Chroma.
  - `remove_user_fact(fact_id: int) -> None` — Deletes facts from SQL and Chroma.
  - `query_facts(prompt: str, n_results: int = 3) -> list[str]` — Similarity search for user preferences.
  - `clear_database() -> None` — Relational tables privacy reset.
  - `delete_all_session_summaries() -> None` — Purges session summaries.
  - `delete_all_user_facts() -> None` — Purges user facts database entries.
  - `get_all_user_facts() -> list[dict]` — Returns list of all user facts.
  - `get_event_logs(limit: int = 100) -> list[dict]` — Reads event history from SQLite.

### tts_engine.py (TTSEngine)
- **Class**: `TTSEngine(config_path: str = "config.json")`
- **Instance Variables**:
  - `api_url: str` — GPT-SoVITS target server API address.
  - `ref_audio_path: str` — Cloned voice WAV reference audio file location.
  - `prompt_text: str` — Transcribed text of the clone WAV target.
  - `prompt_lang: str` — Prompt language code (`en` or `zh`).
- **Methods**:
  - `_sanitize_text(text: str) -> str` — Unicode punctuations substitutions and emoji scrubbing.
  - `generate_speech_stream(text: str, voice_style: str = "gentle") -> Generator[bytes, None, None]` — Posts sanitised payloads to SoVITS API, decodes WAVs, and yields raw 16kHz PCM chunks.
  - `_process_wav_to_pcm(wav_bytes: bytes) -> bytes` — Decodes WAV using `librosa`, normalizes signals, and formats to 16-bit signed PCM.

### vlm_engine.py (VLMEngine)
- **Class**: `VLMEngine()`
- **Instance Variables**:
  - `model_id: str` — Model HF index constant (`vikhyatk/moondream2`).
  - `revision: str` — Weight revision hash (`2024-08-26`).
  - `status: str` — Engine loading state indicator (`"initializing"`, `"ready"`, `"error"`).
  - `model: AutoModelForCausalLM` — Loaded Moondream transformers model object.
  - `tokenizer: AutoTokenizer` — Loaded tokenizer object.
- **Methods**:
  - `_load_model_internal() -> None` — Spawns PyTorch memory transfers to CUDA/CPU.
  - `describe_frame(base64_jpeg: str) -> str` — PIL base64 converter and model text generation pipeline.

### scheduler.py (Scheduler)
- **Class**: `Scheduler(callback_func)`
- **Instance Variables**:
  - `callback: function` — Target callback executed on due reminders.
  - `tasks: list[dict]` — Reminder list holding timestamp and message maps.
  - `lock: threading.Lock` — Mutex protecting shared lists.
  - `running: bool` — Control loop flag.
  - `thread: threading.Thread` — Background timer thread object.
- **Methods**:
  - `schedule_task(delay_seconds: int, message: str) -> None` — Appends reminder targets.
  - `_run_loop() -> None` — Polls reminder tasks every second.
  - `stop() -> None` — Cancels thread loops.

---

## 2. Android Frontend API Reference (Kotlin & C++)

### com.example.waifuphone.audio.AudioRecorder
- **Constructor**: `AudioRecorder(context: Context, onAudioDataCaptured: (FloatArray) -> Unit, onBargeInTriggered: () -> Unit)`
- **Properties**:
  - `isRecording: Boolean` — Volatile state flag.
  - `bargeInEnabled: Boolean` — Volatile barge-in control flag.
  - `bargeInThreshold: Float` — Active volume limit value (AEC calibrated).
  - `noiseFloor: Float` — Dynamically updated minimum RMS level.
  - `scope: CoroutineScope` — Isolated coroutine scope using `Dispatchers.IO + SupervisorJob()`.
- **Methods**:
  - `startRecording()` — Launches background coroutine loop, binds `AudioRecord` hardware context, and calculates RMS.
  - `stopRecording()` — Halts recording threads.
  - `release()` — Releases audio recorder resources.
  - `calculateRms(buffer: ShortArray, readSize: Int): Float` — Computes root mean square of Short buffers.
  - `updateNoiseFloor(rms: Float)` — Updates dyn background noise floor.

### com.example.waifuphone.audio.AudioTrackPlayer
- **Constructor**: `AudioTrackPlayer(audioManager: AudioManager)`
- **Properties**:
  - `isPlaying: Boolean` — Volatile playback indicator.
  - `audioQueue: Channel<ByteArray>` — Volatile queue buffering incoming audio packets.
  - `audioTrack: AudioTrack` — Dynamic output player class context.
  - `scope: CoroutineScope` — Coroutine scope running consumer jobs.
- **Methods**:
  - `start()` — Resumes player threads, consumes channels, and streams PCM data.
  - `stop()` — Swaps out queues atomically, clears channels, cancels playback coroutines, and releases player.
  - `queueChunk(chunk: ByteArray)` — Channels write payload target.
  - `lazyInitAudioTrack(sampleRate: Int)` — Creates player context on the first audio block, avoiding underrun clicks.

### com.example.waifuphone.audio.SpeechRecognizerManager
- **Constructor**: `SpeechRecognizerManager(context: Context, onResults: (String) -> Unit, onError: (String) -> Unit, onPartialResults: (String) -> Unit)`
- **Properties**:
  - `speechRecognizer: SpeechRecognizer` — Native Android voice recognizer instance.
  - `recognizerIntent: Intent` — Android speech intent configurations.
  - `isInitialized: Boolean` — Volatile state flag.
- **Methods**:
  - `startListening()` — Triggers Android speech system capture.
  - `stopListening()` — Stops speech capture.
  - `destroy()` — Purges instances on main UI threads.

### com.example.waifuphone.audio.WhisperSTT
- **Constructor**: `WhisperSTT(context: Context)`
- **Properties**:
  - `contextAddress: Long` — Volatile native C++ memory context address pointer.
- **JNI Methods (Native)**:
  - `initContext(modelPath: String): Long` — Native `ggml-tiny.bin` weights builder JNI hook.
  - `transcribe(contextAddress: Long, audioData: FloatArray): String` — Native transcription executor JNI hook.
  - `freeContext(contextAddress: Long)` — Native memory release JNI hook.
- **Kotlin Methods**:
  - `initialize()` — Copies models from app assets to files, JNI loading `initContext`.
  - `transcribeAudio(audioData: FloatArray): String` — Wraps native `transcribe` under `Dispatchers.Default` context.
  - `free()` — Calls native JNI `freeContext`.

### com.example.waifuphone.network.WebSocketManager
- **Properties**:
  - `connectionState: StateFlow<ConnectionState>` — Public read-only socket status.
  - `lastCommand: StateFlow<CommandResponse?>` — Public read-only parsed command container.
  - `onBinaryMessageReceived: ((ByteArray) -> Unit)?` — Audio callback handler routing blocks.
- **Methods**:
  - `connect(ipAddress: String, port: Int)` — Instantiates OkHttpClient connections.
  - `disconnect()` — Closes sockets and timers.
  - `sendMessage(jsonMessage: String): Boolean` — Sends text envelopes down the socket connection.
  - `startTimeoutMonitor()` — Timers checking server heartbeats.
  - `stopTimeoutMonitor()` — Purges timeout timers.
  - `triggerReconnect()` — Triggers exponential backoff thread loops.

### com.example.waifuphone.sensors.SensorReader
- **Constructor**: `SensorReader(context: Context)`
- **Methods**:
  - `startListening(onLightChanged: (String) -> Unit)` — Binds `Sensor.TYPE_LIGHT` listeners, mapping lux values to `dark`, `indoor`, `bright`.
  - `stopListening()` — Unbinds listeners.

### com.example.waifuphone.services.AudioForegroundService
- **Methods**:
  - `onCreate()`, `onStartCommand()`, `onDestroy()` — Service lifecycle binds low-priority channels.

### com.example.waifuphone.services.WaifuNotificationListener
- **Methods**:
  - `onNotificationPosted(sbn: StatusBarNotification)` — Intercepts notification metadata (package, title, text) and forwards them to server.

### com.example.waifuphone.vision.CameraManager
- **Constructor**: `CameraManager(context: Context, lifecycleOwner: LifecycleOwner, onFrameAnalyzed: (Bitmap) -> Unit)`
- **Methods**:
  - `startCamera()` — Sets up CameraX front camera preview configurations.
  - `stopCamera()` — Unbinds image analysis feeds.

### com.example.waifuphone.vision.VisionProcessor
- **Constructor**: `VisionProcessor(context: Context)`
- **Properties**:
  - `latestResult: VisionResult` — Tracks user posture, smile blendshapes, and activities.
- **Methods**:
  - `initialize()` — Instantiates MediaPipe landmarker models.
  - `processFrame(imageProxy: ImageProxy)` — Parses image dimensions, runs MediaPipe pose classifications, and downsizes images for base64 conversions.
  - `release()` — Purges tasks model contexts.
