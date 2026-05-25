# Regression Table Conventions

Standards derived from `academic-paper-finance/references/econometric_quality_check.md`
(sections 5.1–5.7) and observed practice in JF, JFE, RFS, Energy Economics, JEEM, AER.

## Mandatory elements

1. **Three-line booktabs rules**: `\toprule`, `\midrule`, `\bottomrule`. No vertical lines.
2. **Coefficient + standard error pairs**: coefficient on row N, SE in parentheses on row N+1
   under it. Both right-aligned, same decimal precision.
3. **Significance stars** appended to the coefficient (not the SE): `0.1234***`.
   Default thresholds: `*` p<0.10, `**` p<0.05, `***` p<0.01. The legend goes in
   `\multicolumn{N}{l}{\textit{Note:} ...}` below `\bottomrule`.
4. **N (observations)** reported in every regression table.
5. **R² or Adjusted R²** reported. For panel models with fixed effects, prefer Within R².
6. **Fixed-effects rows** explicit: one row per FE type with `Yes`/`No` entries.
7. **Column alignment**: variable names left-aligned (`l`), all numeric columns right-aligned
   (`r`) or decimal-aligned with `siunitx` (`S[table-format=...]`).

## Layout — single specification

```latex
\begin{table}[t]
\caption{Regression of v1\_c on weather and demand controls}
\label{tab:reg_v1c}
\centering
\begin{tabular}{lr}
\toprule
                  & \multicolumn{1}{c}{$v_1^c$} \\
\midrule
temperature\_l1   & 0.1235\sym{***} \\
                  & (0.0457)        \\
gen\_wind         & -0.0089         \\
                  & (0.0067)        \\
\midrule
Observations      & 8{,}760         \\
$R^2$             & 0.421           \\
\bottomrule
\end{tabular}
\begin{flushleft}\footnotesize
\textit{Note:} Standard errors in parentheses. \sym{*} $p<0.10$, \sym{**} $p<0.05$, \sym{***} $p<0.01$.
\end{flushleft}
\end{table}
```

## Layout — multi-specification

Columns labelled `(1)`, `(2)`, `(3)` with the dependent variable in a header row above:

```
                  (1)        (2)        (3)
                  v1_c       v1_cd      v1_cw
temperature_l1    0.1235***  0.0987**   0.1102***
                  (0.0457)   (0.0445)   (0.0411)
...
FE: hour          Yes        Yes        Yes
FE: month         No         Yes        Yes
Observations      8,760      8,760      8,760
R^2               0.421      0.487      0.501
```

## Layout — quantile regression

Columns labelled `q10`, `q25`, `q50`, `q75`, `q90`. Otherwise identical to multi-spec.
See [`quantile_regression_conventions.md`](quantile_regression_conventions.md).

## Number formatting defaults

- Coefficients and SEs: **4 decimal places** unless the user specifies otherwise.
- p-values (when shown directly): 3 decimal places, with values below 0.001 shown as
  `<0.001`.
- Observations: thousands separator (`\,` or `{,}` in LaTeX, e.g., `8{,}760`).
- R², adjusted R², F-stat: 3 decimal places.
- Use `siunitx` `S` column for decimal alignment when columns contain mixed magnitudes.

## Star conventions across journals

| Journal | Default thresholds | Notes |
|---|---|---|
| JF | 0.10 / 0.05 / 0.01 | Standard errors in parens |
| JFE | 0.10 / 0.05 / 0.01 | t-statistics in brackets is also common |
| RFS | 0.10 / 0.05 / 0.01 | SEs in parens |
| Energy Economics | 0.10 / 0.05 / 0.01 | SEs in parens |
| JEEM | 0.10 / 0.05 / 0.01 | SEs in parens |
| AER | 0.10 / 0.05 / 0.01 | SEs in parens, AEA replication policy |

All defaults are the same; differences are mostly typographic (caption position, column
header style). See [`journal_style_presets.md`](journal_style_presets.md).
