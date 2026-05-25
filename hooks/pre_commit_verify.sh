#!/usr/bin/env bash
# Pre-commit hook: run scripts/verify_roundtrip.py on every staged .tex file that has a
# sibling .audit.json. If any verification fails, block the commit.
#
# Install via:  python scripts/install_precommit.py --repo <path-to-repo>
# Bypass once:  git commit --no-verify   (discouraged; see hooks/install_hooks.md)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# When installed into .git/hooks, this script needs to locate the skill's scripts/
# directory. Try common locations.
candidates=(
  "$HOME/.claude/skills/excel-to-latex-table/scripts/verify_roundtrip.py"
  "/c/Users/$USER/.claude/skills/excel-to-latex-table/scripts/verify_roundtrip.py"
  "$SCRIPT_DIR/../../../scripts/verify_roundtrip.py"
)
VERIFY=""
for c in "${candidates[@]}"; do
  if [[ -f "$c" ]]; then
    VERIFY="$c"
    break
  fi
done
if [[ -z "$VERIFY" ]]; then
  echo "ERROR: verify_roundtrip.py not found. Looked at:" >&2
  printf '  %s\n' "${candidates[@]}" >&2
  exit 2
fi

# Find staged .tex files
mapfile -t STAGED_TEX < <(git diff --cached --name-only --diff-filter=ACM | grep -E '\.tex$' || true)
if [[ ${#STAGED_TEX[@]} -eq 0 ]]; then
  exit 0
fi

FAILED=0
for tex in "${STAGED_TEX[@]}"; do
  audit="${tex%.tex}.audit.json"
  if [[ ! -f "$audit" ]]; then
    # No sidecar -> not managed by this skill, skip silently
    continue
  fi
  echo "Verifying $tex against $audit"
  if ! python "$VERIFY" "$tex"; then
    FAILED=1
  fi
done

if [[ $FAILED -ne 0 ]]; then
  echo "" >&2
  echo "Commit blocked: one or more .tex tables failed round-trip verification." >&2
  echo "See output above for per-cell mismatches. Fix the data or regenerate the table." >&2
  exit 1
fi
exit 0
