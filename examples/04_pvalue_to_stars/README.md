# Example 04: P-value -> significance stars transform

Add a `stars` column to a CSV that has p-values. The output CSV can then be fed to
`generate_latex.py` to produce a regression-style table.

## Run

```powershell
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\transform_pvalues.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\input.csv `
  --p-col pvalue `
  --thresholds 0.10/0.05/0.01 `
  --out C:\Users\443945\.claude\skills\excel-to-latex-table\examples\04_pvalue_to_stars\with_stars.csv
```

The output CSV is `with_stars.csv` with the same rows plus a `stars` column appended.

## When to use Transform mode vs Convert mode

If you intend to render the table immediately, you can skip the explicit transform — the
regression renderer already derives stars from the `pvalue` column when emitting the
`.tex`. Use Transform mode for the standalone case where the user wants a CSV that has
stars in it (e.g., for hand-editing or for use by another tool).
