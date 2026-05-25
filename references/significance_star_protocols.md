# Significance Star Protocols

## Default thresholds

```
p < 0.01   ->  ***
p < 0.05   ->  **
p < 0.10   ->  *
otherwise  ->  (empty string)
```

These are inclusive only on the upper bound — `p = 0.10` maps to `*`, `p = 0.05` maps to
`**`, `p = 0.01` maps to `***`.

## Encoding in the audit JSON

`"transform": "pvalue_to_stars(0.10/0.05/0.01)"`

Always written in descending threshold order. The reverse-check in
`scripts/verify_roundtrip.py` checks that the stars present in the output are exactly the
ones the thresholds would produce from the source p-value.

## Alternative thresholds

Some journals (rare) use `0.05 / 0.01 / 0.001`:

```
"transform": "pvalue_to_stars(0.05/0.01/0.001)"
```

This must be explicitly opted into by the user; never default. The footnote in the
generated table is automatically updated to match.

## Two-tailed vs one-tailed

This skill does not transform between two- and one-tailed p-values. If the source data
contains one-tailed p-values, the user must specify so in the data or via a flag — the
skill applies the thresholds as-given.

## Placement

Default: stars appended to the coefficient, no space:

```
0.1235***
```

If the user prefers stars in a separate column:

```
0.1235   ***
```

That is a styling choice; the audit records `"transform": "pvalue_to_stars(...)"` either
way, and the verifier accepts both placements.

## When p-values are missing

If the source data has no p-values (e.g., only coefficients and SEs), the skill can derive
them from `t = coef / se` and the degrees of freedom — **but only if the user explicitly
authorises it**. Otherwise it asks.
