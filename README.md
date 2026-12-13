# DP-RESEARCH-02 — Public Sanitized Evidence

This repository is a **public, sanitized evidence drop** for external main-brain review of the DP-RESEARCH-02 preparation phase.

## Status

- `WAITING_FOR_NEW_COHORT`
- T0 (UTC): `2026-12-13T07:03:07Z`
- T1 (UTC): `2026-12-14T07:03:07Z`
- Fixed window: 24 hours, `[T0, T1)`
- New prospective cohort: **0 decisions**
- Local offline ledger: 571 rows, unchanged DP-LIVE-10C prefix
- DP-RESEARCH-01 rows 532–571: `EXPLORATORY / NOT OUT-OF-SAMPLE`

The empty CSV is a schema/header artifact only. It is **not** a completed 40-decision cohort, and no chart is published because no prospective result exists.

## Raw Links

- README: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/README.md`
- Phase report: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-REPORT.md`
- Pre-registration: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-PREREGISTRATION.md`
- Pre-registration seal: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-PREREGISTRATION.json`
- Live readiness: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-LIVE-READINESS.md`
- Decision table (header only): `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-decisions.csv`
- Machine summary: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-summary.json`
- Data dictionary: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-data-dictionary.md`
- Manifest: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/docs/DP-RESEARCH-02-MANIFEST.json`
- Analysis tool: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/tools/research-02/research02.py`
- Deterministic tests: `https://raw.githubusercontent.com/linx2568/dp-research-02-evidence/main/tools/research-02/test_research02.py`

## Integrity

- Pre-registration SHA256: `85B101CE2240358168165A0434576CFA9701475E1275550CF9744A3A7AD86FA2`
- Source ledger SHA256: `275ADE9727336A6F9235E00C45AAFF263764095B3E7C71F7719C9631F4F9B344`
- `docs/DP-RESEARCH-02-MANIFEST.json` contains per-artifact bytes and SHA256.
- The public copy of the manifest only adds `public_repo`, `raw_base` and `public_paths`; research artifacts are byte-identical to the local set.

## Sanitization

No production SSH address, hostname, credential, session key, trading key, user-home path or private repository content is included. Source labels use `%TEMP%` placeholders.

## Isolation

- No SSH to production VPS.
- No read/write of production Shadow files.
- No `dp-shadow` restart or redeploy.
- No `dp-live` start.
- No Kill Switch change.
- No trading credentials loaded.
- No real orders.
- Main project repository remains uncommitted and unpushed.
