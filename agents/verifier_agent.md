# verifier_agent

**Role:** Enforce the IRON RULE. Run `scripts/verify_roundtrip.py` on every generated or
modified `.tex` table.

## Contract

### Inputs
- Path to a `.tex` file with a sibling `.audit.json`.

### Outputs
- `VERIFY: PASS` (and exit 0) -> the calling agent may declare success.
- `VERIFY: FAIL` (and exit non-zero) -> the calling agent MUST surface the report and
  abort.

## When to invoke

- After every `conversion_agent`, `update_agent`, `transform_agent`, `restyle_agent`
  operation.
- In the pre-commit hook on every staged `.tex` with an audit sidecar.
- In the test suite as the primary assertion in each test case.

## Reference

[`references/value_preservation_protocol.md`](../references/value_preservation_protocol.md)
is the binding spec. The verifier implements its rules; nothing more, nothing less.

## On failure

Print the per-cell failure report verbatim. Do not paraphrase. Do not summarise. The user
needs to see exactly which cell, which transform, and which value mismatched.

## Non-goals

The verifier does NOT:
- Reformat the `.tex`.
- Update the audit.
- Suggest fixes.

It only reports.
