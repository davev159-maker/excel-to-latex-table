# Comparison Protocol

Compare mode checks whether an existing `.tex` table matches an Excel/CSV file. This
protocol describes how the matching, the per-cell comparison, and the report are
constructed.

## Matching

### Row matching

1. Both sides are normalised: lowercase, alphanumeric only (`temperature_l1` ->
   `templeratureL1`).
2. A `.tex` row label that begins with `(N) ` (correlation tables) is also tried after
   stripping the prefix.
3. Exact normalised equality is required. If a label has no match, it goes into the
   `unmatched_tex_rows` bucket; data rows with no `.tex` counterpart go into
   `extra_data_rows`.

When a near-miss exists (similarity >= 0.85 but not equal), the compare_agent should
surface this via `AskUserQuestion` before declaring the row unmatched.

### Column matching

For each numeric `.tex` cell:

1. If the cell is a SE continuation (`col_label` ends in `__se`) AND the data has a
   `se`-role column -> use it.
2. Otherwise, if the data has a `coef`-role column -> use it.
3. Otherwise, match by normalised column-header equality against the data's columns.
4. Otherwise, fall back to positional match (column index in the `.tex` vs index in the
   data file).

## Comparison

For each matched (row, col) pair, both values are reduced to floats and compared under
the chosen tolerance:

| Mode | Rule |
|---|---|
| `auto` (default) | Detect displayed precision `p` in the `.tex` cell (decimals after the point). Accept if `round(data, p) == round(tex, p)`. |
| `exact` | `abs(data - tex) < 1e-12`. |
| `N_dp` | `round(data, N) == round(tex, N)`. |

### Significance stars

If the `.tex` cell contains stars (`***`, `**`, `*`, or `\sym{***}`) AND the data row has
a `pvalue` column with a numeric value, the comparison also checks that the data's
p-value would produce the same stars under the default thresholds (`0.10 / 0.05 / 0.01`).

A coefficient that matches numerically but has the wrong number of stars is reported as
a mismatch.

## Report structure

```
Compared <N> numeric cells (tolerance=<mode>)
  matched:    <count>
  mismatches: <count>
  .tex rows with no data match:   <count>
  data rows not present in .tex:  <count>

Mismatches:
  [row_label, col_label] <numeric detail>  (.tex raw: '...', data source: '...')
  ...

.tex rows with no matching data row:
  - ...

Data rows not represented in .tex:
  - ...
```

The trailing line is either `COMPARE: PASS` or `COMPARE: FAIL (<n> mismatches)`.

## Notes

- Compare mode never writes to disk. It is purely a read-only audit.
- It does NOT produce an `.audit.json` — for that, use Convert or Update mode, which
  generate the audit alongside the `.tex`.
- If the user wants to fix mismatches automatically, they should switch to Update mode.
  Compare is for telling them whether there's anything to fix in the first place.
