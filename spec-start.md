# Spec — Start & Setup (`spec-start.md`)

> Run WAIFU end-to-end. The companion requires a workstation (LLM + TTS + memory) and an Android device on the same network. Windows-first; Android Studio needed. **Read [security.md](security.md) S1 before running the server on anything but an isolated network.**

## 1. Backend setup (Windows-oriented; `setup_backend.bat` automates steps 2–4)

```bat
:: 1. Clone
git clone https://github.com/sensation-emperor/WAIFU.git && cd WAIFU

:: 2. Python env + deps (requirements.txt uses >= ranges — see roadmap #5)
cd laptop
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

:: 3. Config
copy config.json.template config.json
:: EDIT: llm_model_path (template currently contains an author's path!),
::       llama_server_exe, gpt_sovits_* — or use edge-tts by leaving servers off

:: 4. Preflight + run
python validate_env.py
python server.py        :: WebSocket on 0.0.0.0:8765 (cleartext; no auth)
```

## 2. Local dependencies (choose your stack)

| Service | Port | Needed for | Notes |
| --- | --- | --- | --- |
| llama-server (llama.cpp) + model | 8080 | LLM reasoning | config `llm_model_path`; multi-GB download |
| GPT-SoVITS | 9880 | Cloned-voice TTS | `reference_audio.wav` (6 MB, in repo); rights to be cleared (roadmap #8) |
| edge-tts (fallback) | — | TTS when GPT-SoVITS off | **sends text to Google** (unofficial API; ToS caution) |
| moondream2 | — | VLM captions | `vlm_enabled: false` by default; transformers download on first use |

## 3. Android client

1. Open `phone/` in **Android Studio** (AGP 9.0.1 / Kotlin 2.3.20 from `libs.versions.toml`).
2. NDK + CMake required (`cpp/CMakeLists.txt` builds whisper JNI with vendored ggml headers).
3. Point the WebSocket config at your workstation's LAN IP (cleartext allowed by manifest — see S1).
4. Run on a device; grant mic + camera + notifications; enable "Waifu Notification Listener" in system notification-access settings.

## 4. Verify it works

- `python validate_env.py` reports green.
- Server logs show a WS client connect on 8765 when the app opens.
- Speak → phone STT → backend answers with TTS audio (check `raw_response.wav`).
- Memory: `waifu_memory.db` grows; `scheduler.py` proactivity per `proactive_frequency`.

## 5. Troubleshooting (top issues)

| Symptom | Cause / fix |
| --- | --- |
| Server won't bind 8765 | Port in use — change `websocket_port` in config |
| No LLM replies | llama-server not running / wrong `llm_model_path` — `validate_env.py` first |
| No voice | GPT-SoVITS down and edge-tts offline — network or servers |
| App can't connect | Wrong IP / firewall / wrong network; verify ws URL; remember cleartext-only |
| Config parse silent-defaults | JSON error — server logs `Error loading config` and continues with empty config (E6) |
| Artifacts reappearing in git | `.gitignore` covers wav/sqlite3/chroma — force-adds will slip through; CI guard planned (roadmap #2) |

## 6. First reads after setup

[README.md](README.md) → [`documentation/setup_guide.md`](documentation/setup_guide.md) (deep) → [security.md](security.md) → [privacy-policy.md](privacy-policy.md) → [roadmap.md](roadmap.md).