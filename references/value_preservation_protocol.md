# Value-Preservation Protocol (IRON RULE)

> This document codifies the non-negotiable constraint of the `excel-to-latex-table` skill:
> **values in the output `.tex` must equal values in the source data, modulo only declared
> rounding transformations.** Every agent in this skill is required to follow this protocol.

---

## The audit sidecar

Every generated or edited `.tex` table has a sibling file named `<basename>.audit.json`.

For `regression_q10.tex`, the sidecar is `regression_q10.audit.json` in the same directory.

### Schema (v1)

```json
{
  "schema_version": "1.0",
  "tex_file": "regression_q10.tex",
  "source": {
    "type": "csv",
    "path": "regression_q10_raw.csv",
    "sha256": "<hex digest of the source file>"
  },
  "table_type": "regression",
  "generated_at": "2026-05-22T14:32:11Z",
  "generated_by": "excel-to-latex-table v1.0.0 (Convert mode)",
  "default_transforms": {
    "numeric": "round_4dp",
    "pvalue": "pvalue_to_stars(0.10/0.05/0.01)",
    "se": "wrap_parens"
  },
  "cells": [
    {
      "row_label": "temperature_l1",
      "col_label": "coef",
      "source_value": 0.12345678,
      "transform": "round_4dp",
      "output_value": "0.1235"
    },
    {
      "row_label": "temperature_l1",
      "col_label": "se",
      "source_value": 0.04567,
      "transform": "round_4dp,wrap_parens",
      "output_value": "(0.0457)"
    },
    {
      "row_label": "temperature_l1",
      "col_label": "stars",
      "source_value": 0.0023,
      "transform": "pvalue_to_stars(0.10/0.05/0.01)",
      "output_value": "***"
    }
  ],
  "structural": {
    "n_rows": 12,
    "n_cols": 4,
    "column_order": ["variable", "coef", "se", "stars"],
    "added_rows_vs_previous": [],
    "removed_rows_vs_previous": [],
    "user_overrides": []
  }
}
```

### Required fields

- `schema_version` — always `"1.0"` for now.
- `tex_file` — relative or absolute path to the `.tex` file this audit describes.
- `source.path` — the Excel/CSV file the values came from.
- `source.sha256` — content hash, so we can detect if the source changed since.
- `table_type` — one of `regression`, `correlation`, `summary_stats`, `quantile_regression`,
  `generic`.
- `cells` — one entry per numeric cell in the table. Text-only cells (variable names,
  caption text) are excluded — they are not values.

### Declared transforms (controlled vocabulary)

The `transform` field on each cell uses a comma-separated list of named operations
applied in order. Recognised names:

| Name | Meaning | Inverse used by verifier |
|---|---|---|
| `none` | No change; output equals source as string. | identity |
| `round_{n}dp` | Round to `n` decimal places. | parse + assert original rounds the same way |
| `round_{n}sf` | Round to `n` significant figures. | parse + assert original rounds the same way |
| `wrap_parens` | Wrap rendered number in `()`. Used for SEs. | strip leading `(` and trailing `)` |
| `wrap_brackets` | Wrap in `[]`. Used for t-stats / CIs. | strip leading `[` and trailing `]` |
| `pvalue_to_stars(t1/t2/t3)` | Map `p` to `*`/`**`/`***`/`""` using thresholds `t1 > t2 > t3`. | reverse-check: stars must be consistent with source p-value |
| `scientific(n)` | Format as `m.mmme+ee` with `n` mantissa digits. | parse scientific notation |
| `percent({n}dp)` | Multiply by 100, append `%`, round to `n` dp. | strip `%`, divide by 100 |
| `signed` | Force `+` prefix on positive numbers. | strip leading `+` |

If you need a transform not listed here, add it to this controlled vocabulary in the same
PR and add a reverse-check case in `scripts/verify_roundtrip.py`. Never invent ad-hoc
transforms in audit JSON — the verifier will reject them.

---

## What the verifier does

`scripts/verify_roundtrip.py <table.tex>` does the following:

1. Loads `<table>.audit.json` from the same directory. If missing -> FAIL.
2. Re-hashes `audit.source.path`. If hash differs from `audit.source.sha256` -> WARN (source
   has changed since the table was generated; the user should regenerate).
3. Parses `<table>.tex` into a cell grid using `scripts/parse_latex_table.py`.
4. For each entry in `audit.cells`:
   a. Locates the cell at (`row_label`, `col_label`) in the parsed grid.
   b. Compares the parsed string with `output_value` — must match byte-for-byte.
   c. Reverses `transform` and compares the result with `source_value` within tolerance:
      - For `round_{n}dp` / `round_{n}sf`: reconstructed must equal source_value rounded
        the same way.
      - For `pvalue_to_stars(...)`: stars must be the value that the thresholds would
        produce from `source_value`.
      - For other transforms: see the table above.
5. If `audit.cells` covers fewer numeric cells than the parsed grid -> FAIL (audit is
   incomplete, possibly a silently inserted value).
6. If any check fails: print a per-cell report and exit non-zero.
7. If all checks pass: print `VERIFY: PASS` and exit 0.

---

## Where the protocol is enforced

1. **In every agent** — `conversion_agent`, `update_agent`, `transform_agent`, and
   `restyle_agent` MUST run `verify_roundtrip.py` before declaring success. They MUST
   surface the verifier output to the user.
2. **In the pre-commit hook** — `hooks/pre_commit_verify.ps1` re-runs the verifier on every
   staged `.tex` with a sidecar, blocking commits on failure.
3. **In the test suite** — `tests/test_verify.py` includes adversarial fixtures that mutate
   `.tex` files in subtle ways (changed digit, swapped rows, removed star, increased
   precision beyond declared rounding). All must FAIL verification.

---

## What this protocol does NOT cover

- Visual layout: column widths, font sizes, caption wording. Restyle mode is free to change
  these as long as cell values are byte-identical to the pre-restyle grid.
- Adding/removing rows or columns: covered by the conflict resolution protocol
  ([`conflict_resolution_guide.md`](conflict_resolution_guide.md)). Such changes must be
  reflected in `audit.structural.added_rows_vs_previous` etc.
- Non-numeric content: variable names, captions, footnotes. Verifier does not check these.

---

## Anti-patterns — explicit prohibitions

> **IRON RULE A:** Do not write a `.tex` table without writing its `.audit.json`.
> **IRON RULE B:** Do not edit a `.tex` value without updating the corresponding cell entry
> in `.audit.json`.
> **IRON RULE C:** Do not invent a new `transform` string. Use the controlled vocabulary
> above or extend it via a PR with a matching verifier case.
> **IRON RULE D:** Do not "fix" a verifier failure by editing `.audit.json`. The audit is
> derived from the source; if they disagree, the source wins.
> **IRON RULE E:** Do not silently widen tolerances. Default tolerance after reversing a
> declared transform is exactly zero (or machine epsilon for floats).
