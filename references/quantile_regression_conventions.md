# Quantile Regression Table Conventions

Tied to the user's existing R workflow (`QR and OLS*.R` in `clanek/`). Quantile regression
tables are a variant of multi-spec regression where each column represents one quantile.

## Default layout

```latex
\begin{table}[t]
\caption{Quantile regression of $v_1^c$ on weather and demand controls}
\label{tab:qr_v1c}
\centering
\begin{tabular}{lrrrrr}
\toprule
                  & q10       & q25       & q50       & q75       & q90      \\
\midrule
temperature\_l1   &  0.0567*  &  0.0987** &  0.1235***&  0.1456***&  0.1689***\\
                  & (0.0301)  & (0.0423)  & (0.0457)  & (0.0512)  & (0.0589) \\
gen\_wind         & -0.0089   & -0.0102*  & -0.0124** & -0.0145** & -0.0167**\\
                  & (0.0067)  & (0.0061)  & (0.0058)  & (0.0064)  & (0.0072) \\
gen\_solar        &  0.0234   &  0.0312** &  0.0398***&  0.0456***&  0.0501***\\
                  & (0.0156)  & (0.0142)  & (0.0134)  & (0.0148)  & (0.0167) \\
\midrule
Observations      & 8{,}760   & 8{,}760   & 8{,}760   & 8{,}760   & 8{,}760  \\
Pseudo $R^2$      & 0.187     & 0.245     & 0.312     & 0.298     & 0.267    \\
\bottomrule
\end{tabular}
\begin{flushleft}\footnotesize
\textit{Note:} Quantile regression coefficients with bootstrapped standard errors in
parentheses. \sym{*} $p<0.10$, \sym{**} $p<0.05$, \sym{***} $p<0.01$.
\end{flushleft}
\end{table}
```

## Differences from OLS regression tables

- **Pseudo R²** (Koenker–Machado) instead of R². Use the label `Pseudo $R^2$` or `R^2`
  with a footnote.
- **Bootstrapped SEs** are common. State the bootstrap details in the footnote (number of
  replications, type).
- **Quantile labels**: any of `q10`, `Q10`, `0.10`, `\tau=0.10`. Match the user's input.

## Compact vs full reporting

For 5+ quantiles, compact mode shows only the median plus min/max quantiles for skewness.
Default is to show all quantiles present in the input.

## Coefficient plot alternative

Quantile regressions are often visualised with a coefficient-by-quantile plot. This skill
does not produce plots — refer the user to `latex-document-skill-main`'s
`generate_chart.py` if they want one.
