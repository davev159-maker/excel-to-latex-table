# Number Formatting Guide

## Default precision

| Table type | Coefficients | SEs | p-values | R²/Pseudo R² | N |
|---|---|---|---|---|---|
| regression | 4 dp | 4 dp | 3 dp | 3 dp | thousands sep |
| multi_spec_regression | 4 dp | 4 dp | 3 dp | 3 dp | thousands sep |
| quantile_regression | 4 dp | 4 dp | 3 dp | 3 dp (pseudo) | thousands sep |
| correlation | 3 dp | n/a | 3 dp | n/a | n/a |
| summary_stats | 3 dp | 3 dp | n/a | n/a | thousands sep |

The user can override per-table via `--precision N` on the command line, or per-column via
a metadata JSON.

## Thousands separator

LaTeX-safe: use `{,}` (forces math-mode-friendly comma without spacing). For numbers in
text mode, `\,` (small space) is also acceptable. The skill defaults to `{,}` inside the
`tabular` environment.

## Scientific notation

Trigger automatically for `|value| >= 1e6` or `|value| <= 1e-4` (unless the column has
fixed decimal precision). Render as `1.234\times10^{-5}` inside math mode, or as `1.234e-5`
in plain text — controlled by the `--scientific math|plain` flag.

## Decimal alignment via siunitx

For mixed-magnitude columns, the template uses `siunitx`:

```latex
\usepackage{siunitx}
\sisetup{
  detect-all,
  group-separator = {,},
  group-minimum-digits = 4,
  table-format = 3.4,
  table-number-alignment = center
}

\begin{tabular}{lS[table-format=3.4]S[table-format=3.4]}
\toprule
Variable     & {Coef} & {SE} \\
\midrule
beta_1       & 0.1235 & 0.0457 \\
beta_2       & 12.3456 & 0.4567 \\
\bottomrule
\end{tabular}
```

Note the `{...}` wrapping around column headers and any non-numeric strings (siunitx
treats unwrapped tokens as numbers and will choke on text).

## Negative numbers

Use a true minus sign (en-dash), not a hyphen. Inside `siunitx` columns this happens
automatically. Otherwise, the template uses `$-$` in math mode.

## Sign on positive numbers

Default: no `+` prefix. Add `signed` transform if the user wants explicit signs (rare,
mostly for difference-in-differences tables).

## Zero values

`0.0000` is rendered as written — never collapsed to `0` or `0.0`. The point of fixed
precision is consistency.

## Missing values

Render as `--` (em-dash). The audit records `"source_value": null, "output_value": "--"`
with `"transform": "missing_value(--)"`.
