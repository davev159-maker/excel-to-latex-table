# Conflict Resolution Guide

When the Excel/CSV data and the existing `.tex` (or the user's instructions) disagree, the
skill follows this protocol. **It never guesses silently.**

## Protocol by conflict type

### 1. Header rename (similar but not identical)

Excel column `Beta_1`, `.tex` column `$\beta_1$`. Run a similarity score (normalised
Levenshtein over the LaTeX-stripped form). If similarity >= 0.85, auto-match and log to
`audit.structural.user_overrides`. Otherwise, ask via `AskUserQuestion`:

```
Which .tex column corresponds to Excel column "Beta_1"?
- $\beta_1$        (similarity 0.78)
- $\beta_2$        (similarity 0.45)
- (skip — do not update this column)
```

### 2. Extra row in Excel (no matching `.tex` row)

Ask:

```
Excel has row "temperature_l3" but the .tex table does not.
- Extend the table — add this row at the bottom
- Skip — do not include in the updated table
- Rename to match an existing .tex row: temperature_l1 / temperature_l2
```

### 3. Extra row in `.tex` (no matching Excel data)

Ask:

```
The .tex row "temperature_l3" has no matching data in the new Excel.
- Keep the existing values (no change)
- Blank out the values for this row
- Remove the row from the table
```

### 4. Extra column in Excel

Ask:

```
Excel has column "p_value" but the .tex table does not. What is it?
- Use it to derive significance stars (will replace any existing star column)
- Add as a new column in the table
- Skip — do not include
```

### 5. Type mismatch

Excel cell is `"n/a"` but the column is numeric in `.tex`. **Always ask**:

```
Cell (temperature_l3, coef) has value "n/a" in Excel but is numeric in .tex.
- Render as "--"   (typographic em-dash)
- Render as blank
- Render as 0
- Keep the previous .tex value
```

### 6. Decimal precision mismatch

Excel has full precision (`0.123456789`), `.tex` uses 4 dp (`0.1235`). Default: **keep
`.tex` precision** and declare `round_4dp` in the audit. To change precision, the user
must explicitly request it; never silently widen or narrow.

### 7. Sign convention mismatch

`.tex` uses `+0.12` (signed); Excel has `0.12` (unsigned). Default: **keep `.tex`
convention** (declare `signed` transform if needed).

### 8. Multiple plausible matches

Excel column "se" and `.tex` has both `Std.Err` and `Standard Error` columns. Ask the
user; never auto-pick.

---

## Where this is implemented

`scripts/update_latex.py` and `scripts/generate_latex.py` both call out to a small
matching subroutine that returns either a definitive match or a `Conflict` object. When
the orchestrating agent receives a `Conflict`, it builds an `AskUserQuestion` payload from
the options listed above.

---

## Logging

Every resolved conflict is recorded in `audit.structural.user_overrides` as:

```json
{
  "type": "header_rename",
  "from": "Beta_1",
  "to": "$\\beta_1$",
  "similarity": 0.78,
  "resolved_by": "user_choice"
}
```

This makes the audit reproducible: a future re-run with the same inputs and the same
choices produces the same output.
