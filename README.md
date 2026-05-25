# excel-to-latex-table

A [Claude Code](https://claude.ai/code) skill for converting Excel/CSV data into
publication-ready LaTeX tables — and for keeping those tables in sync as the underlying
data changes. Designed for econometric research tables in top economics and finance
journals (JF, JFE, RFS, Energy Economics, JEEM, AER).

**The central guarantee:** values in the output `.tex` file must match values in the
source data, modulo only *declared* rounding transformations. Every table comes with a
machine-verifiable audit sidecar (`.audit.json`) and a `verify_roundtrip.py` script that
enforces this guarantee at any time, including in a git pre-commit hook.

---

## What it does

| Mode | Input | Output |
|---|---|---|
| **Convert** | `.xlsx` or `.csv` | new `.tex` + `.audit.json` |
| **Update** | existing `.tex` + new data file | refreshed `.tex` + updated `.audit.json` |
| **Transform** | existing `.tex` | p-values → significance stars, decimal harmonisation, SE parentheses |
| **Restyle** | existing `.tex` + journal preset | restyled `.tex` (values byte-identical) |
| **Compare** | existing `.tex` + data file | per-cell PASS/FAIL report — no files written |

**Compare mode** works on *any* `.tex` table, not just ones this skill generated. Useful
for verifying a table someone else wrote against your source CSV.

---

## Table types supported

- **Regression coefficient tables** — coefficient + SE in parentheses + significance
  stars, with N and R² footer rows. Booktabs style (no vertical lines).
- **Multi-specification regression** — one column per model specification.
- **Quantile regression** — columns labelled q10 / q25 / q50 / q75 / q90.
- **Correlation matrices** — lower-triangular with significance stars.
- **Summary statistics** — Variable / Mean / SD / Min / Max / N.
- **Generic booktabs** — fallback for anything else.

---

## Installation

**Requirements:** Python 3.10+, `pandas`, `openpyxl`, `pytest`.

```bash
# Clone into your Claude Code skills directory:
git clone https://github.com/<your-username>/excel-to-latex-table \
  ~/.claude/skills/excel-to-latex-table

# Install Python dependencies:
cd ~/.claude/skills/excel-to-latex-table
pip install -r requirements.txt
```

The skill is automatically available the next time Claude Code starts.

---

## Quick start

### Convert a CSV to a new LaTeX table

```bash
python scripts/generate_latex.py results.csv \
  --out table.tex \
  --type regression \
  --caption "Regression results" \
  --label "tab:reg"

# Verify the output matches the source:
python scripts/verify_roundtrip.py table.tex
# -> VERIFY: PASS
```

### Check whether an existing LaTeX table matches its source data

```bash
python scripts/compare_tables.py table.tex --data results.csv
# -> Compared 120 numeric cells (tolerance=auto)
#    Matches: 119, Mismatches: 1
#    ...
```

### Update a table with new data

```bash
python scripts/update_latex.py table.tex --data results_v2.csv
python scripts/verify_roundtrip.py table.tex
# -> VERIFY: PASS
```

### Install the git pre-commit hook

```bash
python scripts/install_precommit.py --repo /path/to/your/repo
```

The hook blocks any commit that would silently change a `.tex` value without a matching
update to the `.audit.json` sidecar.

---

## How the value-preservation guarantee works

Every generated or updated table gets a sibling `<table>.audit.json` that records, per
numeric cell:

```json
{
  "row_label": "temperature_l1",
  "col_label": "Coef",
  "source_value": 0.12345678,
  "transform": "round_4dp,pvalue_to_stars(0.10/0.05/0.01)",
  "output_value": "0.1235***",
  "pvalue": 0.003
}
```

`scripts/verify_roundtrip.py` re-applies each declared transform *forward* from
`source_value` and checks it equals `output_value`, then checks that `output_value`
matches the parsed `.tex` content byte-for-byte.

Adversarial test cases in the test suite confirm the verifier catches:
- A changed digit (`0.1235` → `0.9999`)
- A removed significance star
- A swapped SE value
- A silently inserted numeric cell with no audit entry
- A missing `.audit.json`

---

## Journal style presets

```bash
# Apply a named preset to a new table:
python scripts/generate_latex.py data.csv --out table.tex --style jf

# Available: jf, jfe, rfs, energy-economics, jeem, aer, default
```

Presets control caption position, header style, footnote wording, and fixed-effects row
conventions. Values are never altered by a style change — the verifier checks this.

---

## Significance star conventions

Default thresholds (standard across all presets):

| Stars | Threshold |
|---|---|
| `*` | p < 0.10 |
| `**` | p < 0.05 |
| `***` | p < 0.01 |

Override with `--thresholds 0.05/0.01/0.001` if needed.

**Rounding note:** the Compare script uses round-half-away-from-zero (the standard used by
R and spreadsheets), not Python's default banker's rounding. This avoids false positives
when comparing against tables produced by R.

---

## Running the tests

```bash
python -m pytest tests/ -v
```

The suite includes 31 tests covering all four modes plus adversarial verification cases.

---

## Project structure

```
excel-to-latex-table/
├── scripts/            Python scripts (generate, update, compare, verify, transform, …)
├── agents/             Claude agent contracts for each mode
├── references/         Convention docs (journal styles, rounding, conflict resolution)
├── templates/          LaTeX table skeletons
├── hooks/              Git pre-commit hook (bash + PowerShell)
├── tests/              pytest suite with fixtures
├── examples/           Worked examples (regression, correlation, update, …)
├── SKILL.md            Entry point for Claude Code
├── requirements.txt
└── CHANGELOG.md
```

---

## Limitations (v1.1.2)

- Single table per invocation (no multi-table `.tex` files).
- Multi-specification and quantile-regression renderers are not yet native — each
  quantile column can be generated individually then assembled by hand.
- The `--style` journal preset flag is accepted in `generate_latex.py` but the preset
  differences are minor (caption wording); full per-journal formatting is on the roadmap.

---

## License

MIT
