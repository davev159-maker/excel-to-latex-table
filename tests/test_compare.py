"""Tests for Compare mode: report-only checking between .tex and Excel/CSV."""
from pathlib import Path

from compare_tables import compare
from generate_latex import generate

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_compare_matching_data_passes(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(src, tex, table_type="regression")
    result = compare(tex, src)
    assert result["mismatches"] == []
    assert result["total_compared"] > 0
    assert result["unmatched_tex_rows"] == []


def test_compare_different_data_fails(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(src, tex, table_type="regression")
    # Compare against the *updated* version — different numbers, same shape.
    other = FIXTURES / "regression_updated.csv"
    result = compare(tex, other)
    assert result["mismatches"], "expected mismatches when data differs"
    # The first row (temperature_l1) changes 0.1235 -> 0.1568
    assert any(m["row"] == "temperature_l1" for m in result["mismatches"])


def test_compare_correlation_strips_row_prefix(tmp_path: Path) -> None:
    src = FIXTURES / "correlation_5var.csv"
    tex = tmp_path / "corr.tex"
    generate(src, tex, table_type="correlation")
    # The correlation renderer prefixes row labels with "(N) "; compare must still
    # match them against the bare variable names in the CSV.
    result = compare(tex, src)
    assert result["mismatches"] == [], (
        f"correlation compare must match across row-prefix difference; "
        f"mismatches: {result['mismatches']}"
    )
    assert result["total_compared"] > 0


def test_compare_tolerance_exact_catches_rounded_match(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(src, tex, table_type="regression")
    # Source 0.12345678 -> rounded in .tex to 4dp -> 0.1235. Under `exact`, this should
    # NOT match because 0.12345678 != 0.1235.
    result = compare(tex, src, tolerance="exact")
    assert result["mismatches"], "exact mode should flag the rounded coef as a mismatch"


def test_compare_tolerance_auto_passes_when_rounded(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(src, tex, table_type="regression")
    # Same scenario, auto mode: round both to .tex's displayed precision -> match.
    result = compare(tex, src, tolerance="auto")
    assert result["mismatches"] == []


def test_compare_uses_round_half_away_from_zero(tmp_path: Path) -> None:
    """0.015 must round to 0.02 (not 0.01 as Python's banker's rounding would give).
    Spreadsheet / R / journal convention is round-half-away-from-zero."""
    tex = tmp_path / "tie.tex"
    tex.write_text(
        "\\begin{tabular}{lr}\n"
        "\\toprule\n"
        "var & Coef \\\\\n"
        "\\midrule\n"
        "x & 0.02 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n",
        encoding="utf-8",
    )
    data = tmp_path / "tie.csv"
    data.write_text("variable,coef\nx,0.015\n", encoding="utf-8")
    result = compare(tex, data, tolerance="auto")
    assert result["mismatches"] == [], (
        f"Expected 0.015 to round to 0.02 under half-away rule; got: {result['mismatches']}"
    )


def test_compare_unmatched_data_row_reported(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(src, tex, table_type="regression")
    # Build a data file that includes the existing rows PLUS a phantom one.
    extra_csv = tmp_path / "extra.csv"
    extra_csv.write_text(
        src.read_text(encoding="utf-8") + "phantom_var,0.5,0.1,0.001\n",
        encoding="utf-8",
    )
    result = compare(tex, extra_csv)
    assert any("phantom" in r.lower() for r in result["extra_data_rows"])
