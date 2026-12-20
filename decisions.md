# Decisions (`decisions.md`)

> Architecture/decision records for WAIFU. Status: ✅ Accepted · ⏳ Pending · 🔬 Proposed. This project's decisions center on the tension between **companion intimacy and privacy** — the docs make the tradeoffs explicit.

## ADR-001 — Local-first split-brain architecture (phone capture / workstation reasoning)
- **Status:** ✅ Accepted
- **Context:** Real-time capture on Android; heavy LLM/TTS/VLM/memory on a workstation, joined by WebSocket.
- **Decision:** Keep the split architecture.
- **Consequences:** Best-available local performance; the LAN link is the security boundary (cleartext/unauth today — S1). TLS+auth is a prerequisite for any non-isolated network use (roadmap #3).

## ADR-002 — Notification-listener proactivity (accepted, with consent debt)
- **Status:** ✅ Accepted (⏳ consent/safety follow-ups)
- **Context:** The companion reacts to notifications; the listener reads the whole stream.
- **Decision:** Keep the feature; accept the Play-restricted classification and operator responsibility.
- **Consequences:** Mandatory consent screen + allowlist-first defaults (roadmap #6); document in privacy policy (done).

## ADR-003 — Voice cloning via GPT-SoVITS (reference-audio based)
- **Status:** ✅ Accepted (⏳ rights record)
- **Context:** Few-shot cloning from `reference_audio.wav` (6 MB committed).
- **Decision:** Keep GPT-SoVITS; **decide the asset's fate** (provenance/consent; move to user-supplied by default — roadmap #8).
- **Consequences:** Impersonation/rights risk must be documented (done in [privacy-policy.md](privacy-policy.md) §5 + ToS §4).

## ADR-004 — Long-term memory (SQLite + ChromaDB) without TTL
- **Status:** ✅ Accepted (⏳ retention controls)
- **Context:** Memory is the product; no retention policy exists; stores were committed once.
- **Decision:** Keep memory; add TTL/wipe + export controls (roadmap #9); purge committed stores (roadmap #2).
- **Consequences:** Memory quality vs privacy — user controls become the compromise.

## ADR-005 — On-device STT/vision (whisper.cpp, MediaPipe) — accepted
- **Status:** ✅ Accepted
- **Context:** MIT/Apache stacks vendored on-device.
- **Decision:** Keep data-minimizing on-device processing.
- **Consequences:** Locality is the privacy strength; models in-repo (13 MB) or user-supplied.

## ADR-006 — License (pending)
- **Status:** ⏳ Pending (roadmap #1)
- **Context:** No LICENSE; third-party components MIT/Apache.
- **Options:** MIT (recommended; matches component ecosystem) or Apache-2.0 (notices-heavy given vendored code).
- **Decision needed:** with the artifact purge.

## ADR-007 — Distribution posture (pending): personal sideload only
- **Status:** ⏳ Pending
- **Context:** Play Store would require restricted-permission disclosures (notification listener, SMS-like classes), data-safety forms, and a privacy policy review.
- **Options:** keep sideload-only (recommended now); Play-listed later (major compliance work).
- **Consequences:** Sideloading keeps velocity; documented in [spec-delivery.md](spec-delivery.md).

## Decision index

| ADR | Topic | Status |
| --- | --- | --- |
| 001 | Split-brain architecture | ✅ (⏳ TLS) |
| 002 | Notification listener | ✅ (⏳ consent) |
| 003 | Voice cloning | ✅ (⏳ rights) |
| 004 | Long-term memory | ✅ (⏳ controls) |
| 005 | On-device STT/vision | ✅ |
| 006 | License | ⏳ |
| 007 | Distribution posture | ⏳ |

## Related
- [roadmap.md](roadmap.md) · [plan.md](plan.md) · [privacy-policy.md](privacy-policy.md)