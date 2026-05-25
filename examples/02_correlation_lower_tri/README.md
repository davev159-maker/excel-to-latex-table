# Example 02: Lower-triangular correlation table

Convert a 5x5 correlation matrix into a publication-style lower-triangular booktabs table.

## Files

- `input.csv` — the correlation matrix in CSV form. The first column is the variable
  name; the remaining columns hold the upper triangle as empty cells (left blank).
- `output.tex` — generated table.
- `output.audit.json` — sidecar.

## Run

```powershell
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\generate_latex.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\02_correlation_lower_tri\input.csv `
  --out C:\Users\443945\.claude\skills\excel-to-latex-table\examples\02_correlation_lower_tri\output.tex `
  --type correlation

python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\02_correlation_lower_tri\output.tex
```

## Note on significance stars

This example's input has correlations only — no p-values. The generated table therefore
omits significance stars. To add stars, you need a parallel p-value matrix (or the N for
each pairwise correlation so the skill can compute them). Ask via Transform mode.
