"""Test runner. Invokes pytest on the tests/ directory with sensible defaults."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(here), "-v"],
        cwd=str(here.parent),
    )
    sys.exit(result.returncode)
