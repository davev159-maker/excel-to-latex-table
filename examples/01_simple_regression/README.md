# Example 01: Simple regression table

Convert a CSV of coefficients + standard errors + p-values into a publication-ready
booktabs regression table.

## Files

- `input.csv` — source data (4 coefficient rows + Observations + R^2)
- `output.tex` — the generated table (run the command below to (re-)create it)
- `output.audit.json` — the audit sidecar

## Run

```powershell
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\generate_latex.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\input.csv `
  --out C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.tex `
  --type regression

python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.tex
```

The verifier must print `VERIFY: PASS`.
