# Troubleshooting & Diagnostics Guide

This document outlines common error symptoms, root causes, log signatures, and step-by-step resolution pathways for the WAIFU system, grounded in the codebase.

---

## 1. Network & WebSocket Failures

### Symptom: Phone app is stuck in a "Connecting..." loop or logs frequent reconnection backoffs
- **Root Cause 1: Mismatched IP Address**
  The server's local host IP (e.g. `192.168.1.15`) has changed because of local router DHCP lease expiration, but the phone app is still attempting to connect to the outdated IP address stored in preferences.
- **Root Cause 2: Windows Defender/Third-Party Firewall Blocking Port `8765`**
  The backend python process is blocked by the Windows Defender Firewall from accepting incoming TCP connection requests on public/private profiles.
- **Log Signatures (Android Logcat)**:
  ```text
  W/WebSocketManager: Connection failed: Failed to connect to /192.168.1.15:8765
  I/WebSocketManager: Scheduling reconnect in 2000 ms (attempt 1)
  ```
- **Resolution Pathway**:
  1. **Check IP Address**: Run `ipconfig` in PowerShell on the laptop. Note the `IPv4 Address` under your active Wi-Fi adapter. Ensure it matches the IP typed on the phone app's connect panel.
  2. **Verify Server Listening**: Run `netstat -ano | findstr 8765` on the laptop to ensure python is successfully bound to the port:
     ```text
     TCP    0.0.0.0:8765           0.0.0.0:0              LISTENING       12345
     ```
  3. **Check Firewall Rules**: Open Windows Defender Firewall -> Advanced Settings. Create an **Inbound Rule** allowing TCP port `8765` for Python, or temporarily disable the firewall to verify connectivity.
  4. **Verify Wi-Fi Isolation**: Make sure both the phone and laptop are on the *same network* and that "AP Isolation" (Access Point isolation) is disabled in your router settings.

---

## 2. Audio Capture & Whisper STT Errors

### Symptom: Barge-in does not trigger when speaking over the avatar
- **Root Cause 1: System STT Fallback Active**
  If the Whisper native model file (`ggml-tiny.bin`) is missing or failed to initialize, the phone ViewModel automatically falls back to Android's built-in `SpeechRecognizerManager` (System STT). 
  Because System STT captures and processes microphone input internally, the custom `AudioRecorder` capturing loop (which calculates audio RMS values) is bypassed, disabling the volume RMS checks needed for barge-in.
- **Root Cause 2: Miscalibrated Noise Floor / Echo Leakage**
  If the speaker volume is routed directly to the microphone path (lack of acoustic isolation) and dynamic echo cancellation is not sufficient, the player output triggers false positives in the volume calculation loop, confusing speaker output with user speech.
- **Log Signatures (Android Logcat)**:
  ```text
  W/MainScreenViewModel: Whisper STT failed to initialize. Falling back to System SpeechRecognizer.
  I/AudioRecorder: Barge-in threshold calculation bypassed.
  ```
- **Resolution Pathway**:
  1. **Verify Whisper Assets**: Verify that `ggml-tiny.bin` exists inside the phone assets directory:
     `phone/app/src/main/assets/ggml-tiny.bin`
  2. **Force Calibration**: On the app settings screen, tap **"Calibrate AEC"**. This plays a test 440Hz sine wave and measures acoustic echo leakage to dynamically adjust the RMS barge-in threshold offset.
  3. **Inspect Output Audio Path**: Ensure the speaker routing in `AudioRecorder.kt` does not conflict with phone hardware. Verify echo cancellation is enabled:
     ```kotlin
     if (AcousticEchoCanceler.isAvailable()) {
         AcousticEchoCanceler.create(audioRecord.audioSessionId)?.enable(true)
     }
     ```

### Symptom: Native JNI crash on startup or when starting recording
- **Root Cause: Missing Compiled Whisper Shared Libraries (`.so` files)**
  The native C++ bindings for `whisper.cpp` were not compiled for the device's CPU architecture (e.g. `arm64-v8a`, `armeabi-v7a`, `x86_64`).
- **Log Signatures (Android Logcat)**:
  ```text
  E/AndroidRuntime: FATAL EXCEPTION: main
  java.lang.UnsatisfiedLinkError: dalvik.system.PathClassLoader[...] couldn't find "libwhisper-jni.so"
  ```
- **Resolution Pathway**:
  1. Synchronize Gradle files in Android Studio. Ensure that CMake and NDK dependencies are installed.
  2. Rebuild the project (`Clean Project` -> `Rebuild Project`). This triggers the compiled native compilation outputs defined in `phone/app/src/main/cpp/CMakeLists.txt` to generate the `.so` binaries.

