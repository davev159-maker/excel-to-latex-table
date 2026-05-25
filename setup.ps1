# setup.ps1 — installs Python dependencies for the excel-to-latex-table skill.
#
# Usage (from the skill directory):
#     .\setup.ps1
#
# To install the pre-commit hook into a specific git repo, run:
#     python .\scripts\install_precommit.py --repo <path-to-repo>

$ErrorActionPreference = "Stop"
$ScriptDir = $PSScriptRoot

Write-Output "Installing Python dependencies for excel-to-latex-table..."
python -m pip install --upgrade pip
python -m pip install -r (Join-Path $ScriptDir "requirements.txt")

Write-Output ""
Write-Output "Running test suite..."
python (Join-Path $ScriptDir "tests\run_tests.py")

Write-Output ""
Write-Output "Setup complete."
Write-Output "Optional: install the git pre-commit hook in a target repo with:"
Write-Output "  python $($ScriptDir)\scripts\install_precommit.py --repo <path-to-repo>"
