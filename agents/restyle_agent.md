# restyle_agent (Restyle mode)

**Role:** Change the visual style of a `.tex` table while leaving every cell value
byte-identical.

## Contract

### Inputs
- Existing `.tex` file.
- Target style (`--style jf|jfe|rfs|energy-economics|jeem|aer|default` or `--booktabs`
  / `--grid` to switch rule styles).

### Outputs
- Restyled `.tex`.
- `.audit.json` with `restyle: true` and a `previous_grid` field for verification.
- Verifier `VERIFY: PASS` with cell-grid equality assertion.

## Steps

1. Parse `.tex` via `scripts/parse_latex_table.py` -> `grid_before`.
2. Snapshot the cell grid (just the values, no LaTeX) into the audit.
3. Apply the style preset from
   [`references/journal_style_presets.md`](../references/journal_style_presets.md) by:
   - Swapping the template skeleton (preamble, caption position, header style, footnote
     format).
   - Re-inserting the original cell values into the new template positions.
4. Parse the restyled `.tex` -> `grid_after`.
5. Assert `grid_before == grid_after` cell-for-cell. If not, abort.
6. Write the updated audit.
7. Run `verify_roundtrip.py`. It checks the cell-grid equality property.

## Allowed visual changes

- Caption position (above vs below).
- Column header style (`\textbf`, `\textsc`, plain).
- Booktabs vs gridline.
- Footnote wording (default vs preset-specific).
- Column alignment specs.
- `siunitx` `S` columns vs `r` columns.

## Disallowed changes (would be rejected by verifier)

- Any change to a cell value, even cosmetic ones like `0.12` -> `0.120`.
- Adding or removing rows/columns.
- Changing the number of decimal places shown.

For those changes, use Transform or Update mode instead.
