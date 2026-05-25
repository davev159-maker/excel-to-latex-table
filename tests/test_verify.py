"""Adversarial tests: the verifier MUST catch deliberate mutations."""
from pathlib import Path

from generate_latex import generate
from verify_roundtrip import verify

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _convert(tmp: Path, fixture: str, kind: str) -> Path:
    out = tmp / "table.tex"
    generate(FIXTURES / fixture, out, table_type=kind)
    return out


def test_changed_digit_is_caught(tmp_path: Path) -> None:
    tex = _convert(tmp_path, "regression_simple.csv", "regression")
    content = tex.read_text(encoding="utf-8")
    # Mutate one digit in a coefficient value (0.1235 -> 0.9999)
    mutated = content.replace("0.1235", "0.9999", 1)
    assert mutated != content, "fixture changed; pick a different replacement target"
    tex.write_text(mutated, encoding="utf-8")
    passed, failures, _ = verify(tex)
    assert not passed
    assert any("0.9999" in f or "0.1235" in f for f in failures)


def test_removed_star_is_caught(tmp_path: Path) -> None:
    tex = _convert(tmp_path, "regression_simple.csv", "regression")
    content = tex.read_text(encoding="utf-8")
    mutated = content.replace("\\sym{***}", "", 1)
    assert mutated != content
    tex.write_text(mutated, encoding="utf-8")
    passed, failures, _ = verify(tex)
    assert not passed


def test_swapped_se_value_is_caught(tmp_path: Path) -> None:
    tex = _convert(tmp_path, "regression_simple.csv", "regression")
    content = tex.read_text(encoding="utf-8")
    mutated = content.replace("(0.0457)", "(0.1234)", 1)
    assert mutated != content
    tex.write_text(mutated, encoding="utf-8")
    passed, failures, _ = verify(tex)
    assert not passed


def test_missing_audit_is_caught(tmp_path: Path) -> None:
    tex = _convert(tmp_path, "regression_simple.csv", "regression")
    audit = tex.with_suffix(".audit.json")
    audit.unlink()
    passed, failures, _ = verify(tex)
    assert not passed
    assert any("audit sidecar not found" in f for f in failures)


def test_silently_inserted_value_is_caught(tmp_path: Path) -> None:
    """If a numeric cell exists in the .tex but has no audit entry, that is a violation
    of the IRON RULE (would have allowed silent value insertion)."""
    import json
    tex = _convert(tmp_path, "regression_simple.csv", "regression")
    audit_path = tex.with_suffix(".audit.json")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    # Drop one cell entry from the audit.
    if audit["cells"]:
        audit["cells"].pop(0)
    audit_path.write_text(json.dumps(audit), encoding="utf-8")
    passed, failures, _ = verify(tex)
    assert not passed
    assert any("missing from audit" in f for f in failures)
