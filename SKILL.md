---
name: excel-to-latex-table
description: >
  Convert Excel/CSV data to LaTeX tables, update existing LaTeX tables with fresh data,
  transform p-values to significance stars, or restyle tables to match top economics journal
  conventions (JF, JFE, RFS, Energy Economics, JEEM, AER). Enforces a 100% value-preservation
  guarantee via mandatory round-trip verification and an optional git pre-commit hook.
  Five modes: convert (xlsx/csv -> new .tex), update (refresh .tex from new data),
  transform (cell-level edits like pvalue->stars), restyle (visual change, values frozen),
  compare (read-only check that an existing .tex matches a data file, no audit required).
  Triggers: convert excel to latex, csv to latex table, update latex table, refresh table
  values, pvalue to stars, regression table, correlation table, summary statistics table,
  econometric table, booktabs, top journal table style, compare latex to excel, check
  latex table values, verify table matches data.
metadata:
  version: "1.0.0"
  status: active
  primary_user: "davev159@gmail.com (econometrics / electricity markets)"
---

# excel-to-latex-table

A specialised skill for the recurring workflow of turning tabular research output into
publication-ready LaTeX tables, with a hard guarantee that no value is ever silently
changed.

---

## When to invoke

Trigger this skill when the user requests any of:

- Converting `.xlsx` or `.csv` data into a LaTeX table
- Updating an existing `.tex` table with refreshed numbers from Excel
- Transforming p-values into `*` / `**` / `***` significance stars
- Reformatting decimals, wrapping standard errors in parentheses, harmonising precision
- Restyling a LaTeX table to a named journal preset
- Asking for "a regression table", "correlation table", or "summary stats table" alongside data

If the user has an existing `.tex` file and is providing Excel/CSV data, default to **Update**
mode rather than Convert.

---

## The IRON RULE — non-negotiable

> **Values in the output `.tex` must equal values in the source data, modulo only
> *declared* rounding transformations.**

Every operation in this skill writes an `<table>.audit.json` sidecar and then runs
`scripts/verify_roundtrip.py` against it. The skill **does not return success** unless the
verifier prints `VERIFY: PASS`. See [`references/value_preservation_protocol.md`](references/value_preservation_protocol.md).

If verification fails, surface the failure report to the user verbatim. Do not "fix" by
loosening tolerances or editing the audit.

---

## Modes

| Mode | Input | Output | Driver |
|---|---|---|---|
| **Convert** | `.xlsx` or `.csv` | new `.tex` + `.audit.json` | [`agents/conversion_agent.md`](agents/conversion_agent.md) |
| **Update** | existing `.tex` + new `.xlsx`/`.csv` | updated `.tex` + refreshed `.audit.json` | [`agents/update_agent.md`](agents/update_agent.md) |
| **Transform** | existing `.tex` (+ optional data) | edited `.tex` + `.audit.json` | [`agents/transform_agent.md`](agents/transform_agent.md) |
| **Restyle** | existing `.tex` + style preset | restyled `.tex` (values frozen) | [`agents/restyle_agent.md`](agents/restyle_agent.md) |
| **Compare** | existing `.tex` + `.xlsx`/`.csv` | per-cell PASS/FAIL report (no files written) | [`agents/compare_agent.md`](agents/compare_agent.md) |

For picking a mode when intent is unclear: [`references/mode_selection_guide.md`](references/mode_selection_guide.md).

---

## Orchestration

```
1. intake_agent
     loads inputs, normalises cells, detects encoding/separators
       |
       v
2. table_classifier_agent           (only in Convert mode)
     regression | correlation | summary | quantile | generic
       |
       v
3. <mode>_agent                     (one of convert / update / transform / restyle)
     applies template + declared transforms; writes .tex + .audit.json
       |
       v
4. verifier_agent
     runs scripts/verify_roundtrip.py — MUST PASS or skill aborts
       |
       v
5. Optional: hooks/install_precommit  ties the verifier into the user's git workflow
```

Each agent file documents its own contract. Agents read the relevant `references/` docs
before acting.

---

## Conflict resolution

When the Excel data and the existing `.tex` (or the user's instructions) do not line up
cleanly, the skill **never guesses silently**. It applies the protocol in
[`references/conflict_resolution_guide.md`](references/conflict_resolution_guide.md):

- Header similarity >= 0.85 -> auto-match (logged in audit).
- Header similarity < 0.85 or multiple plausible matches -> ask via `AskUserQuestion`.
- New rows/cols in Excel without `.tex` counterpart -> ask whether to extend, skip, or rename.
- Rows/cols in `.tex` without new Excel data -> ask whether to keep, blank, or remove.
- Type mismatches (e.g., string in numeric column) -> always ask.

---

## Journal style presets

When a new table is created, the default style follows the conventions in
[`references/regression_table_conventions.md`](references/regression_table_conventions.md),
[`references/correlation_table_conventions.md`](references/correlation_table_conventions.md),
and [`references/summary_stats_conventions.md`](references/summary_stats_conventions.md).

Named presets (`--style jf`, `--style jfe`, `--style rfs`, `--style energy-economics`,
`--style jeem`, `--style aer`) are defined in
[`references/journal_style_presets.md`](references/journal_style_presets.md).

---

## Pre-commit hook (optional but recommended)

Once the user has tables under version control, install the hook:

```powershell
python ~/.claude/skills/excel-to-latex-table/scripts/install_precommit.py --repo <path-to-repo>
# Windows PowerShell:
# python "$env:USERPROFILE\.claude\skills\excel-to-latex-table\scripts\install_precommit.py" --repo <path-to-repo>
```

The hook (`hooks/pre_commit_verify.ps1`) runs `verify_roundtrip.py` against every staged
`.tex` that has a sibling `.audit.json`. A failed verification blocks the commit. See
[`hooks/install_hooks.md`](hooks/install_hooks.md).

---

## Anti-patterns — IRON RULE markers

> **IRON RULE 1:** Never edit a `.tex` value without also updating its `.audit.json`.
> **IRON RULE 2:** Never claim success without `VERIFY: PASS` from `verify_roundtrip.py`.
> **IRON RULE 3:** Never silently reconcile a structural mismatch. Always surface to the
> user via `AskUserQuestion`.
> **IRON RULE 4:** Never "fix" a verifier failure by editing the audit JSON. Fix the data.
> **IRON RULE 5:** Rounding is only allowed when declared. A declared `round_4dp` transform
> on `0.12345` permits `0.1234` or `0.1235`; it does not permit `0.13`.

---

## File layout

```
excel-to-latex-table/
├── SKILL.md                              <- you are here
├── agents/                               <- agent contracts
├── references/                           <- conventions, protocols, presets
├── templates/                            <- jinja2-style LaTeX templates
├── scripts/                              <- the actual executables
├── hooks/                                <- git pre-commit machinery
├── tests/                                <- pytest suite with adversarial fixtures
├── examples/                             <- worked examples (one per scenario)
├── requirements.txt
├── setup.ps1                             <- Windows installer
└── CHANGELOG.md
```

---

## Quick start (for the agent reading this)

When invoked, take this path:

1. Identify the mode from user intent (see `references/mode_selection_guide.md`).
2. Dispatch to the corresponding agent file in `agents/`.
3. After the mode is done, **always** run the verifier; only declare success on PASS.
4. If the user is in a git repository and no hook is installed yet, mention
   `scripts/install_precommit.py` as an optional next step (do not auto-install).
