"""Install the value-preservation pre-commit hook into a target git repository.

The hook runs `verify_roundtrip.py` against every staged `.tex` file that has a sibling
`.audit.json`. Verification failure blocks the commit. See hooks/install_hooks.md.

Usage:
    python install_precommit.py --repo path/to/repo
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
SKILL_ROOT = _HERE.parent
HOOK_PS1_SRC = SKILL_ROOT / "hooks" / "pre_commit_verify.ps1"
HOOK_SH_SRC = SKILL_ROOT / "hooks" / "pre_commit_verify.sh"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to the git repository root")
    ap.add_argument("--force", action="store_true",
                    help="Overwrite an existing pre-commit hook")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    git_dir = repo / ".git"
    if not git_dir.exists() or not git_dir.is_dir():
        print(f"ERROR: {repo} does not look like a git repo (no .git dir)", file=sys.stderr)
        return 2

    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(exist_ok=True)
    target = hooks_dir / "pre-commit"

    if target.exists() and not args.force:
        print(f"ERROR: {target} already exists. Re-run with --force to overwrite.", file=sys.stderr)
        return 3

    if not HOOK_SH_SRC.exists():
        print(f"ERROR: hook source missing: {HOOK_SH_SRC}", file=sys.stderr)
        return 2

    # Copy the POSIX hook as `pre-commit`; this is what git invokes on any platform that
    # has bash available (including Windows via Git Bash).
    shutil.copy2(HOOK_SH_SRC, target)
    try:
        os.chmod(target, 0o755)
    except OSError:
        pass  # Windows filesystems may not support chmod

    # Also drop a `.ps1` copy alongside so Windows users can call it manually if needed.
    ps_target = hooks_dir / "pre-commit.ps1"
    if HOOK_PS1_SRC.exists():
        shutil.copy2(HOOK_PS1_SRC, ps_target)

    print(f"Installed pre-commit hook at {target}")
    print(f"Also wrote {ps_target} for manual Windows invocation")
    print("The hook will run scripts/verify_roundtrip.py on every staged .tex with an audit sidecar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
