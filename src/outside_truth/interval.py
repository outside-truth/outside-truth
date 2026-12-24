"""The exact binomial (Clopper-Pearson) interval, without dependencies."""

import math


def _log_term(i: int, n: int, p: float) -> float:
    choose = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
    return choose + i * math.log(p) + (n - i) * math.log1p(-p)


def _at_most(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p), 0 < p < 1."""
    return math.fsum(math.exp(_log_term(i, n, p)) for i in range(k + 1))


def _solve(k: int, n: int, target: float) -> float:
    """The p at which P(X <= k) equals `target`; that probability falls as p grows."""
    low, high = 0.0, 1.0
    while True:
        middle = (low + high) / 2
        if middle in (low, high):
            return middle
        if _at_most(k, n, middle) > target:
            low = middle
        else:
            high = middle


def clopper_pearson(errors: int, cases: int, confidence: float = 0.95) -> tuple[float, float]:
    """The two-sided interval for an error rate, given `errors` out of `cases`."""
    if not 0 <= errors <= cases or cases == 0:
        raise ValueError(f"{errors} errors out of {cases} cases")
    tail = (1 - confidence) / 2
    low = 0.0 if errors == 0 else _solve(errors - 1, cases, 1 - tail)
    high = 1.0 if errors == cases else _solve(errors, cases, tail)
    return low, high
