# Example 05: Mismatched headers in Update mode

Demonstrates how Update mode behaves when the new CSV does not perfectly line up with the
existing .tex table. The skill never guesses silently — it logs warnings on stderr and
the calling agent is expected to surface the options to the user via `AskUserQuestion`.

## Scenario

The existing .tex has rows: `temperature_l1`, `gen_wind`, `gen_solar`, `cloudiness`,
`Observations`, `R^2`.

The new CSV has only `temperature_l1` and `totally_new_var` (an unknown row).

## Run

```powershell
# Start from a fresh copy of the regression example.
Copy-Item C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.tex `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\output.tex
Copy-Item C:\Users\443945\.claude\skills\excel-to-latex-table\examples\01_simple_regression\output.audit.json `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\output.audit.json

# Create a sparse data CSV with one match and one extra row.
@'
variable,coef,se,pvalue
temperature_l1,0.20000,0.05000,0.001
totally_new_var,0.10000,0.02000,0.05
'@ | Out-File -Encoding utf8 `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\input.csv

# Update (non-strict). The script logs:
#   WARN: .tex row 'gen_wind' not refreshed (no matching data)
#   WARN: .tex row 'gen_solar' not refreshed (no matching data)
#   WARN: .tex row 'cloudiness' not refreshed (no matching data)
#   WARN: data row 'totallynewvar' not in .tex (not extended)
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\update_latex.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\output.tex `
  --data C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\input.csv

# Verify still passes — unchanged rows kept their previous audit entries.
python C:\Users\443945\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py `
  C:\Users\443945\.claude\skills\excel-to-latex-table\examples\05_mismatched_headers\output.tex
```

## Agent behaviour

When the `update_agent` runs this scenario via the skill, the warnings become structured
questions:

- For each `.tex` row with no new data: "Keep existing / blank out / remove?"
- For each new-data row not in .tex: "Extend / skip / rename to match an existing row?"

In strict mode (`--strict`), any mismatch aborts the operation. Use strict mode when the
two files MUST be aligned and you want a hard error rather than partial updates.
