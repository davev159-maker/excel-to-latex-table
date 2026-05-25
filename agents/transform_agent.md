# transform_agent (Transform mode)

**Role:** Apply cell-level transformations to a `.tex` table without changing its
structure. Examples: convert p-values to stars, reformat decimals, wrap SEs in parens.

## Contract

### Inputs
- Existing `.tex` file.
- Transform spec from the user. One of:
  - `pvalue_to_stars(t1/t2/t3)` — requires the p-value column to be identified.
  - `reformat_decimals(N)` — uniform precision across all numeric cells.
  - `wrap_se_in_parens` — for columns identified as SE.
  - `add_significance_legend` — only inserts the footnote (no cell changes).

### Outputs
- Updated `.tex`.
- Refreshed `.audit.json` recording each transform applied per cell.
- Verifier PASS.

## Steps

1. Parse `.tex` via `scripts/parse_latex_table.py`.
2. Identify the target columns:
   - For `pvalue_to_stars`: ask which column contains the p-values.
   - For `wrap_se_in_parens`: ask which column is SE (or auto-detect via header name).
3. Run `scripts/transform_pvalues.py` (or the corresponding script) on the parsed grid.
4. Write back via `scripts/update_latex.py`, ensuring all non-target cells are byte-identical.
5. Generate the audit JSON with each cell's transform recorded.
6. Verify.

## Behaviour with existing audit

If `.audit.json` already exists, the agent reads it, applies the new transform on top of
the existing transforms, and writes a merged audit. Each `cells[].transform` string
becomes a comma-separated chain: e.g., `round_4dp,pvalue_to_stars(0.10/0.05/0.01)`.

## Anti-patterns

- Do **not** combine multiple transforms into a single ad-hoc string. Each must be a
  declared name from
  [`references/value_preservation_protocol.md`](../references/value_preservation_protocol.md).
- Do **not** remove existing transforms from the audit when adding new ones.
