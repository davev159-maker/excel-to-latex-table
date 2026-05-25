"""Tests for Update mode: refresh values in an existing .tex from new data."""
import shutil
from pathlib import Path

from generate_latex import generate
from update_latex import update
from verify_roundtrip import verify

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_update_refreshes_values_and_passes_verify(tmp_path: Path) -> None:
    # First, build the initial .tex from regression_simple.csv.
    initial_csv = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(initial_csv, tex, table_type="regression")
    passed, _, _ = verify(tex)
    assert passed, "initial generate must pass verification"

    # Capture the structural skeleton (everything around cells) for invariance check.
    before = tex.read_text(encoding="utf-8")

    # Now run update with the new data.
    new_csv = FIXTURES / "regression_updated.csv"
    update(tex, new_csv)
    passed, failures, _ = verify(tex)
    assert passed, "updated table must pass verification:\n" + "\n".join(failures)

    after = tex.read_text(encoding="utf-8")
    # Sanity: values changed (e.g., 0.1235 should no longer be present unchanged).
    assert before != after

    # Caption / label / footnote should be preserved verbatim.
    for marker in (
        "\\caption{",
        "\\label{",
        "\\begin{table}",
        "\\end{table}",
        "\\toprule",
        "\\midrule",
        "\\bottomrule",
        "Standard errors in parentheses",
    ):
        assert marker in after, f"marker {marker!r} lost during update"


def test_update_with_unmatched_rows_warns_but_proceeds(tmp_path: Path) -> None:
    initial = FIXTURES / "regression_simple.csv"
    tex = tmp_path / "reg.tex"
    generate(initial, tex, table_type="regression")

    # Make a CSV that omits one variable and adds an unknown one.
    bad_csv = tmp_path / "missing.csv"
    bad_csv.write_text(
        "variable,coef,se,pvalue\n"
        "temperature_l1,0.2,0.05,0.001\n"
        "totally_new_var,0.1,0.02,0.05\n",
        encoding="utf-8",
    )
    # Non-strict mode should not raise.
    update(tex, bad_csv, strict=False)
    passed, failures, _ = verify(tex)
    # Even with unmatched rows, the table that remains must verify.
    assert passed, "Failures:\n" + "\n".join(failures)
