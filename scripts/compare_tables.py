"""Compare an existing `.tex` table to a source Excel/CSV file.

This is the Compare-mode entry point. Unlike `verify_roundtrip.py`, this script does NOT
require a `.audit.json` sidecar — it works on any `.tex` paired with any data file.

It parses both inputs, matches rows and columns by label (with fuzzy fallbacks), and
reports cell-by-cell discrepancies.

Usage:
    python compare_tables.py TABLE.tex --data DATA.csv [--tolerance auto|exact|N_dp]

Tolerance modes:
    auto    - default; for each cell, detect the displayed precision in the .tex (e.g.,
              0.1235 -> 4 dp) and accept if the data value rounded to that precision
              equals the .tex value.
    exact   - bit-for-bit equality after stripping LaTeX formatting from the .tex cell.
    N_dp    - round both sides to N decimal places, then compare (e.g., 4_dp).

Exit codes:
    0  - all matched (or only differences are within declared tolerance)
    1  - one or more mismatches
    2  - setup error (file missing, etc.)
"""
from __future__ import annotations

import argparse
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_latex import detect_role, load_dataframe, stars_for_p  # noqa: E402
from parse_latex_table import parse_table  # noqa: E402


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _strip_correlation_prefix(row_label: str) -> str:
    """Remove a `(N) ` prefix that the correlation renderer adds to row labels."""
    return re.sub(r"^\(\d+\)\s*", "", row_label).strip()


def _build_row_data(headers: list[str], rows: list[list[Any]]) -> dict[str, dict]:
    if not headers:
        return {}
    roles = [detect_role(h) for h in headers]
    out: dict[str, dict] = {}
    for r in rows:
        if not r:
            continue
        raw_label = str(r[0]) if r[0] is not None else ""
        norm = _norm(raw_label)
        record: dict[str, Any] = {
            "_raw_label": raw_label,
            "_by_header": {},
            "_by_position": {},
        }
        for j, h in enumerate(headers):
            if j == 0 or j >= len(r):
                continue
            record["_by_header"][_norm(h)] = r[j]
            record["_by_position"][j] = r[j]
            role = roles[j]
            if role and isinstance(r[j], (int, float)):
                record[role] = r[j]
        out[norm] = record
    return out


def _detect_tex_precision(raw_text: str) -> int | None:
    """Look at the `.tex` cell token and return its displayed decimal precision."""
    if not raw_text:
        return None
    stripped = raw_text.strip()
    if stripped.startswith(("(", "[")):
        stripped = stripped[1:-1].strip() if stripped[-1] in ")]" else stripped[1:]
    stripped = re.sub(r"\\sym\{\*+\}|(\*{1,3})$", "", stripped).strip()
    m = re.search(r"\.(\d+)", stripped)
    if m:
        return len(m.group(1))
    return 0


def _round(value: float, n: int) -> float:
    """Round half away from zero (the convention spreadsheets and R use, and what most
    LaTeX tables in economics journals will have been produced with). Uses Decimal on
    `str(value)` so that values like 0.015 — which IEEE 754 cannot represent exactly —
    round the way a human reading "0.015" expects."""
    if value == 0:
        return 0.0
    q = Decimal(10) ** -n
    sign = -1 if value < 0 else 1
    quantized = Decimal(str(abs(value))).quantize(q, rounding=ROUND_HALF_UP)
    return float(sign * quantized)


def _expected_for_cell(cell, record: dict, col_position: int | None) -> tuple[Any, str]:
    """Find the data-side expected value for a .tex cell. Returns (value, source) where
    `source` is "role:coef" / "role:se" / "by_header:..." / "by_position:N" / "missing"."""
    col_label = cell.col_label
    is_se = col_label.endswith("__se")
    base_col = col_label[: -len("__se")] if is_se else col_label

    if is_se and "se" in record:
        return record["se"], "role:se"
    if not is_se and "coef" in record:
        return record["coef"], "role:coef"

    by_header = record.get("_by_header", {})
    key = _norm(base_col)
    if key in by_header:
        return by_header[key], f"by_header:{base_col}"
    # Positional fallback (correlation tables use "(1)" / "(2)" etc. as col labels)
    if col_position is not None and col_position in record.get("_by_position", {}):
        return record["_by_position"][col_position], f"by_position:{col_position}"
    return None, "missing"


