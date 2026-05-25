# Table Type Detection

`scripts/classify_table.py` returns a `(table_type, confidence)` tuple from a normalised
DataFrame using the following heuristics.

## Recognised types

| Type | Identifier | Typical shape |
|---|---|---|
| Regression coefficients | `regression` | Variable name + Coef + SE/t-stat + p-value columns |
| Multi-spec regression | `multi_spec_regression` | Same as above but with 2+ Coef columns labelled by spec |
| Quantile regression | `quantile_regression` | Coef columns labelled `q10`/`q25`/`q50`/`q75`/`q90` or similar |
| Correlation matrix | `correlation` | Square or lower-triangular numeric matrix with `[-1, 1]` values; diagonal = 1 |
| Summary statistics | `summary_stats` | Variable + (Mean / Median / SD / Min / Max / N / Obs) columns |
| Generic | `generic` | Anything else |

## Heuristic rules (in order of precedence)

```
1. Symmetric numeric matrix with values in [-1, 1] and diagonal == 1
     -> correlation                                 confidence 0.95
2. Lower-triangular numeric matrix with values in [-1, 1]
     -> correlation                                 confidence 0.90
3. Column headers match regex /^q\d{1,2}$/i for >=3 columns
     -> quantile_regression                         confidence 0.90
4. Column headers contain {"mean", "sd"|"std", "min", "max"} (case-insensitive)
     -> summary_stats                               confidence 0.90
5. Column headers contain {"coef"|"estimate"|"beta"} AND {"se"|"std.err"|"t"|"p"|"pval"}
     -> If only one coef col -> regression           confidence 0.85
     -> If 2+ coef cols       -> multi_spec_regression confidence 0.85
6. Otherwise
     -> generic                                     confidence 0.50
```

## When confidence < 0.80

The skill MUST ask the user via `AskUserQuestion` which type to use, presenting the top-2
candidates as options. Never default silently in low-confidence cases.

## Edge cases

- **R-style output with `(Intercept)` row**: still regression. The intercept is just another
  coefficient row.
- **Star-only column without numeric p-values**: regression, but the verifier needs the
  source p-values in a separate file or column to validate the stars.
- **Mixed positive/negative correlations with diagonal != 1**: ask the user; might be a
  partial-correlation or covariance matrix.
- **Wide tables with hundreds of columns**: probably the wrong sheet. Ask before proceeding.
