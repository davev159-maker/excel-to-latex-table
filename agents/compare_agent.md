# compare_agent (Compare mode)

**Role:** Check whether an existing `.tex` table matches an Excel/CSV file.

Unlike the verifier, this works on *any* `.tex` — no `.audit.json` sidecar required.
Useful when:

- A collaborator delivered a paper draft and you want to confirm the regression table
  matches the underlying results CSV.
- You hand-edited a `.tex` and want to make sure no value drifted.
- You're verifying a published table against its supplementary data.

## Contract

### Inputs
- `tex_file`: path to an existing `.tex` containing a tabular environment.
- `data_file`: path to a `.csv` or `.xlsx` with the source values.
- Optional: `--tolerance auto|exact|N_dp` (default `auto`).

### Outputs
- A per-cell report (printed) listing matches, mismatches, and unmatched rows on either side.
- Exit code 0 on PASS, 1 on FAIL, 2 on setup error.

### Side effects
- None. Compare mode never writes to disk.

## Steps

1. Parse `.tex` with `scripts/parse_latex_table.py`.
2. Load the data file with `scripts/excel_to_dataframe.py`.
3. Build a row index keyed by normalised row label (lowercase, alphanumeric only).
4. Strip a `(N) ` prefix from `.tex` row labels (correlation tables use this).
5. For each numeric cell in the `.tex`:
   a. Find the matching data row.
   b. Resolve the data column by role (`coef` / `se`), then by header name, then by
      positional index as last resort.
   c. Apply the chosen tolerance.
   d. If the `.tex` cell has stars and the data has a p-value, also check that the stars
      are the ones the standard thresholds would produce.
6. Print a structured report.

## Tolerance modes

| Mode | Behaviour |
|---|---|
| `auto` | Detect the displayed decimal precision in the `.tex` cell; round the data value to that precision and compare. This is the right default — it accepts the rounding the `.tex` already shows. |
| `exact` | Bit-for-bit equality (within machine epsilon) after stripping LaTeX formatting from the `.tex`. |
| `N_dp` | Round both sides to `N` decimal places before comparing. |

## When to ask the user

- If the data file has multiple plausible columns for the same role (e.g., both `coef`
  and `estimate`): ask which to use.
- If a `.tex` row label has no obvious data match but a near-miss exists (similarity
  >= 0.85): ask before treating the cells as unmatched.
- After printing the report, if mismatches exist, ask whether the user wants to (a) run
  Update mode to push the data into the `.tex`, (b) treat the `.tex` as canonical, or
  (c) just see the report.

## Reference

- [`references/comparison_protocol.md`](../references/comparison_protocol.md)
- [`references/conflict_resolution_guide.md`](../references/conflict_resolution_guide.md)
