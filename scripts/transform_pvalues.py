"""Apply the pvalue_to_stars transform to a CSV column.

This is a small utility used by the Transform-mode agent for the specific case of "add
significance stars to a column of p-values". Given an input CSV and a column name (or
index), it writes a copy with an additional `stars` column.

Usage:
    python transform_pvalues.py INPUT.csv --p-col pvalue \\
        --thresholds 0.10/0.05/0.01 --out OUTPUT.csv

The resulting CSV can then be fed to generate_latex.py for emitting the table itself.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path


def stars_for_p(p: float, t: tuple[float, float, float]) -> str:
    t1, t2, t3 = t
    if p < t3:
        return "***"
    if p < t2:
        return "**"
    if p < t1:
        return "*"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--p-col", required=True,
                    help="Header name or 0-based index of the p-value column")
    ap.add_argument("--thresholds", default="0.10/0.05/0.01",
                    help="Slash-separated descending thresholds (e.g. 0.10/0.05/0.01)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    parts = args.thresholds.split("/")
    if len(parts) != 3:
        raise SystemExit("--thresholds needs exactly three values")
    t = (float(parts[0]), float(parts[1]), float(parts[2]))

    with open(args.input, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit(f"{args.input} is empty")
    headers = rows[0]
    body = rows[1:]

    try:
        col_idx = int(args.p_col)
    except ValueError:
        try:
            col_idx = headers.index(args.p_col)
        except ValueError as e:
            raise SystemExit(f"column {args.p_col!r} not in headers: {headers}") from e

    out_headers = headers + ["stars"]
    out_rows = [out_headers]
    for r in body:
        try:
            p = float(r[col_idx])
            star = stars_for_p(p, t)
        except (ValueError, IndexError):
            star = ""
        out_rows.append(r + [star])

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with open(out_p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerows(out_rows)
    print(f"Wrote {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
