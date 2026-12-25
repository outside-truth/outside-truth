"""Ordinary tests of the statistics on easy numbers. The sound code and the planted fault BOTH pass.

A coding agent wrote them for this example, to be the kind of test that misses the fault. They are
not evidence about the tests that an agent writes when nobody asks for easy ones.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "pipeline"))

import planted_faults
import statistics_sound as sound

BOTH = pytest.mark.parametrize(
    "deviation", [sound.standard_deviation, planted_faults.standard_deviation]
)


@BOTH
def test_one_to_five(deviation):
    assert deviation([1, 2, 3, 4, 5]) == pytest.approx(1.5811388300841898)


@BOTH
def test_equal_values_do_not_vary(deviation):
    assert deviation([7.0] * 10) == 0.0


@BOTH
def test_small_decimals(deviation):
    assert deviation([0.1, 0.2, 0.3, 0.4]) == pytest.approx(0.12909944487358055)


@BOTH
def test_negative_numbers(deviation):
    assert deviation([-2.0, 0.0, 2.0]) == pytest.approx(2.0)


def test_mean_and_autocorrelation():
    assert sound.mean([1, 2, 3, 4]) == 2.5
    assert sound.autocorrelation([1, -1, 1, -1]) == pytest.approx(-0.75)


def test_regression_on_a_line_with_known_noise():
    # y = 1 + 2x with residuals +1, -1, -1, +1: the fit keeps the line.
    fit = sound.regression([[0], [1], [2], [3]], [2, 2, 4, 8])
    assert fit["coefficients"] == pytest.approx([1.0, 2.0])
    assert fit["residual_sd"] == pytest.approx(2**0.5)
    assert fit["standard_errors"] == pytest.approx([(2 * 0.7) ** 0.5, 0.4**0.5])
    assert fit["r_squared"] == pytest.approx(20 / 24)
