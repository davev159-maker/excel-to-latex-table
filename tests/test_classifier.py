"""Tests for the table type classifier."""
from pathlib import Path

from generate_latex import infer_table_type, load_dataframe

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_classify_regression() -> None:
    headers, rows = load_dataframe(FIXTURES / "regression_simple.csv")
    t, conf = infer_table_type(headers, rows)
    assert t == "regression"
    assert conf >= 0.8


def test_classify_summary_stats() -> None:
    headers, rows = load_dataframe(FIXTURES / "summary_stats.csv")
    t, conf = infer_table_type(headers, rows)
    assert t == "summary_stats"
    assert conf >= 0.8


def test_classify_correlation() -> None:
    headers, rows = load_dataframe(FIXTURES / "correlation_5var.csv")
    t, conf = infer_table_type(headers, rows)
    assert t == "correlation"
    assert conf >= 0.9