---

## 3. Audio Playback & Output Glitches

### Symptom: Audio outputs contain "popping" noises, clicking sounds, or skipped phrases
- **Root Cause 1: AudioTrack Buffer Underruns**
  The server streams binary audio chunks slower than the device plays them back, causing the `AudioTrack` buffer to empty (underrun) before the next packet arrives. This causes brief audio silences that sound like clicks or pops.
- **Root Cause 2: Stale Stream ID Packets**
  If the user speaks a new command while the backend is still streaming the audio response for the previous command, the server cancels the old generation and increments the active `stream_id`. If some stale packets with the old `stream_id` are still in flight over the WebSocket, the phone will receive them. If not discarded, they will mix with the new audio and sound like gibberish.
- **Log Signatures (Android Logcat)**:
  ```text
  W/AudioTrack: underrun occurred: write size [...] matches min size
  W/WebSocketManager: Discarding binary chunk from stale stream [...]
  ```
- **Resolution Pathway**:
  1. **Configure Low Latency Buffer**: Verify `AudioTrackPlayer.kt` dynamically calculates appropriate buffer sizes using:
     ```kotlin
     val minBufferSize = AudioTrack.getMinBufferSize(sampleRate, channelConfig, audioFormat)
     val bufferMultiplier = 4 // Set multiplier to avoid hardware timing gaps
     ```
  2. **Discard Stale Stream IDs**: Ensure the `WebSocketManager` binary receiver strictly compares incoming stream IDs against the current target stream ID before forwarding chunks:
     ```kotlin
     val streamId = ByteBuffer.wrap(header).int
     if (streamId == activeStreamId) {
         audioPlayer.queueChunk(pcmData)
     }
     ```

---

## 4. AI Models & Backend Inference Errors

### Symptom: LLM Generation returns empty strings, JSON Decode Errors, or crashes
- **Root Cause 1: LLM Server Port Conflict**
  The LMStudio or local `llama-server.exe` instance is not running or is bound to a port other than the one specified in the server's `config.json` (default `8080`).
- **Root Cause 2: Non-Greedy Regex Failures on Nested JSON**
  The LLM output contains nested JSON objects (such as the scheduler configuration object). The non-greedy regex `(\{.*?\})` in `brain_client.py` matches only up to the first closing brace, returning a truncated and invalid JSON string.
- **Log Signatures (waifu_server.log)**:
  ```text
  ERROR:brain_client:JSONDecodeError encountered: Expecting value: line 1 column 98 (char 97)
  WARNING:brain_client:Regex match failed. Output text did not contain valid JSON payload.
  ```
- **Resolution Pathway**:
  1. **Verify API Endpoint**: Open a browser on the laptop and navigate to `http://localhost:8080/v1/models`. Verify that it returns a JSON list of loaded GGUF models.
  2. **Fix Regex Parser**: In `brain_client.py` [Line 220-255](file:///C:/Users/kaush/Downloads/Projects/WAIFU/laptop/brain_client.py#L220-L255), ensure the fallback parser is active, or replace it with a greedy matcher `r"(\{.*\})"` which captures the entire nested block.
  3. **Check GPU VRAM Allocations**: If using CUDA, check VRAM utilization with `nvidia-smi`. Reduce model context size (`n_ctx`) or offload fewer layers to GPU inside LMStudio if out-of-memory errors occur.

### Symptom: TTS generation fails when transcript contains emojis or smart quotes
- **Root Cause: GPT-SoVITS API Unicode Incompatibility**
  The default text-to-speech model cannot process Unicode smart quotes (e.g., `“`, `”`, `’`) or emojis, causing the model to throw exceptions or hang during synthesis.
- **Log Signatures (waifu_server.log / GPT-SoVITS Console)**:
  ```text
  AssertionError: Text contains characters not in vocabulary.
  HTTP/1.1 500 Internal Server Error
  ```
- **Resolution Pathway**:
  1. **Unicode Sanitization**: In `tts_engine.py`, make sure text inputs are normalized using NFKC Unicode normalization:
     ```python
     text = unicodedata.normalize('NFKC', text)
     ```
  2. **Punctuation Substitution**: Add mappings to convert curly smart quotes and dashes to their standard ASCII equivalents:
     ```python
     text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
     ```
  3. **Symbol Stripping**: Use regular expressions to remove emojis and non-alphanumeric symbols before posting payloads to the SoVITS API.
