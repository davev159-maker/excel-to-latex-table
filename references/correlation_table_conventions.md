# Correlation Table Conventions

## Default layout

- **Lower-triangular**: the upper triangle is empty (white space), no redundant duplication.
- **Diagonal**: `1.00` (or `1.000`, matching the off-diagonal precision).
- **Significance stars**: appended to each correlation, same thresholds as regression
  (`*` p<0.10, `**` p<0.05, `***` p<0.01). Stars are derived from the p-value of the
  correlation, **not** from the magnitude.
- **Variable names**: row labels are full names; columns are numbered `(1)`, `(2)`, ... and
  a legend row at the bottom maps `(N) = var_name`.
- **Sign**: standard mathematical sign; positive values do not get a `+`.
- **Precision**: 2 decimal places for screen readability, 3 for higher-quality outputs.
  Default: **3 decimal places**.

## LaTeX template (skeleton)

```latex
\begin{table}[t]
\caption{Pairwise Pearson correlations}
\label{tab:corr}
\centering
\begin{tabular}{lrrrrr}
\toprule
                & (1)       & (2)       & (3)       & (4)       & (5) \\
\midrule
(1) v1\_c       & 1.000     &           &           &           &     \\
(2) gen\_wind   & -0.234*** & 1.000     &           &           &     \\
(3) gen\_solar  &  0.117**  & -0.045    & 1.000     &           &     \\
(4) temperature & -0.567*** &  0.089*   & 0.456***  & 1.000     &     \\
(5) cloudiness  &  0.122**  & -0.034    & -0.789*** & -0.211*** & 1.000 \\
\bottomrule
\end{tabular}
\begin{flushleft}\footnotesize
\textit{Note:} Pearson correlations. \sym{*} $p<0.10$, \sym{**} $p<0.05$, \sym{***} $p<0.01$.
\end{flushleft}
\end{table}
```

## Variants

- **Spearman / Kendall**: identical layout, only the caption changes.
- **Upper triangular**: rare; only use if the user explicitly requests it.
- **Full square (both triangles)**: only if the matrix is asymmetric (e.g., Granger
  causality p-values, not correlations).

## Source-data assumption

The classifier accepts both:

1. A symmetric matrix CSV (variable names as both row and column headers).
2. A long-form CSV with columns `var1`, `var2`, `correlation`, optional `pvalue`.

For (2), the generator pivots into matrix form before rendering. The audit cells still
reference each `(row_label, col_label)` pair from the matrix view.

## p-value source for stars

If the input matrix has correlations only (no p-values), the skill asks:

```
This correlation matrix has no p-values. How should significance stars be derived?
- I have a separate p-value matrix — point me to it
- Compute from n + correlation (requires N observations per pair)
- Do not include significance stars
```

Never invent stars.
