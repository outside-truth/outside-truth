"""Derive partial correlations from NIST's certified regressions, and split off the bare data.

NIST does not print partial correlations. It certifies, for each coefficient of a regression, the
estimate b and its standard error s, and the residual degrees of freedom d. The partial correlation
of the response y and the predictor x, given the other predictors, then follows exactly:

    t = b / s        r = t / sqrt(t*t + d)

Proof. Let u and v be what is left of y and of x after each is regressed on the other predictors
and a constant. The partial correlation is r = u.v / sqrt(u.u * v.v), by definition. By the
Frisch-Waugh-Lovell theorem b = u.v / v.v, and the residual sum of squares of the full regression
is u.u - (u.v)^2 / v.v = u.u * (1 - r^2). So s^2 = u.u * (1 - r^2) / (d * v.v), and
t^2 = b^2 / s^2 = d * r^2 / (1 - r^2). Solve for r; its sign is that of b.

Rounding. b and s are printed with about 15 significant digits, d is a whole number, and nothing is
subtracted, so r keeps about 14 significant digits however small it is.

The constant's coefficient is left out: a constant has no correlation with anything.

`longley_base_units` is Longley again, with six columns multiplied by a power of ten. That is this
example's step, not NIST's. It multiplies b and s by the same factor, so t and r stay as they are.

Usage: read_partial_correlations.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER
"""

import csv
import json
import math
import re
import sys
from pathlib import Path

DATASETS = ["Longley", "Wampler3", "Wampler4", "Wampler5"]
NUMBER = r"(-?[\d.]+(?:E[-+]?\d+)?)"
# From thousands of people and millions of dollars to people and dollars. NIST's file does not name
# the units: we read them from the size of the numbers. The answers do not depend on that reading.
BASE_UNITS = {"y": 10**3, "x2": 10**6, "x3": 10**3, "x4": 10**3, "x5": 10**3}


def partial_correlation(estimate: float, error: float, residual_df: int) -> float:
    t = estimate / error
    return t / math.sqrt(t * t + residual_df)


def certified(text: str) -> tuple[dict[int, tuple[float, float]], int]:
    """Each coefficient's estimate and standard error, and the residual degrees of freedom."""
    rows = re.findall(rf"^\s+B(\d)\s+{NUMBER}\s+{NUMBER}\s*$", text, re.M)
    parameters = int(re.search(r"^\s+(\d+) Parameters", text, re.M)[1])
    if [int(i) for i, _, _ in rows] != list(range(parameters)):
        raise SystemExit(f"found {len(rows)} coefficients, expected {parameters}")
    residual_df = re.findall(r"^Residual\s+(\d+)\s", text, re.M)
    if len(residual_df) != 1:
        raise SystemExit("the residual degrees of freedom are not there exactly once")
    return {int(i): (float(b), float(s)) for i, b, s in rows}, int(residual_df[0])


def data(text: str) -> list[list[str]]:
    """The response and the predictors, from the lines that the file's own header gives."""
    first, last = map(int, re.search(r"Data\s+\(lines (\d+) to (\d+)\)", text).groups())
    return [line.split() for line in text.splitlines()[first - 1 : last]]


def read(path: Path) -> tuple[dict[str, float], list[list[str]]]:
    """The partial correlation per predictor (x5 is the fifth, or the fifth power), and the data."""
    text = path.read_text(encoding="ascii")
    coefficients, residual_df = certified(text)
    answers = {
        f"x{i}": partial_correlation(b, s, residual_df)
        for i, (b, s) in coefficients.items()
        if i > 0
    }
    rows = data(text)
    names = ["x"] if len(rows[0]) == 2 else [f"x{i}" for i in range(1, len(rows[0]))]
    return answers, [["y", *names], *rows]


def in_base_units(rows: list[list[str]]) -> list[list[str]]:
    header, *body = rows
    factors = [BASE_UNITS.get(name, 1) for name in header]
    scaled = [
        [value if f == 1 else str(int(value) * f) for value, f in zip(row, factors, strict=True)]
        for row in body
    ]
    return [header, *scaled]


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:])
    found = {name.lower(): read(truth / f"{name}.dat") for name in DATASETS}
    answers, rows = found["longley"]
    found["longley_base_units"] = answers, in_base_units(rows)
    for name, (_, rows) in found.items():
        with (inputs / f"{name}.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    flat = {f"{name}.{x}": r for name, (answers, _) in found.items() for x, r in answers.items()}
    cases.write_text(json.dumps(flat, indent=1))


if __name__ == "__main__":
    main()
