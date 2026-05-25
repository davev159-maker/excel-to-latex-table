"""Tests for parse_latex_table.py."""
from pathlib import Path

from parse_latex_table import parse_table, parse_token


def test_parse_token_plain_number() -> None:
    p = parse_token("0.1234")
    assert p is not None and abs(p["value"] - 0.1234) < 1e-9
    assert p["lparen"] is None and p["rparen"] is None
    assert p["stars"] is None


def test_parse_token_with_stars() -> None:
    p = parse_token("0.1234\\sym{***}")
    assert p is not None and abs(p["value"] - 0.1234) < 1e-9
    assert p["stars"] == "***"


def test_parse_token_se_in_parens() -> None:
    p = parse_token("(0.0457)")
    assert p is not None and abs(p["value"] - 0.0457) < 1e-9
    assert p["lparen"] == "(" and p["rparen"] == ")"


def test_parse_token_negative() -> None:
    p = parse_token("-0.234")
    assert p is not None and abs(p["value"] + 0.234) < 1e-9


def test_parse_token_thousands_separator() -> None:
    p = parse_token("8{,}760")
    assert p is not None and p["value"] == 8760.0


def test_parse_token_non_numeric_returns_none() -> None:
    assert parse_token("\\textit{Yes}") is None
    assert parse_token("") is None


def test_parse_minimal_table(tmp_path: Path) -> None:
    tex = tmp_path / "t.tex"
    tex.write_text(
        "\\begin{tabular}{lr}\n"
        "\\toprule\n"
        "var & Coef \\\\\n"
        "\\midrule\n"
        "alpha & 0.1234 \\\\\n"
        "beta & -0.5678 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n",
        encoding="utf-8",
    )
    table = parse_table(tex)
    assert table.col_labels == ["var", "Coef"]
    assert [r["label"] for r in table.rows] == ["alpha", "beta"]
    alpha_coef = table.find("alpha", "Coef")
    assert alpha_coef is not None
    assert alpha_coef.is_numeric
    assert abs(alpha_coef.parsed["value"] - 0.1234) < 1e-9