def compare(
    tex_path: str | Path,
    data_path: str | Path,
    tolerance: str = "auto",
    star_thresholds: tuple[float, float, float] = (0.10, 0.05, 0.01),
) -> dict:
    """Compare a `.tex` table to its source data. Returns a structured result."""
    tex_p = Path(tex_path)
    table = parse_table(tex_p)
    headers, rows = load_dataframe(data_path)
    row_data = _build_row_data(headers, rows)

    # Pre-compute a positional index: for each .tex column label, what 1-based position
    # does it occupy? Used as a fallback when col labels don't match by name.
    col_position_for: dict[str, int] = {}
    for i, lbl in enumerate(table.col_labels):
        col_position_for[lbl] = i  # 0 is the row-label column

    matches: list[dict] = []
    mismatches: list[dict] = []
    unmatched_tex_rows: list[str] = []
    seen_data_keys: set[str] = set()
    skipped_non_numeric_data: list[dict] = []

    for row in table.rows:
        row_label = row["label"]
        norm_r = _norm(row_label)
        norm_r_stripped = _norm(_strip_correlation_prefix(row_label))

        if norm_r in row_data:
            record = row_data[norm_r]
            data_key = norm_r
        elif norm_r_stripped in row_data:
            record = row_data[norm_r_stripped]
            data_key = norm_r_stripped
        else:
            unmatched_tex_rows.append(row_label)
            continue
        seen_data_keys.add(data_key)

        for cell in row["cells"]:
            if not cell.is_numeric:
                continue
            base_col = cell.col_label[: -len("__se")] if cell.col_label.endswith("__se") else cell.col_label
            col_pos = col_position_for.get(base_col)
            expected_val, expected_src = _expected_for_cell(cell, record, col_pos)
            if expected_val is None:
                skipped_non_numeric_data.append({
                    "row": row_label, "col": cell.col_label,
                    "reason": "no matching data column",
                })
                continue
            if not isinstance(expected_val, (int, float)):
                skipped_non_numeric_data.append({
                    "row": row_label, "col": cell.col_label,
                    "reason": f"data value is not numeric: {expected_val!r}",
                })
                continue

            tex_value = cell.parsed["value"]
            data_value = float(expected_val)

            # Numeric comparison
            ok, detail = _compare_numeric(tex_value, data_value, cell.raw_text, tolerance)

            # Star comparison (only for non-SE cells with stars in the .tex)
            star_ok = True
            star_detail = ""
            tex_stars = (cell.parsed or {}).get("stars") or ""
            if tex_stars and not cell.col_label.endswith("__se"):
                if "pvalue" in record and isinstance(record["pvalue"], (int, float)):
                    expected_stars = stars_for_p(float(record["pvalue"]), star_thresholds)
                    if expected_stars != tex_stars:
                        star_ok = False
                        star_detail = (
                            f"stars mismatch: .tex='{tex_stars}', "
                            f"data p={record['pvalue']} -> '{expected_stars}'"
                        )

            entry = {
                "row": row_label,
                "col": cell.col_label,
                "tex_value": tex_value,
                "data_value": data_value,
                "tex_raw": cell.raw_text,
                "data_source": expected_src,
                "detail": detail,
                "star_detail": star_detail,
            }
            if ok and star_ok:
                matches.append(entry)
            else:
                mismatches.append(entry)

    extra_data_rows = sorted(k for k in row_data if k not in seen_data_keys)

    return {
        "tolerance": tolerance,
        "total_compared": len(matches) + len(mismatches),
        "matches": matches,
        "mismatches": mismatches,
        "unmatched_tex_rows": unmatched_tex_rows,
        "extra_data_rows": [row_data[k]["_raw_label"] for k in extra_data_rows],
        "skipped": skipped_non_numeric_data,
    }


def _compare_numeric(tex_value: float, data_value: float, tex_raw: str, tolerance: str) -> tuple[bool, str]:
    if tolerance == "exact":
        if abs(tex_value - data_value) < 1e-12:
            return True, "exact match"
        return False, f".tex={tex_value} vs data={data_value} (exact mode)"

    m = re.fullmatch(r"(\d+)_dp", tolerance)
    if m:
        n = int(m.group(1))
        if _round(tex_value, n) == _round(data_value, n):
            return True, f"match at {n} dp"
        return False, f".tex={tex_value} vs data={data_value} differ at {n} dp"

    # auto mode (default)
    prec = _detect_tex_precision(tex_raw)
    if prec is None:
        prec = 4
    if _round(data_value, prec) == _round(tex_value, prec):
        return True, f"match at {prec} dp (auto)"
    return (
        False,
        f".tex={tex_value} vs data={data_value} differ at {prec} dp (auto): "
        f"data rounded to {prec}dp = {_round(data_value, prec)}, .tex = {tex_value}"
    )


def format_report(result: dict) -> str:
    lines: list[str] = []
    n_match = len(result["matches"])
    n_miss = len(result["mismatches"])
    n_unmatched_tex = len(result["unmatched_tex_rows"])
    n_extra_data = len(result["extra_data_rows"])
    lines.append(f"Compared {result['total_compared']} numeric cells (tolerance={result['tolerance']})")
    lines.append(f"  matched:    {n_match}")
    lines.append(f"  mismatches: {n_miss}")
    lines.append(f"  .tex rows with no data match:   {n_unmatched_tex}")
    lines.append(f"  data rows not present in .tex:  {n_extra_data}")
    if result["mismatches"]:
        lines.append("")
        lines.append("Mismatches:")
        for m in result["mismatches"]:
            extra = f" | {m['star_detail']}" if m.get("star_detail") else ""
            lines.append(
                f"  [{m['row']}, {m['col']}] {m['detail']}{extra}  "
                f"(.tex raw: {m['tex_raw']!r}, data source: {m['data_source']})"
            )
    if result["unmatched_tex_rows"]:
        lines.append("")
        lines.append(".tex rows with no matching data row:")
        for r in result["unmatched_tex_rows"]:
            lines.append(f"  - {r}")
    if result["extra_data_rows"]:
        lines.append("")
        lines.append("Data rows not represented in .tex:")
        for r in result["extra_data_rows"]:
            lines.append(f"  - {r}")
    if result["skipped"]:
        lines.append("")
        lines.append("Skipped (no comparable data):")
        for s in result["skipped"]:
            lines.append(f"  - [{s['row']}, {s['col']}] {s['reason']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex_file")
    ap.add_argument("--data", required=True)
    ap.add_argument(
        "--tolerance",
        default="auto",
        help="auto (default), exact, or N_dp (e.g. 4_dp)",
    )
    args = ap.parse_args()
    try:
        result = compare(args.tex_file, args.data, tolerance=args.tolerance)
    except FileNotFoundError as e:
        print(f"COMPARE: ERROR ({e})", file=sys.stderr)
        return 2
    print(format_report(result))
    print("")
    if result["mismatches"]:
        print(f"COMPARE: FAIL ({len(result['mismatches'])} mismatches)")
        return 1
    print("COMPARE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
