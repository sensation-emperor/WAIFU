# Data Flow & Execution Pipelines

This document details the exact execution paths, data transformations, and state transitions for the primary pipelines in the WAIFU system.

---

## 1. Speech & Response Loop Pipeline

This pipeline details the lifecycle of a user speaking a query to the avatar and hearing a voice response.

```
[User Speech] -> 1. AudioRecorder (RMS Check) -> 2. WhisperSTT (FloatArray Transcribe)
  -> 3. WebSocketManager (speech frame) -> 4. server.py (WebSocket Router)
  -> 5. db_manager.py (Memory & Facts RAG) -> 6. brain_client.py (Llama completion)
  -> 7. protocol_utils.py (Normalization) -> 8. server.py (audio_start frame)
  -> 9. tts_engine.py (SoVITS POST -> librosa PCM) -> 10. server.py (Binary PCM stream)
  -> 11. WebSocketManager (binary router) -> 12. AudioTrackPlayer (lazy AudioTrack -> Speaker)
```

### Step 1: Microphone Audio Capture & Volume Thresholding
- **Component**: `AudioRecorder.kt` -> `startRecording()`
- **Action**: 
  - Captures raw audio via `AudioRecord` (16kHz, 16-bit PCM, Mono) into a continuous loop on a `Dispatchers.IO` thread.
  - Short samples read from the buffer are squared to compute the Root Mean Square (RMS) volume level:
    $$\text{RMS} = \sqrt{\frac{1}{N} \sum_{i=1}^{N} x_i^2}$$
  - The noise floor is updated dynamically as the lowest recorded RMS value above a baseline.
  - If the computed RMS exceeds the active threshold (calibrated speaker threshold when barge-in is active, otherwise $2.5 \times \text{noise floor}$), speech is detected.
  - If silence persists for 1500 ms (or if no speech is detected for 5000 ms), the loop terminates, and raw bytes are converted to a normalized `FloatArray` (scaled to range $[-1.0, 1.0]$) for Whisper JNI.

### Step 2: Native Speech-to-Text Transcription
- **Component**: `WhisperSTT.kt` -> `transcribeAudio(audioData: FloatArray)`
- **Action**:
  - The FloatArray is passed via JNI wrapper `transcribe(contextAddress, audioData)` to the compiled native C++ `whisper.cpp` engine.
  - The native engine processes the audio using the `ggml-tiny.bin` model weights and returns a plaintext transcript.

### Step 3: WebSocket Transmission (Client -> Server)
- **Component**: `MainScreenViewModel.kt` -> `sendSpeechCommand(...)` -> `WebSocketManager.kt`
- **Action**:
  - The transcript is packaged into a `SpeechPayload` JSON envelope containing metadata (unique `msg_id`, `user_present` flags, expressions, and timestamps).
  - The JSON string is sent down the OkHttp socket connection to the laptop backend.

### Step 4: Backend Socket Routing & RAG Querying
- **Component**: `server.py` -> `handle_speech(...)` -> `db_manager.py`
- **Action**:
  - The server reads the payload, serializes it to SQLite event logs, and queries the database for memory context.
  - **Memory Context (RAG)**: `db.query_memory()` queries the ChromaDB `session_summaries` collection for the top 2 summaries most similar to the user's transcript.
  - **Facts Context (RAG)**: `db.query_facts()` queries the ChromaDB `user_facts` collection for the top 3 facts matching the user's query keywords.
  - Both context summaries and facts are formatted into textual prompt layers.

### Step 5: LLM Inference Turn
- **Component**: `brain_client.py` -> `generate_response(...)`
- **Action**:
  - Constructs a prompt block by stacking: configuration prefixes, system directives, PG-13 safety rules, personality definitions, behaviour intensity guidelines, and the RAG memory/fact contexts.
  - The consolidated prompt is appended with the recent conversation history (up to last 6 turns) and sent as a POST request to the local `llama-server.exe` endpoint (`/v1/chat/completions`) utilizing `cache_prompt: True` to optimize context caching.
  - The server extracts the generated text choosing the first completion choice.

### Step 6: Protocol Schema Normalization
- **Component**: `protocol_utils.py` -> `normalize_command(...)`
- **Action**:
  - Standardizes the JSON fields emitted by the LLM. 
  - Validates and maps the `emotion` and `eye_anim` strings against the allowable states (`ALLOWED_EMOTIONS`, `ALLOWED_EYE_ANIMS`).
  - Truncates intensity variables to fit the $[0.0, 1.0]$ floating range.

### Step 7: Speech Synthesis & PCM Resampling
- **Component**: `tts_engine.py` -> `generate_speech_stream(...)`
- **Action**:
  - The sanitized output text is sent via POST to the local GPT-SoVITS server URL.
  - The SoVITS server returns a WAV file binary payload.
  - The backend decodes the WAV stream using `librosa.load` and resamples the signal to 16000Hz (target sample rate) if the source rate differs.
  - Waveform amplitude values are normalized and converted to 16-bit signed PCM integer arrays (`.astype(np.int16)`).

