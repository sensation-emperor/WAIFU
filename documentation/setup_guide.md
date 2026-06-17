# System Setup & Deployment Guide

This document describes the steps required to set up the laptop backend server, configure parameters, and build/deploy the Android frontend application.

---

## 1. Laptop Backend Setup

### Prerequisites
- Install **Python 3.10.x** or newer (Python 3.12.10 verified in this project).
- Ensure standard virtual environment packages are available.

### Step 1: Configure Virtual Environments & Dependencies
Open PowerShell and navigate to the project directory:
```powershell
# Create the python virtualenv
python -m venv .venv

# Activate the virtualenv
.venv\Scripts\Activate.ps1

# Install requirements packages
pip install -r laptop/requirements.txt
```

### Step 2: Set Up AI Model Weights

#### A. LLM GGUF Model
- Download the Qwen3-4B-GGUF model checkpoint (e.g. `Qwen3-4B-Q4_K_M.gguf`).
- Save the `.gguf` file to your LMStudio models directory or custom project path:
  `C:\Users\kaush\.lmstudio\models\lmstudio-community\Qwen3-4B-GGUF\Qwen3-4B-Q4_K_M.gguf`

#### B. GPT-SoVITS Model Weights
- Install the local virtualenv inside the `laptop/GPT-SoVITS/` folder:
  ```powershell
  cd laptop/GPT-SoVITS
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- Download the base GPT-SoVITS model checkpoints (e.g. `s2G488k.pth`, `s2D488k.pth`) and place them inside the `laptop/GPT-SoVITS/GPT_SoVITS/pretrained_models/` folder.

#### C. Moondream2 VLM Checkpoints
- Ensure an active internet connection on the first boot. The Python script downloads Moondream2 model weights automatically from Hugging Face:
  `vikhyatk/moondream2` (revision `2024-08-26`).

---

## 2. Configuration Settings Reference (`config.json`)

The server parameters are loaded from [laptop/config.json](file:///c:/Users/kaush/Downloads/Projects/WAIFU/laptop/config.json). Below is the comprehensive list of keys:

| Key Name | Data Type | Default Value | Description |
| :--- | :--- | :--- | :--- |
| `laptop_ip` | String | `"127.0.0.1"` | Local network IP address of the laptop. |
| `websocket_host` | String | `"0.0.0.0"` | Host binding interface for the server listener. |
| `websocket_port` | Integer | `8765` | WebSocket TCP port. |
| `llm_model_path` | String | `""` | Absolute file path to the LLM `.gguf` model file. |
| `llama_server_exe` | String | `"llama-server\\llama-server.exe"` | Path to the llama-server executable. |
| `llm_port` | Integer | `8080` | Native HTTP API port for llama-server. |
| `gpt_sovits_dir` | String | `"GPT-SoVITS"` | Working directory of the GPT-SoVITS API script. |
| `gpt_sovits_python`| String | `"GPT-SoVITS\\.venv\\Scripts\\python.exe"`| Executable path for the SoVITS python interpreter. |
| `gpt_sovits_url` | String | `"http://127.0.0.1:9880/tts"` | Target local endpoint for speech synthesis requests. |
| `reference_audio_path`| String | `"reference_audio.wav"` | Voice clone target reference WAV path (16kHz PCM). |
| `prompt_text` | String | `"..."` | Reference text spoken in the voice clone target audio. |
| `prompt_lang` | String | `"en"` | Language indicator code for prompt audio (`en` or `zh`). |
| `vlm_enabled` | Boolean | `true` | Enables/Disables base64 camera frame analysis. |
| `vlm_model_id` | String | `"vikhyatk/moondream2"` | Hugging Face model identifier for the VLM. |
| `behavior_intensity`| String | `"playful"` | Timbre styling (e.g. `calm`, `playful`, `energetic`, `quiet`). |
| `personality` | String | `"tsundere"` | Active personality (e.g. `tsundere`, `kuudere`, `dandere`, `yandere`). |
| `prefix_prompt` | String | `""` | Optional system prompt layer injection. |
| `proactive_frequency`| Integer | `6` | Number of heartbeats between proactive LLM comments. |
| `quiet_hours_enabled`| Boolean | `false` | Enables/Disables night mode volume overrides. |
| `quiet_hours_start` | String | `"22:00"` | HH:MM format starting quiet boundary. |
| `quiet_hours_end` | String | `"08:00"` | HH:MM format ending quiet boundary. |
| `suppression_focus_enabled`| Boolean | `false` | Enables/Disables active developer app muting. |
| `focus_apps` | List[str]| `["Android Studio", ...]` | Process titles which trigger speech throttling. |
| `suppression_meeting_enabled`| Boolean | `false` | Enables/Disables video call muting. |
| `meeting_apps` | List[str]| `["zoom", "teams", ...]` | Process titles which mute proactive comments. |
| `dnd_enabled` | Boolean | `false` | Global Do Not Disturb toggle; overrides all proactive voice lines. |
| `coding_companion_enabled`| Boolean | `true` | Enables/Disables coding assistant context injection. |
| `notification_allowlist_enabled`| Boolean| `false` | Enables/Disables notification app filters. |
| `notification_allowlist`| List[str]| `[]` | Package name prefixes allowed to post notifications. |

---

## 3. Environment Diagnostics (`validate_env.py`)

Run the diagnostics script inside the active python virtualenv to verify system configuration:
```powershell
python laptop/validate_env.py
```
This utility sequentially checks:
1. **Python Version**: Confirms `Python >= 3.10.x` is active.
2. **Library Installation**: Verifies package imports (`websockets`, `pydantic`, `openai`, `requests`, `librosa`, `soundfile`, `chromadb`, `sentence_transformers`, `customtkinter`).
3. **Configuration Check**: Verifies `config.json` exists and parses cleanly.
4. **Model Check**: Confirms the GGUF file exists at the path specified in `llm_model_path`.
5. **Runtime Check**: Confirms the executable path specified in `llama_server_exe` is valid.
6. **Audio Check**: Verifies that the cloned WAV audio is present.
7. **SQLite Database**: Verifies connection status and table existence (`events`, `sessions`, `user_facts`).
8. **ChromaDB**: Confirms the directory specified exists and is writeable.

---

## 4. Phone Application Compilation & NDK Assets

### Prerequisites
- Install **Android Studio** (Koala or newer).
- Configure Android SDK API Level 26+.

### Step 1: Install Asset Task files
- Download the MediaPipe Face Landmarker model:
  `face_landmarker.task`
- Download the MediaPipe Pose Landmarker model:
  `pose_landmarker.task`
- Save both model files to the application assets directory:
  `phone/app/src/main/assets/`

### Step 2: Setup Whisper model JNI
- Download the Whisper tiny model weight file:
  `ggml-tiny.bin`
- Save the binary model to the assets folder:
  `phone/app/src/main/assets/`
- Sync the Gradle files in Android Studio. The CMake build configuration compiles native JNI libraries (`whisper-jni.cpp`) on app build.

### JNI Reference Exports
The compiled native code in `whisper-jni.cpp` exposes three function entry points mapped inside `WhisperSTT.kt`:
1. `Java_com_example_waifuphone_audio_WhisperSTT_initContext(JNIEnv* env, jobject thiz, jstring modelPath)`:
   Loads model weights from assets, instantiates the native `whisper_context`, and returns its memory address pointer (`jlong`).
2. `Java_com_example_waifuphone_audio_WhisperSTT_transcribe(JNIEnv* env, jobject thiz, jlong contextAddress, jfloatArray audioData)`:
   Accepts a raw float array representation of the user speech, locks the native context address, performs recognition, and returns the transcript text as a Java string.
3. `Java_com_example_waifuphone_audio_WhisperSTT_freeContext(JNIEnv* env, jobject thiz, jlong contextAddress)`:
   Releases the loaded native context memory pointer to avoid memory leaks.
