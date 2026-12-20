# Spec — Visual (`spec-visual.md`)

> WAIFU's visual layer: the animated-eyes avatar, Compose theming, and the desktop monitor look. Substantial UI code exists; this spec keeps facts tight (no UI runtime run performed).

## 1. Android visuals

- **Avatar eyes** (`EyesUi.kt`, 27 KB): the emotional core — procedural eye rendering (blink, gaze, mood states) driving the companion feel; wired to `MainScreen`.
- **Main screen** (26 KB): floating glass-ish overlay styling? — unverified; M3 defaults with custom `Theme.kt` colors (284 B Color.kt — small custom palette).
- **Type/Theme:** standard M3 + custom type scale files.
- **Launcher:** full mipmap set (webp, 4 densities × normal/round) + vector drawables — polish present.
- **Orientation:** sensorLandscape — designed landscape-first.

## 2. Backend visuals

- `log_panel.py` customtkinter dashboard: session/status panels, log viewer, controls; tabbed layout (source-informed).
- No web UI; no branding assets.

## 3. Visual debt

| # | Debt |
| --- | --- |
| V1 | No screenshot/walkthrough assets in repo/README |
| V2 | Avatar art is code-only (no design tokens; theme changes = code edits) |
| V3 | Backend monitor uses customtkinter defaults — off-brand vs Android |

## 4. Accessibility snapshot

- Compose M3 baseline (touch targets, contrast) — good by default.
- Avatar conveys state visually only; no haptics/sound design documented beyond TTS (speech IS the output — accessibility-positive for dialogue).
- `log_panel` is terminal-tool accessibility: keyboard-driven, no screen-reader tuning verified.

## Related
- UX: [spec-ux.md](spec-ux.md) · Delivery: [spec-delivery.md](spec-delivery.md)