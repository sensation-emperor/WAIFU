# Spec — i18n (`spec-i18n.md`)

> Localization posture of WAIFU: **English-first with one potent exception** — the voice persona prompt is English and the TTS echoes it; localized companion speech would need per-language clone voices.

## 1. String inventory

- Android UI: English strings (`strings.xml` minimal, 72 B — most UI text is inline Compose literals).
- Backend: English logs, config keys, personality prompt (`prompt_text` — a long English voice-sample paragraph), `prompt_lang: "en"`.
- `personalities.json`: English personalities (`tsundere` etc.).
- Docs: English (`README`, `documentation/`).

## 2. Locale-sensitive behaviors

- **TTS language** is a config value (`prompt_lang`) — but GPT-SoVITS cloning is trained on the **reference audio's language**; edge-tts supports many voices (config choice). A "Hindi companion" would require a Hindi reference voice + prompt — architecture supports it, content doesn't ship.
- **Quiet hours** used HH:MM 24h; DST-naive (`time.localtime`).
- **Currency/date formats:** none displayed.
- **Numbers:** log timestamps local-time.

## 3. Recommendation

Keep English; document that companion voice language = reference voice language (cloning constraint). Localizing the UI is standard Compose string-resource work — only if a real audience appears.

## Related
- Data: [spec-data.md](spec-data.md) · UX: [spec-ux.md](spec-ux.md) · Glossary: [glossary.md](glossary.md)