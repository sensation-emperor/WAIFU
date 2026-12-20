# Commits (`commits.md`)

> History of WAIFU, grounded in commit data. Use with [changelog.md](changelog.md) and [roadmap.md](roadmap.md).

## Headline

Four phases: a minimal start (`a0dbae5` "e"), two PR-based development waves (2026-09-09: memory/database PR #1 and config/schema PR #2), and December 2026 portfolio grooming (README PR #3 + CONTRIBUTING/SECURITY/issue template). Only 8 visible commits — another concentrated-history repo.

## Commit-by-commit (visible history)

| Commit | Date | Theme |
| --- | --- | --- |
| `a0dbae5` | 2026-06-17 | "e" — initial skeleton (repo creation) |
| `9e2d42e` / `c2c0a0a` | 2026-09-09 | **PR #1** — "Update ChromaDB schema with enhanced metadata support and improve project dependencies" |
| `4321f6d` / `2a9e818` | 2026-09-09 | **PR #2** — "Initialize Waifu AI Configuration and Database Schema" (config.json.template, db schema) |
| `5d50cb9` | 2026-12-18 | **PR #3** — README showcase (architecture, capabilities, quickstart, docs index) |
| `6ce7a18`, `18ea3a0`, `b94336c` | 2026-12-18 | CONTRIBUTING.md, SECURITY.md, issue template |

Branch: **master** (not main — API gotcha recorded in [research-log.md](research-log.md) A.1).

## What the history implies (verified observations)

1. **The artifact pile is native to the repo** — `project_code_dump.txt`, DBs, logs, audio, pyc, and landmarker tasks entered with the development PRs; the `.gitignore` that should block them came later or was bypassed. Purge is roadmap #2.
2. **Python backend + Android client both landed by PR #2**; the December commits are docs/infra-only — code frozen since 2026-09-09.
3. **No LICENSE or CI ever entered history.**
4. **December grooming mirrors this portfolio's pattern** (README showcase + policy docs + issue template on 2026-12-18) across repos.

## Observations for maintainers

1. The config template's personal path (`C:\Users\kaush`) entered with PR #2 — history-cleanup (rewrite) is *not* recommended per the docs policy; scrub forward (roadmap #4) and note history leakage in the security postures.
2. Committed memory DBs may contain real data — **remove from the current tree first** (roadmap #2) before any further development; leave history to GitHub support if removal from history is truly needed.

## Related
- What changed: [changelog.md](changelog.md) · Why it looks this way: [decisions.md](decisions.md)