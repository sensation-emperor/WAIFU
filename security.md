# Security (`security.md`)

> Threat review of WAIFU — the **privacy-and-network posture** repo of this portfolio. A companion app with notification-reading, camera, microphone, voice cloning, and an unauthenticated cleartext LAN server. `SECURITY.md` exists with proper advisories guidance ✅ — but the code posture needs work.

## 1. Findings (ranked)

### S1 — Cleartext, unauthenticated WebSocket on `0.0.0.0:8765` — Critical
- `laptop/server.py` binds all interfaces; protocol has Hello/Heartbeat but **no credential exchange verified**; Android sets `usesCleartextTraffic="true"`.
- **Impact:** anyone on the LAN can connect to the brain (prompts/TTS), and traffic (speech text, responses, notification-derived content) is plaintext — sniffable. On the wrong network, this leaks private conversation continuously.
- **Fix:** wss (self-signed/mTLS) + token auth (roadmap #3).

### S2 — Notification-listener + camera + mic permission stack — High (by design, needs consent)
- `WaifuNotificationListener` reads **all notifications** (OTPs, chats, finance) — Google Play restricts this class; PTKD: full notification stream = serious responsibility. Camera/face landmarking and mic foreground service add to the stack; **no in-app consent/rationales verified** (roadmap #6–7; [privacy-policy.md](privacy-policy.md)).

### S3 — Committed user-data artifacts — High (if populated)
- `waifu_memory.db` + `chroma.sqlite3` (memory contents!) and `waifu_server.log.3` (1 MB runtime logs) are **in the public repo** — if they contain real conversation memory, that's a leak today. Purge immediately (roadmap #2); CI guard keeps them out.

### S4 — Personal-path leak in config template — Low
- `config.json.template` ships `C:\Users\kaush\.lmstudio\…` — author's username + path layout exposed. Scrub to placeholders (roadmap #4).

### S5 — Voice-cloning asset without documented rights — Medium
- `reference_audio.wav` (6 MB) powers GPT-SoVITS cloning; provenance/consent **undocumented**. Cloning someone's voice without consent is legally risky; document or remove (roadmap #8).

### S6 — Prompt injection via notification/speech content — Medium
- Notification text flows into LLM prompts (allowlist-gated, but default allowlist empty = all?) — treat as untrusted; add system-prompt hardening + content screening.

### S7 — VLM/camera data minimization — Medium (when enabled)
- `vlm_enabled` default false ✅; when on, frames → captions; ensure no raw-frame persistence (unverified at runtime) and gate usage.

### S8 — Unpinned ML stack — Medium (supply chain)
- `torch>=2.0`, `transformers>=4.35`, `chromadb>=0.4` etc. — pin (roadmap #5); Python wheels are large supply-chain surface.

### S9 — Device-policy permissions — Low–Medium
- `SYSTEM_ALERT_WINDOW`, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, `allowBackup=true`, `largeHeap` — heavy for the Play policy; acceptable for a personal sideloaded app **if documented** (U5).

## 2. Strengths

- On-device STT/vision (whisper.cpp, MediaPipe) — data stays local ✅.
- Local-first LLM/TTS/VLM — no cloud by default ✅.
- `SECURITY.md` → GitHub private advisories ✅ (proper for a fork-local project).
- `validate_env.py` + setup guide — good deployment DX.
- `vlm_enabled` default-off ✅.

## 3. Posture summary

| Scenario | Posture |
| --- | --- |
| Personal LAN (isolated network) | Acceptable-ish with S1 acknowledged; fix S1 anyway |
| Shared/office wifi | **Unacceptable** until wss+auth (S1) |
| Public distribution (Play) | Needs full privacy policy + restricted-permission disclosures (S2/S9) — out of scope today |

## 4. Prioritized actions (roadmap Phase 0–1)

1. Artifact purge + guard (S3)
2. WSS + auth (S1)
3. Consent flows (S2)
4. License + pins (S8; roadmap #1/#5)
5. Config scrub (S4) + voice asset decision (S5)
6. LLM input hardening (S6)

## 5. Reporting

Per `SECURITY.md`: private report via GitHub Security Advisories; no public issues for vulnerabilities.

## Related
- Backend specifics: [spec-backend.md](spec-backend.md) · Privacy: [privacy-policy.md](privacy-policy.md) · Data: [spec-data.md](spec-data.md)