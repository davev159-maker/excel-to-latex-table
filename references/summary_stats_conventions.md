# Summary Statistics Conventions

## Default columns (in order)

`Variable | Mean | SD | Min | p25 | Median | p75 | Max | N`

A subset is acceptable. Most-common minimal subset: `Variable | Mean | SD | Min | Max | N`.

## Default layout

```latex
\begin{table}[t]
\caption{Summary statistics}
\label{tab:summary}
\centering
\begin{tabular}{lrrrrrr}
\toprule
Variable        & Mean      & SD        & Min       & Max       & N         \\
\midrule
v1\_c           &  42.567   &  18.234   &   0.000   &  198.450  & 8{,}760   \\
gen\_wind       & 1{,}234.5 &   456.7   &    23.1   & 3{,}890.2 & 8{,}760   \\
gen\_solar      &   567.8   &   234.1   &     0.0   & 2{,}345.6 & 8{,}760   \\
temperature     &    10.234 &     8.567 &   -12.450 &    32.100 & 8{,}760   \\
\bottomrule
\end{tabular}
\end{table}
```

## Formatting

- Decimal precision: **3 dp** by default. Adjust per-variable if magnitudes differ a lot
  (use `siunitx` `S[table-format=...]` columns to align by decimal point).
- Thousands separator: yes, `{,}` for LaTeX or `\,` if `siunitx` is configured for spaces.
- N reported separately for each variable (don't assume balanced panels).
- No significance stars (this isn't a hypothesis test).

## Variants

- **By group**: stack mini-tables with a sub-header per group, or use `multirow` to add a
  group column on the left.
- **Cross-sectional vs panel**: footer note on whether N is observations or
  variable-observations.
- **Winsorisation note**: if data has been winsorised, add it to the caption footnote.

## When to use this style vs regression style

A summary stats table never has SE-in-parens rows. If a "summary stats" CSV has SE columns,
the classifier is probably miscalled — ask the user.
