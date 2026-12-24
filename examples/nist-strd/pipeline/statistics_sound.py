"""The statistics, written to keep their precision."""

import itertools
import math


def mean(x: list[float]) -> float:
    return math.fsum(x) / len(x)


def standard_deviation(x: list[float]) -> float:
    """Two passes: the mean first, then the squared distances from it."""
    m = mean(x)
    return math.sqrt(math.fsum((v - m) ** 2 for v in x) / (len(x) - 1))


def autocorrelation(x: list[float]) -> float:
    """At lag 1."""
    m = mean(x)
    d = [v - m for v in x]
    return math.fsum(a * b for a, b in itertools.pairwise(d)) / math.fsum(a * a for a in d)


def regression(x: list[list[float]], y: list[float]) -> dict[str, float | list[float]]:
    """Least squares with an intercept, by Householder QR rather than the normal equations."""
    a = [[1.0, *row] for row in x]
    b = list(y)
    n, p = len(a), len(a[0])
    for k in range(p):
        norm = math.hypot(*(a[i][k] for i in range(k, n)))
        alpha = -math.copysign(norm, a[k][k])
        v = [a[i][k] for i in range(k, n)]
        v[0] -= alpha
        square = math.fsum(e * e for e in v)
        for j in range(k, p):
            t = 2 * math.fsum(v[i] * a[k + i][j] for i in range(n - k)) / square
            for i in range(n - k):
                a[k + i][j] -= t * v[i]
        t = 2 * math.fsum(v[i] * b[k + i] for i in range(n - k)) / square
        for i in range(n - k):
            b[k + i] -= t * v[i]

    def solve(right: list[float]) -> list[float]:
        out = [0.0] * p
        for i in reversed(range(p)):
            known = math.fsum(a[i][j] * out[j] for j in range(i + 1, p))
            out[i] = (right[i] - known) / a[i][i]
        return out

    residual = math.fsum(e * e for e in b[p:])
    sd = math.sqrt(residual / (n - p))
    inverse = [solve([float(i == j) for i in range(p)]) for j in range(p)]
    m = mean(y)
    return {
        "coefficients": solve(b),
        "standard_errors": [
            sd * math.sqrt(math.fsum(column[i] ** 2 for column in inverse)) for i in range(p)
        ],
        "residual_sd": sd,
        "r_squared": 1 - residual / math.fsum((v - m) ** 2 for v in y),
    }
