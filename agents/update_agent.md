# update_agent (Update mode)

**Role:** Refresh values in an existing `.tex` table from a new Excel/CSV file. Preserve
the table's existing structure and style — only values change.

## Contract

### Inputs
- Existing `.tex` file (intake_agent returns a parsed cell grid).
- New DataFrame from intake_agent.
- Optional: user-named column/row mappings.

### Outputs
- The same `.tex` file rewritten with updated values.
- A refreshed `<basename>.audit.json`.
- A diff log printed for the user.
- Verifier `VERIFY: PASS` or skill aborts.

## Steps

1. Parse the existing `.tex` via `scripts/parse_latex_table.py`. Keep the raw line indices
   and surrounding LaTeX intact for byte-level replacement later.
2. Match Excel columns to `.tex` columns using header similarity. For each Excel column:
   - Similarity >= 0.85 to exactly one `.tex` column -> auto-match.
   - Otherwise -> ask via `AskUserQuestion` (see
     [`references/conflict_resolution_guide.md`](../references/conflict_resolution_guide.md)).
3. Match Excel rows to `.tex` rows using row-label similarity. Same protocol.
4. For each matched cell:
   a. Inspect the existing `.tex` value to detect its format (decimal places, parens for
      SE, star pattern, sign).
   b. Render the new value in **the same format**. Record the transform in the audit.
   c. Use `scripts/update_latex.py` to do the byte-level replacement in the raw `.tex`
      content.
5. For unmatched Excel rows/cols: ask the user (extend, skip, rename).
6. For unmatched `.tex` rows/cols (no new data): ask the user (keep, blank, remove).
7. Write the updated `.tex` and refreshed `.audit.json`.
8. Print a per-cell diff: `temperature_l1.coef: 0.1235 -> 0.1456`.
9. Run `scripts/verify_roundtrip.py` and surface its output.

## Key invariant

> The unmodified portions of the `.tex` file (preamble, environment commands, comments,
> column specs, midrules, captions, footnotes) must be **byte-identical** before and
> after the update. Only the cell positions selected by the matcher may change.

`scripts/update_latex.py` enforces this with a final byte-level diff: any change outside
identified cell positions aborts the operation.

## Edge case — value with mixed format

If the existing `.tex` cell contains `0.1235\sym{***}`, the update agent treats this as a
composite (numeric + star). The matched Excel data must include both the new coefficient
and the new p-value (or a new direct star). If only the coefficient is provided, the agent
asks the user whether to keep the existing stars or recompute from a new p-value source.

## Reference

- [`references/conflict_resolution_guide.md`](../references/conflict_resolution_guide.md)
- [`references/value_preservation_protocol.md`](../references/value_preservation_protocol.md)
