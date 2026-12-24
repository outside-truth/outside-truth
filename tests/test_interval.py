"""The exact (Clopper-Pearson) interval, held to its definition and to closed forms."""

import math

import pytest

from outside_truth.interval import clopper_pearson


def at_least(k, n, p):
    return math.fsum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


@pytest.mark.parametrize("n", [1, 5, 6, 100])
def test_no_errors_still_leaves_an_upper_bound(n):
    low, high = clopper_pearson(0, n)
    assert low == 0.0
    assert high == pytest.approx(1 - 0.025 ** (1 / n), abs=1e-12)


def test_all_wrong_mirrors_none_wrong():
    low, high = clopper_pearson(6, 6)
    assert high == 1.0
    assert low == pytest.approx(0.025 ** (1 / 6), abs=1e-12)


@pytest.mark.parametrize(("k", "n"), [(1, 6), (1, 10), (7, 20), (150, 300)])
def test_each_bound_leaves_two_and_a_half_percent(k, n):
    low, high = clopper_pearson(k, n)
    assert at_least(k, n, low) == pytest.approx(0.025, abs=1e-9)
    assert 1 - at_least(k + 1, n, high) == pytest.approx(0.025, abs=1e-9)


def test_many_cases_do_not_overflow():
    low, high = clopper_pearson(1583, 175500)
    assert 0 < low < 1583 / 175500 < high < 0.01


@pytest.mark.parametrize(("k", "n"), [(0, 0), (-1, 5), (6, 5)])
def test_counts_that_make_no_sense_are_refused(k, n):
    with pytest.raises(ValueError):
        clopper_pearson(k, n)
