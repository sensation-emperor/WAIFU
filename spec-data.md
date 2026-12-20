# Spec — Data (`spec-data.md`)

> Data handled by WAIFU across phone, backend, and stores. This is the **privacy-heaviest spec** in the restored set: notification content, voice, camera frames context, and long-term memory — all local, but persistent and (currently) LAN-exposed by default.

## 1. Data flows

| Data | Phone → | Backend → | Stored? |
| --- | --- | --- | --- |
| Speech audio | WebSocket binary frames → (STT on phone; text to backend) | — | no (streamed) |
| STT text | — | BrainClient → LLM | SQLite events |
| Notification content | `WaifuNotificationListener` reads device notifications | forwarded over WS → LLM (optional per allowlist) | events/sessions |
| Camera landmark data | `VisionProcessor` (on-device MediaPipe) | optional VLM captions | not persisted (unverified at runtime) |
| Sensor data | `SensorReader` | context in prompts | transient |
| LLM responses / TTS | audio back to phone | — | sessions/user_facts (derived) |
| Desktop context | — | `pygetwindow` active window feed → log_panel/scheduler | transient |

## 2. Persistent stores (both committed in-repo — see roadmap #2)

| Store | File | Contents |
| --- | --- | --- |
| SQLite | `laptop/waifu_memory.db` (28 KB committed) | events, sessions, user_facts |
| ChromaDB | `laptop/chroma_db/chroma.sqlite3` (188 KB committed) | embeddings + vectors of memory content |
| Audio | `raw_response.wav` (32 KB), `reference_audio.wav` (6 MB) | TTS outputs; **reference voice sample** |
| Logs | `waifu_server.log.3` (1 MB) | old runtime logs |
| Code dump | `project_code_dump.txt` (31.7 MB) | exported repo content (should never be committed) |
| Models | `face_landmarker.task`, `pose_landmarker.task` (13 MB) | MediaPipe assets (legit but large) |

## 3. Retention controls

- **None implemented** — no memory TTL/wipe config; stores grow indefinitely (roadmap #9).
- Android: `allowBackup=true` — app data (incl. any local prefs/session keys) eligible for device backups (Play policy consideration).

## 4. Privacy classification (full: [privacy-policy.md](privacy-policy.md))

1. **Notification content = sensitive personal data** (financial, private chats, OTPs).
2. **Voice**: recordings + cloned-voice output; `reference_audio.wav` rights undocumented (W7).
3. **Faces**: landmark coordinates only (no raw frames persisted — verify at runtime); camera permission needed regardless.
4. **Provenance leak**: committed `waifu_memory.db`/`chroma.sqlite3` may contain real conversation memory — public-repo exposure if so (purge first, roadmap #2).

## 5. Data-quality notes

- Embedding recall quality depends on sentence-transformers models (unpinned).
- No data versioning/migration framework; schema evolution is manual.

## Related
- Engine: [spec-engine.md](spec-engine.md) · Privacy: [privacy-policy.md](privacy-policy.md) · Database docs: [`documentation/database_memory.md`](documentation/database_memory.md)