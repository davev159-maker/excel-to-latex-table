"""Test the p-value -> stars transformation utility."""
import csv
import sys
from pathlib import Path

from transform_pvalues import stars_for_p


def test_threshold_boundaries() -> None:
    t = (0.10, 0.05, 0.01)
    assert stars_for_p(0.009, t) == "***"
    assert stars_for_p(0.01, t) == "**"   # 0.01 is NOT < 0.01
    assert stars_for_p(0.011, t) == "**"
    assert stars_for_p(0.049, t) == "**"
    assert stars_for_p(0.05, t) == "*"
    assert stars_for_p(0.099, t) == "*"
    assert stars_for_p(0.10, t) == ""
    assert stars_for_p(0.5, t) == ""


def test_zero_pvalue_yields_three_stars() -> None:
    assert stars_for_p(0.0, (0.10, 0.05, 0.01)) == "***"


def test_custom_thresholds() -> None:
    t = (0.05, 0.01, 0.001)
    assert stars_for_p(0.0005, t) == "***"
    assert stars_for_p(0.005, t) == "**"
    assert stars_for_p(0.02, t) == "*"
    assert stars_for_p(0.06, t) == ""
