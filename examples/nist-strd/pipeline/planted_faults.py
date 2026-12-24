"""PLANTED FAULTS. This code is wrong on purpose, to show what the check catches.

Nobody made these mistakes by accident here, and nothing outside this example uses them.
"""

import math


def standard_deviation(x: list[float]) -> float:
    """PLANTED: the one-pass textbook formula, which cancels when the mean dwarfs the spread.

    On NIST's NumAcc4 the plain formula gives a negative variance, and the square root would stop
    the program: a loud failure, which needs no outside truth. The `max` makes it quiet. It looks
    like a sensible guard, and it turns the failure into a standard deviation of exactly 0.
    """
    n, total, squares = 0, 0.0, 0.0
    for v in x:
        n, total, squares = n + 1, total + v, squares + v * v
    return math.sqrt(max((squares - total * total / n) / (n - 1), 0.0))


def rows_without_end_check(lines: list[str]) -> list[str]:
    """PLANTED: takes whatever rows there are and never asks whether the table is whole."""
    return [line for line in lines if not line.startswith("#end")]
