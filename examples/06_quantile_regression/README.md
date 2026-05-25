# Example 06: Quantile regression (multi-spec layout)

This example sketches the layout for a quantile regression table — relevant to the user's
electricity-market workflow (`QR and OLS*.R` in `clanek/`). In v1.0 the generator emits
the regression layout (single coef column). For the multi-quantile layout (q10 / q25 /
q50 / q75 / q90 as separate columns), use the convention in
[`references/quantile_regression_conventions.md`](../../references/quantile_regression_conventions.md).

## Suggested workflow

1. Export quantile regression coefficients from R into a single CSV with one row per
   variable and one column per quantile (plus parallel SE and p-value columns).
2. For now, convert each quantile column to its own Convert-mode table, then stitch the
   columns together by hand. A native multi-quantile renderer is on the roadmap.

## Roadmap

- `_render_quantile_regression` is the next addition. It would consume a CSV with columns
  like `variable,coef_q10,se_q10,p_q10,coef_q25,se_q25,p_q25,...` and emit one column per
  quantile with SE-in-parens continuation rows.
