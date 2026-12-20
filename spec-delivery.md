# Spec — Delivery (`spec-delivery.md`)

> How WAIFU is delivered: source-only, Windows-first backend, Android Studio build for the client. No packaging, no releases, no distribution path — and several delivery-blocking hygiene items.

## 1. Delivery model

| Aspect | State |
| --- | --- |
| Distribution | GitHub source (`sensation-emperor/WAIFU`, public, **master**) |
| Backend | `python laptop/server.py` after `setup_backend.bat`/manual install; Windows-first (bat, pygetwindow), cross-platform possible |
| Android | Open `phone/` in Android Studio; NDK/CMake for whisper JNI; no APK artifact/release |
| Packaging | None (no pyinstaller dist committed — though `laptop/WaifuSystemMonitor.spec` exists for log_panel packaging) |
| CI/releases | None / none |
| Runtime prerequisites | llama.cpp server + model (~GB), GPT-SoVITS + reference voice, VLM optional, Android device on same LAN |

## 2. Delivery blockers today

1. **~57 MB junk artifacts** in-repo (31.7 MB dump, DBs, logs, audio) — bloats clones and risks leaking memory data (roadmap #2).
2. **No LICENSE** (roadmap #1) — redistribution undefined.
3. **No CI** (roadmap #11–12) — nothing proves either track builds.
4. **Cleartext WS on 0.0.0.0** — must not be recommended for any semi-public network use without TLS+auth (roadmap #3).
5. **Local-model expectations** (llama-server, GPT-SoVITS, models) are multi-GB manual setup — a setup guide exists (`documentation/setup_guide.md`, `validate_env.py`) but no bundle story.

## 3. Proposed delivery path (roadmap #14 + Phase 2)

1. Hygiene + license + CI first (Phases 0–2).
2. Backend: optional PyInstaller bundles (spec file exists) + pinned requirements.
3. Android: tagged APK release artifacts from CI (debug + signed release).
4. Companion runtime: `docker-compose` for llama-server + GPT-SoVITS (optional; keeps LAN story).
5. TLS: generate certs during setup; token enrollment via QR.

## 4. Reproducibility

- Python: unpinned `>=` ranges — not reproducible today (roadmap #5).
- Android: version catalog present ✅ (`libs.versions.toml`), Gradle wrapper committed ✅ — but no CI proof.

## 5. Delivery checklist (future release)

- [ ] LICENSE; artifact purge; pins; TLS+auth
- [ ] CI (backend pytest + Android assembleDebug)
- [ ] Tag v0.1.0 + APK + changelog
- [ ] Setup wizard/doc refresh incl. TLS + model download script

## Related
- Start: [spec-start.md](spec-start.md) · CI: [spec-ci.md](spec-ci.md) · Security: [security.md](security.md) · Setup doc: [`documentation/setup_guide.md`](documentation/setup_guide.md)