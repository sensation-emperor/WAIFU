# Concurrency & Execution Model

This document provides a deep-dive analysis of the concurrency architecture, threading design patterns, and asynchronous execution paradigms utilized in both the **Laptop Backend (Python)** and the **Android Frontend (Kotlin)**.

---

## 1. High-Level Concurrency Architecture

The WAIFU system operates as a distributed real-time sensing and voice interaction loop. To maintain low latency, the system maps synchronous blocking operations (such as neural network inference, device filesystem writes, and hardware sensor polling) to background pools while keeping the main threads free for network transfers and UI responsiveness.

```
+---------------------------------------------------------------------------------+
|                                 NETWORK (WebSocket)                             |
|                                        ^                                        |
|                                        v                                        |
+---------------------------------------------------------------------------------+
|              LAPTOP BACKEND (Python)           |      ANDROID APP (Kotlin)      |
|  +-------------------------------------------+ |  +---------------------------+ |
|  |           Asyncio Event Loop             | |  |       Dispatchers.IO       | |
|  |  (WS server, JSON parsing, scheduling)    | |  |  (OkHttp WS, raw recording| |
|  +-------------------------------------------+ |  |  JNI Whisper STT, file IO)| |
|        |                               |       |  +---------------------------+ |
|        v (asyncio.to_thread)           |       |              |                 |
|  +-----------------------------+       |       |              v (Channel queue) |
|  |     ThreadPoolExecutor      |       |       |  +---------------------------+ |
|  |  (pygetwindow OS calls,     |       |       |  |     AudioTrack Loop       | |
|  |   Moondream VLM inference)  |       |       |  |  (Dedicated Playback thread)| |
|  +-----------------------------+       |       |  +---------------------------+ |
|                                        v       |              |                 |
|  +-------------------------------------------+ |              v (StateFlow)     |
|  |            Subprocess Workers             | |  +---------------------------+ |
|  |  (llama-server.exe, GPT-SoVITS API)       | |  |     Dispatchers.Main      | |
|  +-------------------------------------------+ |  |  (Compose UI, Eyes Canvas)| |
|                                                |  +---------------------------+ |
+---------------------------------------------------------------------------------+
```

---

## 2. Laptop Backend Concurrency Design (Python)

The backend uses a single-threaded event loop architecture via Python's standard `asyncio` library, paired with dynamic OS threads and distinct worker subprocesses.

### A. Asyncio Event Loop & Socket Orchestration
The primary coordinator is the event loop running in [server.py](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/server.py). It registers a WebSocket server listener using the `websockets` library.
- **Non-Blocking Network IO**: Incoming JSON packets (`heartbeat`, `speech`, `notification`) are read asynchronously from the TCP socket. The event loop is suspended using `await` keywords during socket reads and writes, freeing it to process other connections or scheduled reminders.
- **Heartbeat Timeout Monitor**: For every connected client, a background async job (`monitor_heartbeat_timeout`) is spawned using `asyncio.create_task`. This job sleeps in 2-second intervals and checks if the client's heartbeat timestamp exceeds 15 seconds. If exceeded, it terminates the WebSocket connection.

### B. Offloading Blocking Operations (`asyncio.to_thread`)
Because the event loop is single-threaded, running any long-running synchronous code (CPU-bound or blocking OS operations) directly on it will freeze all connections and timers. To prevent this, the backend offloads blocking tasks to a thread pool executor using `asyncio.to_thread`:

1. **Active OS Window Polling**:
   Checking active window titles using `pygetwindow` requires querying the Windows OS API.
   ```python
   current_title = await asyncio.to_thread(get_active_window_info)
   ```
2. **Moondream2 VLM Inference**:
   Image inference using Moondream2 is highly CPU and GPU bound. Running it synchronously on the main thread would freeze the server.
   ```python
   description = await asyncio.to_thread(vlm.describe_frame, camera_frame)
   ```

### C. Subprocess Management & Resource Coordination
The backend orchestrates the lifecycle of two external subprocesses: the C++ LLaMA server (`llama-server.exe`) and the Python voice server (`GPT-SoVITS`).
- **Spawning Processes**: Subprocesses are spawned using `subprocess.Popen` with redirected standard output and error pipes (`stdout=subprocess.PIPE, stderr=subprocess.PIPE`).
- **Sequential Termination**: To prevent Windows file-sharing violations and thread lockups during server shutdown, the child processes must be terminated *before* closing their redirected log files. The shutdown pipeline operates as follows:
  1. Terminate subprocesses (`process.terminate()`).
  2. Wait up to 5 seconds for processes to cleanly exit (`process.wait(timeout=5)`).
  3. If they fail to exit, forcibly kill them (`process.kill()`).
  4. Safely close standard stream log files.

