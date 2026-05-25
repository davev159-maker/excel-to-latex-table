"""Classify a tabular input as regression / correlation / summary_stats / generic.

Thin CLI wrapper around `generate_latex.infer_table_type`. Useful for the agent flow
when asked to inspect a file before deciding the mode.

Usage:
    python classify_table.py INPUT.csv
    -> prints a single line "table_type confidence" (e.g., "regression 0.90").
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_latex import infer_table_type, load_dataframe  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    args = ap.parse_args()
    headers, rows = load_dataframe(args.input)
    table_type, confidence = infer_table_type(headers, rows)
    print(f"{table_type} {confidence:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
