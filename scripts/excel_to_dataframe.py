"""Load an Excel or CSV file into a normalised (headers, rows) tuple.

Mostly a thin wrapper around `generate_latex.load_dataframe` so that the intake_agent has
a dedicated entry point with consistent error handling.

Usage:
    python excel_to_dataframe.py INPUT.csv
    python excel_to_dataframe.py INPUT.xlsx --sheet Sheet1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_latex import load_dataframe  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--sheet", default=None,
                    help="For Excel files: which sheet to read (default: first)")
    args = ap.parse_args()
    headers, rows = load_dataframe(args.input)
    print(json.dumps({"headers": headers, "rows": rows}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
