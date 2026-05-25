# Pre-commit hook (PowerShell variant): run verify_roundtrip.py on every staged .tex
# file that has a sibling .audit.json. Block the commit on failure.
#
# Install:   python scripts/install_precommit.py --repo <path-to-repo>
# Bypass:    git commit --no-verify   (discouraged; see hooks/install_hooks.md)

$ErrorActionPreference = "Stop"

$candidates = @(
    "$env:USERPROFILE\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py",
    "C:\Users\$env:USERNAME\.claude\skills\excel-to-latex-table\scripts\verify_roundtrip.py"
)
$verify = $null
foreach ($c in $candidates) {
    if (Test-Path $c) {
        $verify = $c
        break
    }
}
if ($null -eq $verify) {
    Write-Error "verify_roundtrip.py not found. Looked at:`n$($candidates -join "`n")"
    exit 2
}

$staged = git diff --cached --name-only --diff-filter=ACM | Where-Object { $_ -like "*.tex" }
if (-not $staged) {
    exit 0
}

$failed = 0
foreach ($tex in $staged) {
    $audit = ($tex -replace '\.tex$', '.audit.json')
    if (-not (Test-Path $audit)) {
        continue
    }
    Write-Output "Verifying $tex against $audit"
    & python $verify $tex
    if ($LASTEXITCODE -ne 0) {
        $failed = 1
    }
}

if ($failed -ne 0) {
    Write-Error "Commit blocked: one or more .tex tables failed round-trip verification."
    exit 1
}
exit 0
