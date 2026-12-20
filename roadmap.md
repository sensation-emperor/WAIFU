# Roadmap — `WAIFU`

> Sequenced improvements for the local companion. Priority: **privacy & hygiene before features** — this track's permission set makes careless defaults genuinely risky.

## Phase 0 — Privacy & hygiene (do first)

| # | Item | Plan ref | Notes |
| --- | --- | --- | --- |
| 1 | **Add a LICENSE** (MIT or Apache-2.0; confirm voice-clone asset separately) | R14 | Unknown reuse rights today |
| 2 | **Purge committed runtime artifacts** (~57 MB): `project_code_dump.txt`, `waifu_server.log.*`, `chroma.sqlite3`, `waifu_memory.db`, `raw_response.wav`, `test_output.pcm`, `slt_embedding.npy`, `laptop/__pycache__/*.pyc` — keep `reference_audio.wav` *only* with documented rights; move `.task` models to release assets (keep repo lean; they're 13 MB) | R16 | `.gitignore` already covers wav/sqlite3/chroma — the files predate it; delete + history note |
| 3 | **Transport & auth** — TLS WebSocket (wss, self-signed for LAN or mTLS), token auth on connect on both sides; set `usesCleartextTraffic="false"` | R13 | [security.md](security.md) S1 |
| 4 | **Scrub personal paths** — `config.json.template` → placeholders; document expected layout | R17 | S4 leak |
| 5 | **Pin Python deps** (`requirements.txt` exact pins; lockfile) + CI install check | R18 | Reproducibility |

## Phase 1 — Permission & policy correctness

| # | Item | Notes |
| --- | --- | --- |
| 6 | **Notification-listener policy** — document (and gate by default) the listener; Play policy requires special disclosure + consent screen if ever distributed; add an in-app opt-in + rationale | R10; [privacy-policy.md](privacy-policy.md) |
| 7 | **Camera/face-data minimization** — face landmarker runs locally; add explicit consent flow + "eyes off" mode; never persist raw frames | R11 |
| 8 | **Voice-cloning consent record** — document provenance of `reference_audio.wav`; add opt-in cloning; consider deleting it from-repo and requiring the user to supply their own | W7 |
| 9 | **Data retention controls** — config for memory TTL/wipe (SQLite + Chroma collections) | R7 |
| 10 | **Battery/background honesty** — document `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` + foreground-mic service usage; keep services stoppable | R12 |

## Phase 2 — Quality infrastructure

| # | Item | Notes |
| --- | --- | --- |
| 11 | **Backend tests** — pytest for protocol frames, scheduler quiet-hours logic, db_manager CRUD/vector recall | R15 |
| 12 | **Android build in CI** — GitHub Actions with Gradle build (whisper JNI needs NDK; cache heavy pieces) | R15 |
| 13 | **Device-farm/e2e checklist** — manual smoke script (phone↔backend loop) since emulators can't test real mic/notification cases | — |
| 14 | **Release process** — tag + APK artifact + changelog; backend pip package (optional) | — |

## Phase 3 — Feature polish (conditional, in-scope)

| # | Item |
| --- | --- |
| 15 | Personality designer UI; scheduler rules editor in log_panel |
| 16 | VLM opt-in toggle surfaced in-app (today config-only) |
| 17 | Multi-session/roaming memory sync (still LAN-only) |

## Deferred (needs decision)

- Play Store distribution, cloud backend hosting, multi-user, monetization, third-party integrations.

## Dependency view

```
Phase 0 (license, artifacts, transport) ──► Phase 1 (permissions/policy) ──► Phase 2 (tests/CI) ──► Phase 3 (polish)
```

## Related
- [plan.md](plan.md) · [security.md](security.md) · [privacy-policy.md](privacy-policy.md) · [decisions.md](decisions.md)