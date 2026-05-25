# Installing the pre-commit hook

The hook in this folder enforces the IRON RULE at commit time: it runs
`scripts/verify_roundtrip.py` against every staged `.tex` file that has a sibling
`.audit.json`, and blocks the commit on failure.

## Install

```bash
# macOS / Linux:
python ~/.claude/skills/excel-to-latex-table/scripts/install_precommit.py --repo /path/to/your/repo

# Windows PowerShell:
python "$env:USERPROFILE\.claude\skills\excel-to-latex-table\scripts\install_precommit.py" --repo C:\path\to\your\repo
```

This copies `pre_commit_verify.sh` to `.git/hooks/pre-commit` in the target repo, and
also drops `pre_commit_verify.ps1` next to it.

## Manual install

If you prefer not to use the installer:

```bash
# macOS / Linux:
cp ~/.claude/skills/excel-to-latex-table/hooks/pre_commit_verify.sh \
   /path/to/repo/.git/hooks/pre-commit
chmod +x /path/to/repo/.git/hooks/pre-commit

# Windows PowerShell:
Copy-Item "$env:USERPROFILE\.claude\skills\excel-to-latex-table\hooks\pre_commit_verify.sh" `
  "C:\path\to\repo\.git\hooks\pre-commit"
```

## How to test it

After installing, in the target repo:

```bash
# Create a tracked .tex with its audit sidecar (use generate_latex.py).
git add my_table.tex my_table.audit.json
git commit -m "add table"
# -> hook runs, prints "Verifying my_table.tex ...", commit succeeds if VERIFY: PASS.

# Corrupt a value in my_table.tex (e.g., change 0.1234 to 0.9999), then:
git add my_table.tex
git commit -m "broken"
# -> hook runs, prints VERIFY: FAIL with the cell-level report, commit BLOCKED.
```

## Bypass (discouraged)

```
git commit --no-verify
```

Only use this in an emergency (e.g., committing the hook itself for the first time, or
during a known-bad migration). The whole point of the IRON RULE is that values cannot
change silently — bypassing the hook negates that guarantee.

## Uninstall

```bash
rm /path/to/repo/.git/hooks/pre-commit
rm /path/to/repo/.git/hooks/pre-commit.ps1  # Windows only
```
