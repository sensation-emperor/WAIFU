# Spec — UX & Visual (`spec-ux.md`)

> UX (and visual) spec for WAIFU, combined: the Android companion experience, the desktop monitor, and the visual identity. The avatar-eyes UI is the standout; permission friction and cleartext-setup friction are the sore spots.

## 1. Android UX

- **Main screen** (`MainScreen.kt` 26 KB, `MainScreenViewModel.kt` 25 KB): companion chat + animated avatar eyes (`EyesUi.kt` 27 KB) reacting to states; sensorLandscape orientation; PiP support for continued presence.
- **Permission posture** (manifest): CAMERA, RECORD_AUDIO, REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, SYSTEM_ALERT_WINDOW, notification-listener — **several Play-restricted** ([spec-backend.md](spec-backend.md) W3). No in-app permission rationales verified (runtime-unknown); first-run onboarding unverified.
- **Service model:** `AudioForegroundService` (mic type) keeps the loop alive; notification listener gives proactive reach — heavy background footprint (`largeHeap`).

## 2. Backend UX

- `log_panel.py` (67 KB customtkinter): system-monitor desktop hub — sessions, logs, controls; window-awareness via pygetwindow.
- `validate_env.py`: preflight checks (models, servers, config) — a real DX nicety.
- `setup_backend.bat`: bootstrap installer (venv-optional; pip directly) — Windows-first.

## 3. Visual identity

- Compose Material theme (`theme/Color.kt`, `Theme.kt`, `Type.kt`) — default M3 feel; launcher icons present (webp set).
- Eyes avatar: the brand moment — canvas-composed animated eyes; no artwork assets beyond launcher.
- Backend: customtkinter default look; no branding.

## 4. UX gaps (verified/source-informed)

| # | Gap |
| --- | --- |
| U1 | Cleartext WS setup friction ("point at LAN IP") has no TLS guidance ([roadmap.md](roadmap.md) #3) |
| U2 | No in-app consent screens for notifications/camera/voice cloning |
| U3 | No memory-management UI (wipe/TTL) |
| U4 | No face/eyes-off toggle in-app (VLM is config-only) |
| U5 | `allowBackup=true` + battery-ignore permission are undocumented for users |

## 5. Target UX (roadmap Phase 1)

Consent flows (notifications, camera, cloning), memory controls in settings, "privacy mode" toggle, and TLS setup wizard. All in-scope; none expand the companion concept.

## Related
- Visual deep-dive: [spec-visual.md](spec-visual.md) · Data: [spec-data.md](spec-data.md) · Privacy: [privacy-policy.md](privacy-policy.md)