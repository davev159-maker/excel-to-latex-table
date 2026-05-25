# Changelog

## 1.1.2 — 2026-05-23

- `scripts/parse_latex_table.py` now strips trailing `\midrule` / `\cmidrule` /
  `\toprule` / `\bottomrule` decorations that appear on the same line as the row
  terminator (e.g., `... & 0.066 & \\ \midrule`). Backported from a real-world joint
  VaR/ES comparison.

## 1.1.1 — 2026-05-23

- `scripts/compare_tables.py` now uses round-half-away-from-zero (the spreadsheet/R/journal
  convention) instead of Python's banker's rounding, eliminating false positives on
  tie-cases like `0.015 → 0.02`. Backported after running the first real-world comparison.
- New test `test_compare_uses_round_half_away_from_zero` locks in the convention.

## 1.1.0 — 2026-05-23

- Added **Compare** mode: read-only comparison of an existing `.tex` against an Excel/CSV
  source. Works on tables that the skill did not generate (no `.audit.json` needed).
- New script: `scripts/compare_tables.py` with `--tolerance auto|exact|N_dp`.
- New agent: `agents/compare_agent.md`. New reference: `references/comparison_protocol.md`.
- 6 new tests in `tests/test_compare.py` covering matching, mismatching, correlation
  row-prefix handling, tolerance modes, and extra-row reporting.

## 1.0.0 — 2026-05-22

Initial release.

- Four modes: Convert, Update, Transform, Restyle.
- Mandatory `<table>.audit.json` sidecar for every generated/edited `.tex`.
- `scripts/verify_roundtrip.py` enforces the IRON RULE of 100% value preservation.
- `hooks/pre_commit_verify.ps1` + `hooks/pre_commit_verify.sh` for git integration.
- Templates and conventions for regression, correlation, summary stats, and quantile
  regression tables in JF / JFE / RFS / Energy Economics / JEEM / AER style.
- Test suite includes adversarial fixtures: mutated digits, swapped rows, removed stars,
  silent precision changes — all must be caught by the verifier.
