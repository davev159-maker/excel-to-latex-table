# Example 03: Update an existing table with new data

Refresh the numbers in `output.tex` from `input_updated.csv`. The .tex file's caption,
label, footnote, and structure are preserved byte-for-byte; only the coefficient and SE
tokens change.

## Files

- `input_initial.csv` — the data that created the table the first time (kept for reference).
- `input_updated.csv` — the new data.
- `output.tex` — the table; pre-populated from the initial CSV via Convert mode.
- `output.audit.json` — sidecar audit (auto-rewritten by Update mode).

## Re-run

```powershell
# 1) Reset the .tex to its Convert-mode initial state (overwrite from example 01).
Copy-Item C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.tex `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\03_update_existing\output.tex
Copy-Item C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.audit.json `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\03_update_existing\output.audit.json

# 2) Run Update.
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\update_latex.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\03_update_existing\output.tex `
  --data C:\Users\443945\.claude\skills\excel-to-latex-table\examples\03_update_existing\input_updated.csv

# 3) Verify.
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\03_update_existing\output.tex
```

You should see `Updated ...` then `VERIFY: PASS`.
