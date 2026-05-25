"""Verify that a `.tex` table matches its `.audit.json` sidecar.

This is the gatekeeper for the IRON RULE. See references/value_preservation_protocol.md.

Usage:
    python verify_roundtrip.py path/to/table.tex

Exit codes:
    0  - PASS
    1  - FAIL (with per-cell report on stdout)
    2  - Setup error (missing audit, missing tex, bad schema)

Strategy: for each audit cell, render the expected output string by applying the declared
transform chain forward to `source_value` (and `pvalue` if pvalue_to_stars is present).
Then compare both:
    - audit.output_value vs the rendered string (consistency of the audit itself);
    - the parsed .tex cell vs audit.output_value (the .tex matches its audit).

Also: every numeric cell present in the .tex must have a matching audit entry, otherwise
a value was added silently.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from make_audit import audit_path_for, _sha256  # noqa: E402
from parse_latex_table import parse_table  # noqa: E402


_FLOAT_TOL = 1e-9


def _round_to_dp(value: float, n: int) -> float:
    return round(value, n)


def _round_to_sf(value: float, n: int) -> float:
    if value == 0:
        return 0.0
    digits = n - int(math.floor(math.log10(abs(value)))) - 1
    return round(value, digits)


def _stars_for_pvalue(p: float, thresholds: tuple[float, float, float]) -> str:
    t1, t2, t3 = thresholds
    if p < t3:
        return "***"
    if p < t2:
        return "**"
    if p < t1:
        return "*"
    return ""


def _format_number_dp(value: float, n: int) -> str:
    """Format a float with exactly `n` decimal places (no thousands separator)."""
    if value < 0:
        return f"-{abs(value):.{n}f}"
    return f"{value:.{n}f}"


def _parse_transform(transform: str) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    if not transform or transform == "none":
        return [("none", [])]
    for part in transform.split(","):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)(?:\((.*)\))?$", part)
        if not m:
            raise ValueError(f"Unrecognised transform syntax: {part!r}")
        name = m.group(1)
        args_raw = m.group(2)
        args = [a.strip() for a in args_raw.split("/")] if args_raw else []
        out.append((name, args))
    return out


def _normalise_number_str(s: str) -> str:
    """Strip thousands separators ({,}, \\,, spaces) for comparison."""
    if s is None:
        return ""
    return s.replace("{,}", "").replace("\\,", "").replace(",", "").replace(" ", "")


def _render_from_audit(cell: dict) -> tuple[str | None, list[str]]:
    """Apply the declared transform chain forward from `source_value` (+ pvalue if any)
    and return the rendered string. Returns (None, [errs]) if the chain is broken.
    """
    errs: list[str] = []
    transform = cell.get("transform", "none")
    source = cell.get("source_value")
    pvalue = cell.get("pvalue")

    if source is None and "missing_value" not in transform:
        return None, [f"source_value is null and no missing_value transform declared"]

    ops = _parse_transform(transform)
    number_str: str | None = None
    star_str: str = ""
    wrap: tuple[str, str] | None = None
    signed = False

    for name, args in ops:
        if name == "none":
            if number_str is None and isinstance(source, (int, float)):
                # No formatting declared — use repr.
                number_str = repr(float(source))
            elif number_str is None:
                number_str = str(source)
        elif re.fullmatch(r"round_(\d+)dp", name):
            n = int(re.match(r"round_(\d+)dp", name).group(1))
            try:
                v = float(source)
            except (TypeError, ValueError):
                errs.append(f"round_{n}dp requires numeric source, got {source!r}")
                return None, errs
            rounded = _round_to_dp(v, n)
            number_str = _format_number_dp(rounded, n)
        elif re.fullmatch(r"round_(\d+)sf", name):
            n = int(re.match(r"round_(\d+)sf", name).group(1))
            v = float(source)
            rounded = _round_to_sf(v, n)
            number_str = repr(rounded)
        elif name == "pvalue_to_stars":
            if len(args) != 3:
                errs.append(f"pvalue_to_stars needs 3 args, got {args}")
                return None, errs
            t = (float(args[0]), float(args[1]), float(args[2]))
            # Stars are derived from pvalue if present, else from source itself.
            p_src = pvalue if pvalue is not None else source
            try:
                p_val = float(p_src)
            except (TypeError, ValueError):
                errs.append(f"pvalue_to_stars needs numeric p-value, got {p_src!r}")
                return None, errs
            star_str = _stars_for_pvalue(p_val, t)
        elif name == "wrap_parens":
            wrap = ("(", ")")
        elif name == "wrap_brackets":
            wrap = ("[", "]")
        elif name == "signed":
            signed = True
        elif name == "missing_value":
            sentinel = args[0] if args else "--"
            return sentinel, []
        elif name == "percent":
            n = int(args[0].replace("dp", "")) if args else 2
            v = float(source) * 100
            number_str = _format_number_dp(_round_to_dp(v, n), n) + "\\%"
        elif name == "scientific":
            n = int(args[0]) if args else 3
            v = float(source)
            number_str = f"{v:.{n}e}"
        else:
            errs.append(f"unknown transform {name!r}")
            return None, errs

    if signed and number_str is not None and not number_str.startswith("-"):
        number_str = "+" + number_str

    # If we have only stars and no number, the cell is a stars-only cell.
    if number_str is None and star_str:
        rendered = star_str
    else:
        if number_str is None:
            number_str = ""
        rendered = number_str + (f"\\sym{{{star_str}}}" if star_str and "\\sym" in str(cell.get("output_value", "")) else star_str)
        # If output is wrapped in \sym{} we emit that form; else plain stars.

    if wrap is not None:
        rendered = f"{wrap[0]}{rendered}{wrap[1]}"

    return rendered, errs


def _verify_cell(cell_audit: dict, parsed_cell) -> list[str]:
    failures: list[str] = []
    row_label = cell_audit["row_label"]
    col_label = cell_audit["col_label"]
    expected = str(cell_audit["output_value"]).strip()

    if parsed_cell is None:
        failures.append(
            f"  [{row_label}, {col_label}] expected cell not found in .tex (audit says {expected!r})"
        )
        return failures

    actual = parsed_cell.raw_text.strip()
    # Normalise thousands separators on both sides before comparing.
    if _normalise_number_str(actual) != _normalise_number_str(expected):
        # Try exact match first; if mismatch, surface it.
        if actual != expected:
            failures.append(
                f"  [{row_label}, {col_label}] .tex content does not match audit.output_value: "
                f".tex={actual!r}, audit={expected!r}"
            )
            return failures

    # Forward-render from source_value and check it matches output_value.
    rendered, errs = _render_from_audit(cell_audit)
    if errs:
        for e in errs:
            failures.append(f"  [{row_label}, {col_label}] {e}")
        return failures
    if rendered is None:
        failures.append(f"  [{row_label}, {col_label}] forward render produced no output")
        return failures
    if _normalise_number_str(rendered) != _normalise_number_str(expected):
        if rendered != expected:
            failures.append(
                f"  [{row_label}, {col_label}] forward-rendered value does not match audit.output_value: "
                f"rendered={rendered!r} from source={cell_audit.get('source_value')!r}, "
                f"audit.output_value={expected!r}, transform={cell_audit.get('transform')!r}"
            )
    return failures


def verify(tex_file: str | Path) -> tuple[bool, list[str], list[str]]:
    tex_path = Path(tex_file)
    if not tex_path.exists():
        return False, [f"tex file not found: {tex_path}"], []

    audit_p = audit_path_for(tex_path)
    if not audit_p.exists():
        return False, [f"audit sidecar not found: {audit_p}"], []

    audit = json.loads(audit_p.read_text(encoding="utf-8"))
    failures: list[str] = []
    warnings: list[str] = []

    src_block = audit.get("source") or {}
    src_path = src_block.get("path")
    if src_path and Path(src_path).exists() and src_block.get("sha256"):
        current_hash = _sha256(src_path)
        if current_hash != src_block["sha256"]:
            warnings.append(
                f"source file {src_path} has changed since the table was generated; "
                f"consider regenerating"
            )

    table = parse_table(tex_path)
    grid = {(c.row_label, c.col_label): c for c in table.all_cells()}

    audited_keys: set[tuple[str, str]] = set()
    for cell_audit in audit.get("cells", []):
        key = (cell_audit["row_label"], cell_audit["col_label"])
        audited_keys.add(key)
        cell = grid.get(key)
        failures.extend(_verify_cell(cell_audit, cell))

    unaudited = set(audit.get("structural", {}).get("unaudited_rows", []))
    for cell in table.numeric_cells():
        if (cell.row_label, cell.col_label) not in audited_keys:
            if cell.row_label in unaudited:
                continue
            failures.append(
                f"  [{cell.row_label}, {cell.col_label}] numeric cell present in .tex "
                f"but missing from audit"
            )

    return (not failures), failures, warnings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex_file")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    try:
        passed, failures, warnings = verify(args.tex_file)
    except Exception as e:
        print(f"VERIFY: ERROR ({e})", file=sys.stderr)
        return 2
    if warnings and not args.quiet:
        for w in warnings:
            print(f"WARNING: {w}", file=sys.stderr)
    if passed:
        print("VERIFY: PASS")
        return 0
    print("VERIFY: FAIL")
    if not args.quiet:
        print(f"Failures ({len(failures)}):")
        for f in failures:
            print(f)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
