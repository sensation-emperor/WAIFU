# Terms of Service (`terms-of-service.md`)

> Terms for using the WAIFU repository and software — a **privacy-heavy local companion prototype**. Read with [privacy-policy.md](privacy-policy.md) and [security.md](security.md).

## 1. Acceptance

By accessing, cloning, building, or running this repository, you agree to these terms.

## 2. What the software is

A local AI voice/vision companion: Kotlin/Compose Android client + Python asyncio backend. It records audio, reads notifications (when enabled), uses the camera for landmarking, maintains long-term local memories, and can clone a voice from a reference sample. It is a **personal prototype**, not a published app, service, or product.

## 3. License & intellectual property

- **No LICENSE file is present** (roadmap #1). Until added, default "all rights reserved" applies: view/run for personal evaluation; **no redistribution rights granted** by visibility.
- Third-party components: whisper.cpp (MIT), ggml (MIT), MediaPipe Tasks (Apache-2.0), GPT-SoVITS (MIT), edge-tts (unofficial Google binding; Google ToS apply), sentence-transformers (Apache-2.0), torch/transformers (BSD-like), AndroidX/Jetpack (Apache-2.0) — each under its own terms.
- **`reference_audio.wav`** rights are undocumented; do not redistribute it or cloned-voice outputs without clearing rights (see §4).

## 4. Your data & sensitive use

- By using the software you consent to it processing: your speech, notification content (when the listener is enabled), camera-derived landmarks, sensor data, and conversation memory — all locally ([privacy-policy.md](privacy-policy.md)).
- **Do not** enable the notification listener or VLM in contexts where others' private data would be ingested without their consent.
- **Do not** clone voices without permission; cloned-voice output may be regulated (impersonation/rights) in your jurisdiction.
- The operators/authors receive no data; but the LAN server is unauthenticated and cleartext today — **run only on networks you control** ([security.md](security.md) S1).

## 5. Acceptable use

You may use the software for personal, non-commercial experimentation. You must **not**:
- deploy it where it could capture third parties' notifications/voices/faces without consent;
- distribute the software (no license) or its bundled voice/memory artifacts;
- use cloned voices for deception or impersonation;
- misrepresent the project's privacy posture (cleartext/unauth LAN; unpinned deps; committed artifacts).

## 6. No warranty (DISCLAIMER)

THE SOFTWARE IS PROVIDED **"AS IS"**, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT. Known gaps are documented ([plan.md](plan.md), [security.md](security.md), [spec-errors.md](spec-errors.md)): no CI, no LICENSE, cleartext transport, committed artifacts, unpinned ML stack. You accept all risk, including data exposure on shared networks and LLM misbehavior.

## 7. Limitation of liability

To the maximum extent permitted by law, the authors shall **not** be liable for any claim or damages from use — including intercepted conversations, leaked memories, cloned-voice misuse, or model outputs.

## 8. Not professional advice

LLM/VLM outputs and memory recall are unreliable by nature; the companion is not a health, safety, or legal assistant.

## 9. Third-party components

Covered in §3; the project doesn't warrant them.

## 10. Changes

Terms may change; the version on `master` is current.

## 11. Contact

GitHub issues / Security Advisories on `sensation-emperor/WAIFU`.

## Related
- Privacy: [privacy-policy.md](privacy-policy.md) · Security: [security.md](security.md) · Scope: [plan.md](plan.md)