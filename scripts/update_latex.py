"""In-place update of an existing `.tex` table with new data from a CSV/Excel file.

The strategy is byte-preserving: only the cell tokens that are mapped to new data are
modified; the rest of the file (preamble, environment commands, captions, footnotes,
comments) is left untouched.

Usage:
    python update_latex.py EXISTING.tex --data NEW.csv [--strict]

Conflict resolution:
  - Row labels: matched on a normalised form (lowercase, alphanumeric only). Unmatched
    rows on either side are reported on stderr and skipped (unless --strict).
  - Columns: mapped by role (coef, se, pvalue) detected from headers.

After a successful update the script writes BOTH the updated .tex and a refreshed audit
sidecar. The caller is expected to run verify_roundtrip.py.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_latex import (  # noqa: E402
    detect_role, format_number, load_dataframe, stars_for_p,
)
from make_audit import build_audit, read_audit, write_audit  # noqa: E402
from parse_latex_table import parse_table  # noqa: E402


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _detect_existing_format(raw_text: str) -> dict:
    """Recover precision / parens / brackets / stars / thousands from an existing cell."""
    info = {
        "precision": 4,
        "has_parens": False,
        "has_brackets": False,
        "has_stars": False,
        "has_thousands": False,
        "is_integer": False,
    }
    if not raw_text:
        return info
    stripped = raw_text.strip()
    if stripped.startswith("(") and stripped.endswith(")"):
        info["has_parens"] = True
        stripped = stripped[1:-1].strip()
    elif stripped.startswith("[") and stripped.endswith("]"):
        info["has_brackets"] = True
        stripped = stripped[1:-1].strip()
    if re.search(r"\\sym\{\*+\}|(\*{1,3})$", stripped):
        info["has_stars"] = True
        stripped = re.sub(r"\\sym\{\*+\}|(\*{1,3})$", "", stripped).strip()
    if "{,}" in stripped or "\\," in stripped:
        info["has_thousands"] = True
    dec_match = re.search(r"\.(\d+)", stripped)
    if dec_match:
        info["precision"] = len(dec_match.group(1))
    else:
        # No decimal point -> integer-valued in the .tex.
        info["precision"] = 0
        info["is_integer"] = True
    return info


def _replace_token_in_line(line: str, col_index: int, new_token: str) -> str:
    """Return `line` with its `col_index`-th `&`-delimited field replaced by `new_token`,
    preserving the field's leading/trailing whitespace and the line's trailing `\\\\`."""
    m = re.search(r"(\\\\\s*(?:\[[^\]]*\])?\s*(?:\\hline)?\s*)$", line)
    trailer = ""
    body = line
    if m:
        trailer = m.group(1)
        body = line[: m.start()]
    comment = ""
    cm = re.search(r"(?<!\\)%.*$", body)
    if cm:
        comment = body[cm.start():]
        body = body[: cm.start()]

    parts: list[str] = []
    buf = ""
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body) and body[i + 1] == "&":
            buf += "\\&"
            i += 2
            continue
        if ch == "&":
            parts.append(buf)
            buf = ""
            i += 1
            continue
        buf += ch
        i += 1
    parts.append(buf)

    if col_index >= len(parts):
        raise IndexError(f"col_index {col_index} out of range for line with {len(parts)} fields")

    field = parts[col_index]
    leading_m = re.match(r"^(\s*)", field)
    trailing_m = re.search(r"(\s*)$", field)
    leading = leading_m.group(1) if leading_m else ""
    trailing = trailing_m.group(1) if trailing_m else ""
    parts[col_index] = f"{leading}{new_token}{trailing}"
    return "&".join(parts) + comment + trailer


def _build_row_data(headers: list[str], rows: list[list[Any]]) -> dict[str, dict]:
    """Group the new data by normalised row label, with role-based column access.

    Returns: {norm_row_label: {role: value, '_raw_label': original_label, '_by_header': {...}}}
    """
    if not headers:
        return {}
    roles = [detect_role(h) for h in headers]
    out: dict[str, dict] = {}
    for r in rows:
        if not r:
            continue
        raw_label = str(r[0]) if r[0] is not None else ""
        norm = _norm(raw_label)
        record: dict[str, Any] = {"_raw_label": raw_label, "_by_header": {}}
        for j, h in enumerate(headers):
            if j == 0 or j >= len(r):
                continue
            record["_by_header"][_norm(h)] = r[j]
            role = roles[j]
            if role:
                record[role] = r[j]
        out[norm] = record
    return out


def update(tex_path: str | Path, data_path: str | Path, strict: bool = False) -> Path:
    tex_p = Path(tex_path)
    table = parse_table(tex_p)
    headers, rows = load_dataframe(data_path)
    row_data = _build_row_data(headers, rows)

    star_thresholds = (0.10, 0.05, 0.01)
    new_audit_cells: list[dict] = []
    lines = list(table.lines)
    unmatched_rows: list[str] = []
    seen_data_keys: set[str] = set()

    for row in table.rows:
        row_label = row["label"]
        norm_r = _norm(row_label)
        if norm_r not in row_data:
            unmatched_rows.append(row_label)
            continue
        seen_data_keys.add(norm_r)
        record = row_data[norm_r]

        for cell in row["cells"]:
            if not cell.is_numeric:
                continue
            is_se_cell = cell.col_label.endswith("__se")
            if is_se_cell:
                if "se" not in record:
                    continue
                new_val = record["se"]
            else:
                if "coef" in record:
                    new_val = record["coef"]
                else:
                    new_val = record["_by_header"].get(_norm(cell.col_label))
            if not isinstance(new_val, (int, float)):
                continue

            existing_fmt = _detect_existing_format(cell.raw_text)
            precision = existing_fmt["precision"]
            if existing_fmt["is_integer"]:
                int_val = int(round(float(new_val)))
                if existing_fmt["has_thousands"]:
                    new_str = f"{int_val:,}".replace(",", "{,}")
                else:
                    new_str = str(int_val)
            else:
                new_str = format_number(round(float(new_val), precision), precision)

            if is_se_cell:
                new_token = f"({new_str})" if existing_fmt["has_parens"] else (
                    f"[{new_str}]" if existing_fmt["has_brackets"] else new_str
                )
                transform = f"round_{precision}dp"
                if existing_fmt["has_parens"]:
                    transform += ",wrap_parens"
                elif existing_fmt["has_brackets"]:
                    transform += ",wrap_brackets"
                new_audit_cells.append({
                    "row_label": row_label,
                    "col_label": cell.col_label,
                    "source_value": float(new_val),
                    "transform": transform,
                    "output_value": new_token,
                })
            else:
                pvalue = record.get("pvalue")
                stars = ""
                transform = f"round_{precision}dp"
                if isinstance(pvalue, (int, float)) and existing_fmt["has_stars"]:
                    stars = stars_for_p(float(pvalue), star_thresholds)
                    transform = (
                        f"round_{precision}dp,"
                        f"pvalue_to_stars({star_thresholds[0]}/{star_thresholds[1]}/{star_thresholds[2]})"
                    )
                if stars:
                    new_token = f"{new_str}\\sym{{{stars}}}"
                else:
                    new_token = new_str
                entry = {
                    "row_label": row_label,
                    "col_label": cell.col_label,
                    "source_value": float(new_val),
                    "transform": transform,
                    "output_value": new_token,
                }
                if isinstance(pvalue, (int, float)):
                    entry["pvalue"] = float(pvalue)
                new_audit_cells.append(entry)

            lines[cell.line_index] = _replace_token_in_line(
                lines[cell.line_index], cell.col_index, new_token,
            )

    extra_data_rows = sorted(k for k in row_data if k not in seen_data_keys)
    if strict and (unmatched_rows or extra_data_rows):
        msg = "Unresolved structural mismatch:\n"
        if unmatched_rows:
            msg += f"  .tex rows with no new data: {unmatched_rows}\n"
        if extra_data_rows:
            msg += f"  new data rows not in .tex: {extra_data_rows}\n"
        raise SystemExit(msg)
    for u in unmatched_rows:
        print(f"WARN: .tex row {u!r} not refreshed (no matching data)", file=sys.stderr)
    for x in extra_data_rows:
        print(f"WARN: data row {x!r} not in .tex (not extended)", file=sys.stderr)

    prev_audit = read_audit(tex_p) or {}

    # Merge new cells with the previous audit: cells that we did not refresh in this
    # run must keep their previous audit entries so the verifier does not flag them as
    # silently-inserted values.
    refreshed_keys = {(c["row_label"], c["col_label"]) for c in new_audit_cells}
    merged_cells: list[dict] = list(new_audit_cells)
    for prev_cell in prev_audit.get("cells", []):
        key = (prev_cell.get("row_label"), prev_cell.get("col_label"))
        if key not in refreshed_keys:
            merged_cells.append(prev_cell)

    tex_p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    audit = build_audit(
        tex_file=tex_p,
        source_path=data_path,
        table_type=prev_audit.get("table_type", "regression"),
        default_transforms={
            "numeric": "round_Ndp",
            "pvalue": f"pvalue_to_stars({star_thresholds[0]}/{star_thresholds[1]}/{star_thresholds[2]})",
            "se": "wrap_parens",
        },
        cells=merged_cells,
        structural={
            "unaudited_rows": prev_audit.get("structural", {}).get("unaudited_rows", []),
            "skipped_rows": unmatched_rows,
            "extra_data_rows": extra_data_rows,
        },
        mode="update",
    )
    write_audit(tex_p, audit)
    return tex_p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex_file")
    ap.add_argument("--data", required=True)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    out = update(args.tex_file, args.data, strict=args.strict)
    print(f"Updated {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
