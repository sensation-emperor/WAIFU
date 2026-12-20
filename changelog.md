# Changelog — `WAIFU`

> Keep a Changelog format, commit-dated. "Unreleased" = this documentation restoration.

## [Unreleased] — Documentation restoration + verification (2026-12)

### Added
- Full **22-file documentation system** (README expanded, plan, roadmap, changelog, commits, 11 specs, security/privacy/terms, research-log, glossary, decisions, play-listing) — cross-linking the preserved [`documentation/`](documentation/README.md) set.
- **Verification records:** permission inventory (manifest), cleartext-WebSocket finding, ~57 MB committed-artifact inventory, config path leak, master-branch gotcha, no-LICENSE/no-CI facts, component licenses.

### Changed
- **README** — preserved the (accurate) architecture/capabilities; added the verified-gaps table (W1–W8), corrected quickstart security pointer, and the docs index. No correction of false claims was needed in the README itself; the gaps were *unmentioned*, not mis-stated.

### Notes
- No source code modified. Existing `documentation/` files were **not** edited (preserved as the deep-dive layer; this 22-file set links to them).
- Artifact purge, LICENSE, CI, TLS remain as roadmap items — **not** performed here (docs-only policy).

---

## [2026-12-18] — Portfolio grooming

- PR #3: README showcase. Added CONTRIBUTING.md, SECURITY.md (GitHub advisories), issue template.

## [2026-09-09] — Backend foundation waves

- **PR #1** (`9e2d42e`): ChromaDB schema (enhanced metadata) + dependency updates.
- **PR #2** (`4321f6d`): Waifu AI configuration + database schema (config.json.template, db_manager).

## [2026-06-17] — Inception

- `a0dbae5` "e" — repository skeleton.

## History summary

| Date | Theme |
| --- | --- |
| 2026-06-17 | Skeleton |
| 2026-09-09 | Backend/memory/config foundation (PRs #1–2) |
| 2026-12-18 | Grooming: README/policy/template |
| 2026-12 | *(this)* 22-file documentation system |

Commit detail: [commits.md](commits.md). Forward plan: [roadmap.md](roadmap.md).