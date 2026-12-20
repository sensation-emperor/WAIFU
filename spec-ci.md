# Spec — CI (`spec-ci.md`)

> CI reality for WAIFU: **none.** `.github/` contains only an issue template (verified via tree). Neither the Python backend nor the Android client is built or tested by automation.

## 1. Facts

- `.github/ISSUE_TEMPLATE/bug_report.yml` only — **no workflows**.
- Actions API workflow list: (not queried — tree evidence sufficient: no `.github/workflows/`).
- No dependabot config either (tree: none). No badges.

## 2. What CI should eventually do

| Job | Command | Notes |
| --- | --- | --- |
| backend-test | `pip install -r laptop/requirements.txt` (pinned first — roadmap #5) + `pytest` (suite to write, roadmap #11) | Protocol frames, scheduler, db_manager |
| android-build | Gradle `assembleDebug` with NDK for whisper JNI (cached) | Heavy: 13 MB task assets, ggml build; consider release-only + weekly |
| lint | `ruff` (py), `ktlint` (kotlin) | Cheap cadence |
| hygiene-guard | CI check that blocks `project_code_dump.txt`, `*.db`, `*.wav` (as committed today) re-entry | Enforces Phase-0 purge (roadmap #2) |

## 3. Constraints

- Android builds need the matching SDK/NDK versions (AGP 9.0.1, Kotlin 2.3.20 — futures of the catalog); runner setup is standard GitHub-hosted.
- whisper.cpp JNI needs CMake + NDK on runner; builds are slow — cache `~/.gradle` and prebuilt ggml.
- Backend heavies (torch/transformers/sentence-transformers) make installs slow; pin first.

## 4. Success criteria

PRs run both jobs; the hygiene guard blocks artifact re-commit; a backend unit suite is green within 10 minutes.

## Related
- Roadmap: [roadmap.md](roadmap.md) Phase 2 · Start: [spec-start.md](spec-start.md) · Errors: [spec-errors.md](spec-errors.md)