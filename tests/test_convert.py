"""End-to-end Convert mode tests: CSV -> .tex + .audit.json, then verify."""
from pathlib import Path

from generate_latex import generate
from verify_roundtrip import verify

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_convert_regression(tmp_path: Path) -> None:
    src = FIXTURES / "regression_simple.csv"
    out = tmp_path / "regression.tex"
    generate(src, out, table_type="regression")
    passed, failures, _ = verify(out)
    assert passed, "Failures:\n" + "\n".join(failures)


def test_convert_summary_stats(tmp_path: Path) -> None:
    src = FIXTURES / "summary_stats.csv"
    out = tmp_path / "summary.tex"
    generate(src, out, table_type="summary_stats")
    passed, failures, _ = verify(out)
    assert passed, "Failures:\n" + "\n".join(failures)


def test_convert_correlation(tmp_path: Path) -> None:
    src = FIXTURES / "correlation_5var.csv"
    out = tmp_path / "correlation.tex"
    generate(src, out, table_type="correlation")
    passed, failures, _ = verify(out)
    assert passed, "Failures:\n" + "\n".join(failures)


def test_convert_generic(tmp_path: Path) -> None:
    src = FIXTURES / "summary_stats.csv"
    out = tmp_path / "generic.tex"
    generate(src, out, table_type="generic")
    passed, failures, _ = verify(out)
    assert passed, "Failures:\n" + "\n".join(failures)