### Step 8: Audio Chunk Streaming & Playback
- **Component**: `server.py` -> `send_response_and_audio(...)` -> `AudioTrackPlayer.kt`
- **Action**:
  - The server transmits an `audio_start` control JSON specifying the active `stream_id`.
  - PCM bytes are sliced into 4096-byte arrays, prefixed with a 4-byte big-endian `stream_id` header, and sent down the socket connection.
  - The client WebSocketManager checks the header `stream_id`. If it matches the active stream, it routes the array to the `AudioTrackPlayer`.
  - The player queues the chunk. If the `AudioTrack` is not yet running, it lazily instantiates it using `USAGE_VOICE_COMMUNICATION` and triggers `.play()`.
  - Chunks are written using the non-blocking `.write(audioData, 0, audioData.size)` loop until the `audio_end` sentinel indicates the stream has ended.

---

## 2. Telebeat Sensing & Proactive Reminders Pipeline

This pipeline details how sensory heartbeats are sent to the server and how the server schedules or voices proactive reminders.

```
[Camera/Sensors] -> 1. VisionProcessor (MediaPipe detects User) -> 2. MainScreenViewModel (sendHeartbeat)
  -> 3. server.py (handle_heartbeat) -> 4. scheduler.py (Task Trigger)
  -> 5. server.py (generate_proactive_response) -> 6. WebSocketManager (play voice)
```

### Step 1: Sensory Capture & Landmark Detections
- **Component**: `CameraManager.kt` -> `VisionProcessor.kt`
- **Action**:
  - CameraX captures front-camera frames (throttled to 1 frame per second).
  - The bitmap is processed by MediaPipe `FaceLandmarker` and `PoseLandmarker` models.
  - Blendshapes facial scores are calculated to detect smile, brow down, and wink parameters. Poses (sitting, standing) and activities (coding, looking at phone) are classified using wrist and shoulder location coordinate comparisons.
  - Every 15 seconds, if VLM is active, the frame is scaled to 320x240 and encoded to base64.

### Step 2: Heartbeat Transmission & Throttled VLM Analysis
- **Component**: `MainScreenViewModel.kt` -> `sendHeartbeat()` -> `server.py`
- **Action**:
  - The phone transmits the telemetry data in a `HeartbeatPayload` packet.
  - If a base64 camera frame is present and `vlm_enabled` is true in `config.json`, the server passes the string to a background thread executing the Moondream VLM query: `Describe the user and their surroundings briefly.`
  - The description string is stored in a global `latest_visual_context` variable.

### Step 3: Proactive Reminders Scheduling
- **Component**: `server.py` -> `handle_heartbeat(...)` -> `scheduler.py`
- **Action**:
  - The server checks if the user is present. If absent, it locks the active system state.
  - The heartbeat counter increments. If it hits the active proactive frequency (e.g. 6 heartbeats), it generates a proactive prompt.
  - The prompt contains user activities, active window titles, and recent visual contexts.
  - The LLM responds. If the response contains a `"schedule_task"` object (such as `{"delay_seconds": 3600, "message": "Time to stretch!"}`), the server parses it and registers the reminder inside the `scheduler.py` queue list.
  - The scheduler checks every 1 second. When `trigger_time` is reached, it fires a callback triggering an asynchronous proactive voice prompt asking the LLM to remind the user.

---

## 3. Frontend States & Interaction Modes

The application changes its state based on User selections and pipeline events.

### A. MicState Transitions
`com.example.waifuphone.ui.main.MicState` tracks the state of the voice input pipeline:
- **`IDLE`**: Default state. Microphone capture is inactive.
- **`LISTENING`**: Microphone is active and streaming samples to calculate RMS thresholds.
- **`SPEECH_DETECTED`**: Volume levels have exceeded the noise floor, indicating the user has started speaking.
- **`TRANSCRIBING`**: Audio capture has concluded. The raw data is being processed by the native Whisper JNI compiler.
- **`SENDING`**: The transcript JSON is being transmitted over the WebSocket.
- **`WAITING_FOR_RESPONSE`**: Client is waiting for the backend to compile prompt layers and execute LLM inferences.
- **`SPEAKING`**: Audio packets are streaming back and playing on the loudspeaker.

### B. InteractionMode Operations
`com.example.waifuphone.ui.main.InteractionMode` changes how the microphone is triggered:
- **`PUSH_TO_TALK`**: The user must click and hold a button to trigger the `LISTENING` state. The microphone is closed immediately upon releasing.
- **`AUTO_LISTEN`**: Default mode. When playback finishes (`audio_end` received), the app automatically enters `LISTENING`. It records until silence is detected, transcribes, sends, and switches to `SPEAKING` on playback.
- **`CONTINUOUS`**: The microphone stays open continuously, processing speech fragments sequentially, allowing for hands-free real-time conversation.
