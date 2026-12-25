"""When an answer counts as right."""

from types import SimpleNamespace

import pytest

from outside_truth.scoring import right


@pytest.mark.parametrize(
    ("expected", "got", "agrees"),
    [
        # The tolerance is a millionth of the expected value, either way.
        (8.0, 8.000007, True),
        (8.0, 8.000009, False),
        (8.0, 7.999991, False),
        (-8.0, -8.000007, True),
        (8, 8.0, True),
        # What is not a number must be equal and of the same type.
        ("a", "a", True),
        ("a", "b", False),
        (1, True, False),
        (True, 1, False),
    ],
)
def test_the_relative_tolerance_and_equality(expected, got, agrees):
    tolerance = SimpleNamespace(relative_tolerance=1e-6, absolute_tolerance=0.0)
    assert right(expected, got, tolerance) == agrees


@pytest.mark.parametrize(("got", "agrees"), [(8.000009, True), (8.000011, False)])
def test_the_wider_of_the_two_tolerances_holds(got, agrees):
    tolerance = SimpleNamespace(relative_tolerance=1e-6, absolute_tolerance=1e-5)
    assert right(8.0, got, tolerance) == agrees
