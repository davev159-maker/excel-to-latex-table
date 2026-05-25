"""Generate a LaTeX table from a CSV/Excel file (Convert mode).

Usage:
    python generate_latex.py INPUT.csv --out OUTPUT.tex \\
        [--type regression|correlation|summary_stats|generic] \\
        [--precision N] \\
        [--style default|jf|jfe|rfs|energy-economics|jeem|aer] \\
        [--caption "..."] \\
        [--label "tab:..."]

The script emits OUTPUT.tex and OUTPUT.audit.json side-by-side. After writing both, the
caller is expected to run `verify_roundtrip.py OUTPUT.tex` to confirm the IRON RULE.

For programmatic use, import `generate(...)`.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from make_audit import build_audit, write_audit  # noqa: E402


# ---------- column-role detection ----------

COEF_KEYS = {"coef", "coeff", "coefficient", "estimate", "beta", "b"}
SE_KEYS = {"se", "std.err", "std_err", "stderr", "standard.error", "standard_error", "stderror"}
PVAL_KEYS = {"p", "pvalue", "p_value", "p.value", "pval"}
TSTAT_KEYS = {"t", "tstat", "t_stat", "t.value", "tvalue"}
MEAN_KEYS = {"mean", "avg", "average"}
SD_KEYS = {"sd", "std", "stdev", "standarddev"}
MIN_KEYS = {"min", "minimum"}
MAX_KEYS = {"max", "maximum"}
MEDIAN_KEYS = {"median", "med", "p50"}
N_KEYS = {"n", "obs", "observations", "count"}


def _norm_key(s: str) -> str:
    return re.sub(r"[^a-z0-9.]", "", s.lower())


def detect_role(header: str) -> str | None:
    k = _norm_key(header)
    if k in COEF_KEYS:
        return "coef"
    if k in SE_KEYS:
        return "se"
    if k in PVAL_KEYS:
        return "pvalue"
    if k in TSTAT_KEYS:
        return "tstat"
    if k in MEAN_KEYS:
        return "mean"
    if k in SD_KEYS:
        return "sd"
    if k in MIN_KEYS:
        return "min"
    if k in MAX_KEYS:
        return "max"
    if k in MEDIAN_KEYS:
        return "median"
    if k in N_KEYS:
        return "n"
    return None


# ---------- LaTeX helpers ----------

def latex_escape(s: str) -> str:
    """Minimal escape for variable names and headers."""
    if s is None:
        return ""
    out = (s.replace("\\", "\\textbackslash{}")
            .replace("&", r"\&")
            .replace("%", r"\%")
            .replace("$", r"\$")
            .replace("#", r"\#")
            .replace("_", r"\_"))
    return out


def fmt_thousands(n: int) -> str:
    """Render an integer with LaTeX thousands separators: 8760 -> 8{,}760."""
    s = f"{n:,}"
    return s.replace(",", "{,}")


def format_number(value: float, precision: int) -> str:
    """Format a float to exactly `precision` decimal places (no thousands separator)."""
    return f"{value:.{precision}f}"


def stars_for_p(p: float, thresholds: tuple[float, float, float]) -> str:
    t1, t2, t3 = thresholds
    if p < t3:
        return "***"
    if p < t2:
        return "**"
    if p < t1:
        return "*"
    return ""


# ---------- CSV/Excel loading ----------

def load_dataframe(path: str | Path) -> tuple[list[str], list[list[Any]]]:
    """Return (headers, rows) where each row is a list aligned with headers."""
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".csv":
        with open(p, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = [list(r) for r in reader]
        if not rows:
            raise ValueError(f"{p} is empty")
        headers = rows[0]
        body = rows[1:]
        # Coerce numeric strings to floats; leave others as str.
        coerced = []
        for r in body:
            new_r = []
            for v in r:
                vs = v.strip() if isinstance(v, str) else v
                try:
                    new_r.append(float(vs))
                except (ValueError, TypeError):
                    new_r.append(vs)
            coerced.append(new_r)
        return headers, coerced
    if suffix in (".xlsx", ".xls"):
        try:
            import openpyxl  # type: ignore
        except ImportError as e:
            raise ImportError("openpyxl is required to read .xlsx files") from e
        wb = openpyxl.load_workbook(p, data_only=True)
        ws = wb.active
        all_rows = list(ws.iter_rows(values_only=True))
        if not all_rows:
            raise ValueError(f"{p} is empty")
        headers = [str(h) if h is not None else "" for h in all_rows[0]]
        body = [list(r) for r in all_rows[1:]]
        return headers, body
    raise ValueError(f"Unsupported file type: {suffix}")


# ---------- table_type inference ----------

def infer_table_type(headers: list[str], rows: list[list[Any]]) -> tuple[str, float]:
    roles = [detect_role(h) for h in headers]
    if "coef" in roles:
        coef_count = roles.count("coef")
        if coef_count >= 2:
            return "multi_spec_regression", 0.9
        return "regression", 0.9
    if {"mean", "sd"}.issubset(set(r for r in roles if r)):
        return "summary_stats", 0.9
    # Check for correlation: square matrix with diagonal == 1
    if len(rows) > 1 and len(headers) >= 2:
        if len(headers) - 1 == len(rows):
            try:
                diag = [float(rows[i][i + 1]) for i in range(len(rows))]
                if all(abs(d - 1.0) < 1e-6 for d in diag):
                    return "correlation", 0.95
            except (ValueError, TypeError, IndexError):
                pass
    return "generic", 0.5


# ---------- per-type renderers ----------

def _render_generic(
    headers: list[str],
    rows: list[list[Any]],
    *,
    caption: str,
    label: str,
    precision: int,
) -> tuple[str, list[dict]]:
    """Render a generic booktabs table. Returns (tex, audit_cells)."""
    audit_cells: list[dict] = []
    col_labels = headers[:]
    colspec = "l" + "r" * (len(headers) - 1)

    header_row_tex = " & ".join(latex_escape(h) for h in headers)

    body_lines: list[str] = []
    for r in rows:
        row_label_src = str(r[0]) if r and r[0] is not None else ""
        row_label_tex = latex_escape(row_label_src)
        cells_tex: list[str] = [row_label_tex]
        for j, val in enumerate(r[1:], start=1):
            col_label = col_labels[j]
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                source_value = float(val)
                rounded = round(source_value, precision)
                output_value = format_number(rounded, precision)
                cells_tex.append(output_value)
                audit_cells.append({
                    "row_label": row_label_src,
                    "col_label": col_label,
                    "source_value": source_value,
                    "transform": f"round_{precision}dp",
                    "output_value": output_value,
                })
            else:
                # Non-numeric cell — record as `none` transform with string output.
                output_value = latex_escape(str(val)) if val is not None else "--"
                cells_tex.append(output_value)
                if val is not None:
                    audit_cells.append({
                        "row_label": row_label_src,
                        "col_label": col_label,
                        "source_value": str(val),
                        "transform": "none",
                        "output_value": output_value,
                    })
        body_lines.append(" & ".join(cells_tex) + r" \\")

    tex = (
        "\\begin{table}[t]\n"
        f"\\caption{{{caption}}}\n"
        f"\\label{{{label}}}\n"
        "\\centering\n"
        f"\\begin{{tabular}}{{{colspec}}}\n"
        "\\toprule\n"
        f"{header_row_tex} \\\\\n"
        "\\midrule\n"
        + "\n".join(body_lines) + "\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}\n"
    )
    return tex, audit_cells


def _render_summary_stats(
    headers: list[str],
    rows: list[list[Any]],
    *,
    caption: str,
    label: str,
    precision: int,
) -> tuple[str, list[dict]]:
    # Identical structure to generic; only the default caption/precision differs at the
    # callsite. We still emit through the generic path for consistency.
    return _render_generic(headers, rows, caption=caption, label=label, precision=precision)


def _render_correlation(
    headers: list[str],
    rows: list[list[Any]],
    *,
    caption: str,
    label: str,
    precision: int,
) -> tuple[str, list[dict]]:
    """Render a lower-triangular correlation table without significance stars (the source
    matrix has correlations only; stars require a separate p-value input)."""
    audit_cells: list[dict] = []
    n = len(rows)
    # Number the columns (1), (2), ... and keep the original variable names on the rows.
    colspec = "l" + "r" * n

    numbered_headers = ["", *[f"({i + 1})" for i in range(n)]]
    header_row_tex = " & ".join(numbered_headers)

    body_lines: list[str] = []
    for i, r in enumerate(rows):
        var_name = str(r[0])
        # Audit row_label matches what the parser will extract from the LaTeX cell
        # (after _unescape_latex). Prefix is "(N) ".
        row_label_src = f"({i + 1}) {var_name}"
        row_label_tex = f"({i + 1}) " + latex_escape(var_name)
        cells_tex: list[str] = [row_label_tex]
        for j in range(n):
            col_label = f"({j + 1})"
            if j > i:
                cells_tex.append("")  # upper triangle empty
                continue
            val = r[j + 1]
            try:
                source_value = float(val)
            except (ValueError, TypeError):
                cells_tex.append("--")
                continue
            rounded = round(source_value, precision)
            output_value = format_number(rounded, precision)
            cells_tex.append(output_value)
            audit_cells.append({
                "row_label": row_label_src,
                "col_label": col_label,
                "source_value": source_value,
                "transform": f"round_{precision}dp",
                "output_value": output_value,
            })
        body_lines.append(" & ".join(cells_tex) + r" \\")

    tex = (
        "\\begin{table}[t]\n"
        f"\\caption{{{caption}}}\n"
        f"\\label{{{label}}}\n"
        "\\centering\n"
        f"\\begin{{tabular}}{{{colspec}}}\n"
        "\\toprule\n"
        f"{header_row_tex} \\\\\n"
        "\\midrule\n"
        + "\n".join(body_lines) + "\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\begin{flushleft}\\footnotesize\n"
        "\\textit{Note:} Pearson correlations.\n"
        "\\end{flushleft}\n"
        "\\end{table}\n"
    )
    return tex, audit_cells


def _render_regression(
    headers: list[str],
    rows: list[list[Any]],
    *,
    caption: str,
    label: str,
    precision: int,
    star_thresholds: tuple[float, float, float] = (0.10, 0.05, 0.01),
) -> tuple[str, list[dict]]:
    """Render a single-specification regression with coefficient + SE rows and stars
    derived from p-values. Requires columns identifiable as coef and (se OR pvalue or both).
    Footer rows for N / R^2 are detected from special row labels and emitted as a stats
    block; they are recorded in audit.structural.unaudited_rows so the verifier does not
    complain (the source for these is the same row in the input file, just not subject to
    coef-style transformations)."""
    audit_cells: list[dict] = []
    roles = [detect_role(h) for h in headers]
    try:
        coef_idx = roles.index("coef")
    except ValueError as e:
        raise ValueError("regression mode requires a column with role 'coef'") from e
    se_idx = roles.index("se") if "se" in roles else None
    p_idx = roles.index("pvalue") if "pvalue" in roles else None

    # The parser will extract the header token verbatim (with text decorations stripped).
    # We use "Coef" as the canonical column name so the audit's col_label matches what
    # the parser sees back. To put a dependent-variable name in the header instead, use
    # restyle mode.
    coef_col_label = "Coef"
    colspec = "lr"

    body_lines: list[str] = []
    footer_lines: list[str] = []
    unaudited_rows: list[str] = []
    star_thr_str = f"pvalue_to_stars({star_thresholds[0]}/{star_thresholds[1]}/{star_thresholds[2]})"

    stat_labels = {"observations", "n", "r2", "r^2", "$r^2$", "adj r2", "pseudo r2"}
    for r in rows:
        row_label_src = str(r[0])
        if _norm_key(row_label_src) in {"observations", "n"}:
            n_val = r[coef_idx] if r[coef_idx] is not None else r[1] if len(r) > 1 else None
            if isinstance(n_val, (int, float)):
                rendered = fmt_thousands(int(n_val))
                footer_lines.append(
                    f"{latex_escape(row_label_src)} & {rendered} \\\\"
                )
                unaudited_rows.append(row_label_src)
            continue
        if _norm_key(row_label_src) in {"r2", "r2", "rsquared", "adjr2", "pseudor2"}:
            v_val = r[coef_idx]
            if isinstance(v_val, (int, float)):
                rendered = format_number(round(v_val, precision), precision)
                footer_lines.append(
                    f"{latex_escape(row_label_src)} & {rendered} \\\\"
                )
                unaudited_rows.append(row_label_src)
            continue

        # Regular coefficient row
        coef_val = r[coef_idx]
        if not isinstance(coef_val, (int, float)):
            continue
        coef_src = float(coef_val)
        coef_rounded = round(coef_src, precision)
        coef_str = format_number(coef_rounded, precision)
        stars = ""
        transform = f"round_{precision}dp"
        pvalue = None
        if p_idx is not None and isinstance(r[p_idx], (int, float)):
            pvalue = float(r[p_idx])
            stars = stars_for_p(pvalue, star_thresholds)
            transform = f"round_{precision}dp,{star_thr_str}"
        output_value = coef_str + (f"\\sym{{{stars}}}" if stars else "")
        audit_entry = {
            "row_label": row_label_src,
            "col_label": coef_col_label,
            "source_value": coef_src,
            "transform": transform,
            "output_value": output_value,
        }
        if pvalue is not None:
            audit_entry["pvalue"] = pvalue
        audit_cells.append(audit_entry)
        body_lines.append(
            f"{latex_escape(row_label_src)} & {output_value} \\\\"
        )

        # SE row (continuation)
        if se_idx is not None and isinstance(r[se_idx], (int, float)):
            se_src = float(r[se_idx])
            se_rounded = round(se_src, precision)
            se_str = format_number(se_rounded, precision)
            se_output = f"({se_str})"
            audit_cells.append({
                "row_label": row_label_src,
                "col_label": coef_col_label + "__se",
                "source_value": se_src,
                "transform": f"round_{precision}dp,wrap_parens",
                "output_value": se_output,
            })
            body_lines.append(f" & {se_output} \\\\")

    midrule_before_stats = "\\midrule\n" if footer_lines else ""

    tex = (
        "\\begin{table}[t]\n"
        f"\\caption{{{caption}}}\n"
        f"\\label{{{label}}}\n"
        "\\centering\n"
        f"\\begin{{tabular}}{{{colspec}}}\n"
        "\\toprule\n"
        f"                  & {coef_col_label} \\\\\n"
        "\\midrule\n"
        + "\n".join(body_lines) + "\n"
        + midrule_before_stats
        + ("\n".join(footer_lines) + "\n" if footer_lines else "")
        + "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\begin{flushleft}\\footnotesize\n"
        f"\\textit{{Note:}} Standard errors in parentheses. \\sym{{*}} $p<{star_thresholds[0]}$, "
        f"\\sym{{**}} $p<{star_thresholds[1]}$, \\sym{{***}} $p<{star_thresholds[2]}$.\n"
        "\\end{flushleft}\n"
        "\\end{table}\n"
    )

    return tex, audit_cells, unaudited_rows


# ---------- public API ----------

def generate(
    input_path: str | Path,
    out_path: str | Path,
    *,
    table_type: str | None = None,
    precision: int | None = None,
    caption: str | None = None,
    label: str | None = None,
    style: str = "default",
    star_thresholds: tuple[float, float, float] = (0.10, 0.05, 0.01),
) -> Path:
    """Generate a LaTeX table from a CSV/Excel file. Writes .tex and .audit.json.

    Returns the path to the .tex file. Caller is expected to run verify_roundtrip.py.
    """
    headers, rows = load_dataframe(input_path)
    if table_type is None:
        table_type, _conf = infer_table_type(headers, rows)
    if precision is None:
        precision = {
            "regression": 4,
            "multi_spec_regression": 4,
            "quantile_regression": 4,
            "correlation": 3,
            "summary_stats": 3,
            "generic": 4,
        }.get(table_type, 4)
    caption = caption or {
        "regression": "Regression results",
        "correlation": "Pairwise correlations",
        "summary_stats": "Summary statistics",
        "generic": "Results",
    }.get(table_type, "Table")
    label = label or {
        "regression": "tab:reg",
        "correlation": "tab:corr",
        "summary_stats": "tab:summary",
        "generic": "tab:results",
    }.get(table_type, "tab:t")

    unaudited_rows: list[str] = []
    if table_type == "regression":
        tex, cells, unaudited_rows = _render_regression(
            headers, rows,
            caption=caption, label=label, precision=precision,
            star_thresholds=star_thresholds,
        )
    elif table_type == "correlation":
        tex, cells = _render_correlation(
            headers, rows, caption=caption, label=label, precision=precision,
        )
    elif table_type == "summary_stats":
        tex, cells = _render_summary_stats(
            headers, rows, caption=caption, label=label, precision=precision,
        )
    else:  # generic
        tex, cells = _render_generic(
            headers, rows, caption=caption, label=label, precision=precision,
        )

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(tex, encoding="utf-8")

    default_transforms = {"numeric": f"round_{precision}dp"}
    if table_type == "regression":
        default_transforms["pvalue"] = (
            f"pvalue_to_stars({star_thresholds[0]}/{star_thresholds[1]}/{star_thresholds[2]})"
        )
        default_transforms["se"] = "wrap_parens"

    audit = build_audit(
        tex_file=out_p,
        source_path=input_path,
        table_type=table_type,
        default_transforms=default_transforms,
        cells=cells,
        structural={"unaudited_rows": unaudited_rows, "n_rows": len(rows), "n_cols": len(headers)},
        mode="convert",
    )
    write_audit(out_p, audit)
    return out_p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", required=True, help="Output .tex path")
    ap.add_argument("--type", choices=["regression", "correlation", "summary_stats", "generic", "multi_spec_regression", "quantile_regression"], default=None)
    ap.add_argument("--precision", type=int, default=None)
    ap.add_argument("--style", default="default")
    ap.add_argument("--caption", default=None)
    ap.add_argument("--label", default=None)
    args = ap.parse_args()
    out = generate(
        args.input,
        args.out,
        table_type=args.type,
        precision=args.precision,
        caption=args.caption,
        label=args.label,
        style=args.style,
    )
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