---

## 3. Android Frontend Concurrency Design (Kotlin)

The frontend app leverages **Kotlin Coroutines** for structural concurrency, utilizing distinct coroutine contexts (dispatchers) and thread-safe channel buffers.

### A. Coroutine Dispatchers Model
The application segregates workloads using target dispatchers:
- **`Dispatchers.Main`**: Updates the Jetpack Compose user interface, triggers Canvas redrawing for `EyesUi.kt`, and updates Jetpack Compose states (e.g. settings parameters, dynamic subtitles, and connection HUD colors).
- **`Dispatchers.IO`**: Handles disk and network operations. The OkHttp WebSocket listener callbacks, database logging, and raw microphone/speaker actions run exclusively on this pool.
- **`Dispatchers.Default`**: Used for CPU-intensive tasks like computing the volume Root Mean Square (RMS) of audio arrays or raw image manipulation.

### B. Isolation via SupervisorJob
In [AudioRecorder.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/AudioRecorder.kt), the coroutine scope is initialized with a `SupervisorJob`:
```kotlin
private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
```
**Why this matters**: In a standard `Job`, if a child coroutine encounters an unhandled exception (for instance, a hardware error while reading from `AudioRecord`), the failure propagates upward, cancelling the entire parent scope. Any subsequent attempts to record will fail silently. A `SupervisorJob` isolates child failures, ensuring that if one recording or analysis task crashes, the rest of the application (and future recording loops) remains operational.

### C. Thread-Safe Audio Pipelines via Channels
The audio playback system in [AudioTrackPlayer.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/AudioTrackPlayer.kt) uses an asynchronous pipeline to decouple incoming network chunks from hardware speaker output.

1. **Queueing Channel**:
   An unlimited kotlinx coroutine `Channel<ByteArray>` buffers incoming 16kHz Mono PCM packets:
   ```kotlin
   @Volatile private var audioQueue: Channel<ByteArray> = Channel(Channel.UNLIMITED)
   ```
2. **Consumer Coroutine**:
   When playback starts, a consumer loop runs on a background `Dispatchers.IO` coroutine. It suspends on `audioQueue.receive()` until a chunk is available:
   ```kotlin
   playbackJob = scope.launch {
       try {
           while (isActive) {
               val chunk = audioQueue.receive()
               if (chunk.isEmpty()) {
                   // Empty sentinel array indicates end of stream
                   break
               }
               // Write raw PCM bytes directly to AudioTrack buffer
               audioTrack?.write(chunk, 0, chunk.size)
           }
       } catch (e: CancellationException) {
           // Clean cleanup on cancellation
       }
   }
   ```
3. **Preventing Race Conditions**:
   When stopping playback, the player swaps in a fresh, open `Channel` *before* cancelling the current coroutine job. This prevents incoming network threads from attempting to write to a closed channel, which would trigger an exception:
   ```kotlin
   fun stop() {
       val oldQueue = audioQueue
       audioQueue = Channel(Channel.UNLIMITED) // Atomically swap channel
       oldQueue.close()                        // Close old channel to release resources
       playbackJob?.cancel()                   // Terminate active playback job
   }
   ```

### D. JNI Thread Boundaries (Whisper STT)
The [WhisperSTT.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/audio/WhisperSTT.kt) wrapper interacts with the compiled native C++ `whisper.cpp` engine.
- **Context Address Locking**: The JNI memory address pointer `contextAddress` is marked `@Volatile` and checked for initialization before JNI calls.
- **Synchronous Native Execution**: Native functions (`transcribe`, `freeContext`) block the thread they are called from. To prevent UI lockups, `transcribeAudio` wraps these calls inside `withContext(Dispatchers.Default)`:
  ```kotlin
  suspend fun transcribeAudio(audioData: FloatArray): String = withContext(Dispatchers.Default) {
      if (contextAddress == 0L) return@withContext ""
      return@withContext transcribe(contextAddress, audioData)
  }
  ```

### E. CameraX & MediaPipe Vision Pipeline
The visual analysis subsystem in [CameraManager.kt](file:///c:/Users/kaush/Downloads/Projects/WAIFU/phone/app/src/main/java/com/example/waifuphone/vision/CameraManager.kt) uses a dedicated executor to isolate image processing:
- **Dedicated Thread Executor**: CameraX analysis runs on a single-threaded executor (`Executors.newSingleThreadExecutor()`).
- **Throttling Mechanisms**: Landmark recognition and posture classifications run in the background. Frame analysis is throttled to 1 frame per second. If the processor is busy, the frame is skipped instantly, preventing frames from stacking up and consuming CPU/GPU cycles.
