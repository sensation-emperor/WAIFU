# Privacy Policy (`privacy-policy.md`)

> Data practices of WAIFU — the most data-sensitive repo in this portfolio. Read fully before use: this companion **reads your notifications, listens to you, sees through your camera (landmarking), clones a voice, and memorizes conversations long-term** — all locally, but with real exposures (LAN server, committed memories).

## 1. What the software is

A local AI voice/vision companion: Android client + Python workstation backend, communicating over WebSocket on your LAN.

## 2. Data collected / processed

| Data | Where | Purpose | Persistence |
| --- | --- | --- | --- |
| Speech audio | phone → backend | STT, conversation | streamed (not stored); TTS outputs may be cached as wav |
| **Notification content** | phone (NotificationListener) → backend → LLM | proactive context | events/sessions (SQLite) |
| Camera frames → landmarks | phone (MediaPipe, on-device) | eye/pose awareness; optional VLM captions | not persisted (verify target) |
| Sensor data | phone | context | transient |
| Conversation text & LLM responses | backend | reasoning | **SQLite + ChromaDB (long-term memory)** |
| Active windows/notifications (desktop) | backend `pygetwindow` | suppression/monitor | transient |
| Voice sample (`reference_audio.wav`) | backend | GPT-SoVITS cloning | committed file (6 MB) |

## 3. Third parties

- **None by default** — all inference local (llama.cpp, GPT-SoVITS, moondream2, whisper.cpp, MediaPipe, sentence-transformers). edge-tts (when used) sends text to **Google** (unofficial binding; ToS considerations — [research-log.md](research-log.md), PaymentDataAnalysis B.2).
- No telemetry, no analytics, no accounts.

## 4. Retention & deletion

- **Long-term memory is the point**: sessions/events/facts persist in SQLite + ChromaDB indefinitely; **no TTL/wipe controls exist** (roadmap #9).
- Committed stores (`waifu_memory.db`, `chroma.sqlite3`, logs) are **public-repo copies** — treat as a breach if populated; purge (roadmap #2) then use `git` history care.
- Android `allowBackup=true` — app data eligible for OS backups.
- Deletion = delete the laptop stores + clear phone app data; document this in the setup guide once memory controls land.

## 5. Legal framing

- You are the operator and data controller for your own (and your device's) data. **Notification content and voice are sensitive personal data**; DPDPA 2023 / GDPR analysis applies to you if you use it beyond purely personal use — consent screen for the listener is warranted regardless (roadmap #6).
- Voice cloning: cloning a voice you don't own/permission is restricted in many jurisdictions (`reference_audio.wav` provenance undocumented — roadmap #8).
- Play Store distribution would require a full data-safety disclosure + restricted-permission declarations — out of scope today ([spec-delivery.md](spec-delivery.md)).

## 6. Children

Companion app; not directed at children; conversation memory could include children's voices if used around them — operator responsibility; no age gate (personal tool).

## 7. Changes

Config defaults, memory TTL, or egress changes require updating this policy in the same change ([changelog.md](changelog.md), [decisions.md](decisions.md)).

## 8. Contact

GitHub issues / Security Advisories on `sensation-emperor/WAIFU` ([SECURITY.md](SECURITY.md)).

## Related
- Security: [security.md](security.md) · Data: [spec-data.md](spec-data.md) · Terms: [terms-of-service.md](terms-of-service.md)