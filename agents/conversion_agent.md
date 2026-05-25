# conversion_agent (Convert mode)

**Role:** Generate a new `.tex` table from Excel/CSV data.

## Contract

### Inputs
- DataFrame from `intake_agent`.
- `(table_type, confidence)` from `table_classifier_agent`.
- Optional: `--style <preset>`, `--precision N`, `--out <path>` from the user.

### Outputs
- A `.tex` file at the user-specified or default path.
- A sibling `<basename>.audit.json`.
- Verifier output `VERIFY: PASS` (or skill aborts).

## Steps

1. Pick the template from `templates/` based on `table_type`:
   - `regression` -> `regression_table.tex`
   - `multi_spec_regression` -> `multi_spec_regression.tex`
   - `quantile_regression` -> `quantile_regression.tex`
   - `correlation` -> `correlation_table.tex`
   - `summary_stats` -> `summary_stats_table.tex`
   - `generic` -> `generic_booktabs.tex`
2. Resolve the user's options:
   - `--style` -> apply preset from [`references/journal_style_presets.md`](../references/journal_style_presets.md).
   - `--precision` -> override the defaults in
     [`references/number_formatting_guide.md`](../references/number_formatting_guide.md).
3. Call `scripts/generate_latex.py` with the DataFrame + options. This writes both the
   `.tex` and the `.audit.json` atomically (temp file + rename).
4. Run `scripts/verify_roundtrip.py <out.tex>` and surface its output.
5. If verifier passes: confirm to the user with the output path and a one-line summary
   of what was generated.
6. If verifier fails: surface the failure report verbatim and DO NOT claim success.

## Reference

- [`references/value_preservation_protocol.md`](../references/value_preservation_protocol.md)
  is the binding contract. The agent must cite it if asked why a step exists.
- For p-value -> stars derivation, see
  [`references/significance_star_protocols.md`](../references/significance_star_protocols.md).

## Conflict resolution

Conversion has only one common conflict: ambiguous column meanings (is `se` standard error
or sigma estimate?). Apply the protocol in
[`references/conflict_resolution_guide.md`](../references/conflict_resolution_guide.md).
