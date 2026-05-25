# Journal Style Presets

Named presets accessible via `--style <name>` on `scripts/generate_latex.py`. Each preset
sets caption position, header style, footnote text, and any specific overrides.

## Common across all presets

- Booktabs rules (`\toprule` / `\midrule` / `\bottomrule`).
- Star thresholds: `*` p<0.10, `**` p<0.05, `***` p<0.01.
- SEs in parentheses (default; switchable to brackets / t-stats).
- Variable names left-aligned; numeric columns right-aligned or decimal-aligned.

## Preset matrix

| Preset | Caption | Header style | Footnote | Notes |
|---|---|---|---|---|
| `jf` | `\caption{...}` above table | `\textbf{} ` column titles | `\textit{Note:} ...` | Journal of Finance |
| `jfe` | `\caption{...}` above | Plain | `\textit{Notes:} ...` | Journal of Financial Economics |
| `rfs` | `\caption{...}` above | `\textbf{}` | `\textit{Notes:} ...` | Review of Financial Studies |
| `energy-economics` | `\caption{...}` above | Plain | `\textit{Notes:} ...` | Elsevier Energy Economics |
| `jeem` | `\caption{...}` above | Plain | `\textit{Notes:} ...` | JEEM |
| `aer` | `\caption{...}` above with `Table N.` | `\textsc{}` (small caps) | `\textit{Notes:} ...`, replication note required | AER per AEA replication policy |
| `default` | `\caption{...}` above | Plain | `\textit{Note:} ...` | Generic econ-style |

## Differences worth noting

- **AER**: requires a replication statement in the footnote. The skill will inject:
  `Replication data: see online appendix.` — the user should edit it to point to their
  Zenodo/openICPSR archive.
- **JFE**: traditionally uses t-statistics in brackets `[t-stat]` rather than SEs in
  parens. Preset switches `wrap_brackets` as the default SE transform.
- **Energy Economics** (Elsevier): table caption needs to match the journal's class file's
  `\caption*` format if not using a journal template; preset emits both forms for safety.

## Adding a new preset

Edit this file and add a corresponding branch in
`scripts/generate_latex.py:apply_journal_preset(style)`. Don't add tests
unless the preset has unique behaviour worth verifying — most changes are caption-string
swaps that don't affect cell values.

## Style is orthogonal to value preservation

Restyling never changes a cell value. The verifier is run after every restyle and
guarantees pre/post cell grids are byte-identical.
