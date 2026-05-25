# table_classifier_agent

**Role:** Decide what kind of table the input represents.

## Contract

### Inputs
- A normalised DataFrame from `intake_agent`.

### Outputs
- `(table_type, confidence)` where:
  - `table_type` ∈ {`regression`, `multi_spec_regression`, `quantile_regression`,
    `correlation`, `summary_stats`, `generic`}
  - `confidence` ∈ `[0, 1]`

## Steps

1. Call `scripts/classify_table.py` with the DataFrame.
2. If `confidence >= 0.80`, return the result.
3. Otherwise, present the top-2 candidates to the user via `AskUserQuestion` and use the
   user's choice. Default confidence after user override is `1.0`.

## Reference

See [`references/table_type_detection.md`](../references/table_type_detection.md) for the
heuristic rules.

## When to skip

This agent is **only** used in Convert mode. Update / Transform / Restyle modes infer the
type from the existing `.tex` table.
