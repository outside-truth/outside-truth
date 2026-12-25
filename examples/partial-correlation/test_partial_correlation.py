"""The example on a real bug. What needs NIST's files or the two releases is skipped without them.

The runs of pingouin use uv's cache only, so that the tests never download anything.
"""

import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

HERE = Path(__file__).parent
RESCALED = "Longley, rescaled by us to people and dollars"
TRUTH = HERE / "truth.toml"
FETCH = "run `outside-truth fetch examples/partial-correlation/truth.toml`"
needs_nist = pytest.mark.skipif(
    not all((HERE / "data" / f.path).is_file() for f in load(TRUTH).files),
    reason=f"NIST's files are not here: {FETCH}",
)

# Invented numbers in the layout of a StRD regression file; not a NIST dataset.
INVENTED = """File Format:   ASCII
               Certified Values  (lines 6 to 13)
               Data              (lines 16 to 18)
Model:         Linear Class
               3 Parameters (B0,B1,B2)
        B0        7.00000000000000         1.00000000000000
        B1        3.00000000000000         4.00000000000000
        B2       -0.300000000000000E+01    0.400000000000000E+01

Source of Degrees of     Sums of
Variation  Freedom       Squares
Regression    2          5.0
Residual      1          5.0

Data:     y       x1      x2
          1       2       30
          2       3       10
          4       1       20
"""


@pytest.fixture
def reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import read_partial_correlations

    return read_partial_correlations


@pytest.fixture
def releases(monkeypatch):
    """Both releases of pingouin and what they run with, from uv's cache."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once to get them ({error})")


def exact_squares(rows: list[list[str]]) -> list[tuple[Fraction, int]]:
    """Each predictor's squared partial correlation with y, exactly, and its sign.

    From the data alone, through the inverse P of the matrix of centred cross products: the
    partial correlation of the variables i and j given the rest is -P_ij / sqrt(P_ii * P_jj).
    No regression, no certified value and no rounding.
    """
    columns = [[Fraction(value) for value in column] for column in zip(*rows, strict=True)]
    centred = [[value - sum(c) / len(c) for value in c] for c in columns]
    size = len(centred)
    m = [
        [sum(a * b for a, b in zip(u, v, strict=True)) for v in centred]
        + [Fraction(i == j) for j in range(size)]
        for i, u in enumerate(centred)
    ]
    for i in range(size):
        # The matrix is positive definite, so no pivot is 0.
        m[i] = [value / m[i][i] for value in m[i]]
        for j in range(size):
            if j != i:
                m[j] = [a - m[j][i] * b for a, b in zip(m[j], m[i], strict=True)]
    p = [row[size:] for row in m]
    return [(p[0][i] ** 2 / (p[0][0] * p[i][i]), -1 if p[0][i] > 0 else 1) for i in range(1, size)]


def with_powers(rows: list[list[str]]) -> list[list[str]]:
    if len(rows[0]) > 2:
        return rows
    return [[y, *(str(int(x) ** power) for power in range(1, 6))] for y, x in rows]


def test_the_reader_derives_the_answers_and_splits_off_the_data(reader, tmp_path):
    path = tmp_path / "Invented.dat"
    path.write_text(INVENTED, newline="\r\n")
    answers, rows = reader.read(path)
    # t = 3/4 and one residual degree of freedom: r = 0.75 / 1.25.
    assert answers == pytest.approx({"x1": 0.6, "x2": -0.6}, rel=1e-15)
    assert rows == [["y", "x1", "x2"], ["1", "2", "30"], ["2", "3", "10"], ["4", "1", "20"]]


@needs_nist
@pytest.mark.parametrize("name", ["Longley", "Wampler3", "Wampler4", "Wampler5"])
def test_the_derived_values_agree_with_an_exact_computation(reader, name):
    answers, (_, *rows) = reader.read(HERE / "data" / f"{name}.dat")
    exact = [sign * math.sqrt(square) for square, sign in exact_squares(with_powers(rows))]
    assert len(exact) == (6 if name == "Longley" else 5)
    assert list(answers.values()) == pytest.approx(exact, rel=2e-14, abs=0)


@needs_nist
def test_base_units_leave_the_answers_exactly_as_they_are(reader):
    _, rows = reader.read(HERE / "data" / "Longley.dat")
    scaled = reader.in_base_units(rows)
    assert " ".join(rows[1]) == "60323 83.0 234289 2356 1590 107608 1947"
    assert " ".join(scaled[1]) == "60323000 83.0 234289000000 2356000 1590000 107608000 1947"
    assert exact_squares(scaled[1:]) == exact_squares(rows[1:])


def measured(tmp_path, *args):
    path = tmp_path / f"{len(args)}.report.json"  # One for each part
    status = main(["measure", str(TRUTH), "--report", str(path), *args])
    report = json.loads(path.read_text())
    errors = {row["class"]: (row["errors"], row["cases"]) for row in report["classes"]}
    return status, errors, report


@needs_nist
def test_the_release_with_the_bug_is_reported(releases, tmp_path):
    status, errors, report = measured(tmp_path, "--pipeline", "pingouin-0-6-0")
    assert status == 1
    # The smaller errors sit near the tolerance and may differ on another machine.
    assert errors[RESCALED] == (6, 6)
    reversed_signs = [w["case"] for w in report["wrong"] if w["expected"] * w["got"] < 0]
    assert reversed_signs == [f"longley_base_units.{x}" for x in ("x1", "x2", "x6")]
    status, errors, _ = measured(tmp_path, "--pipeline", "pingouin-0-6-0", "--held-out")
    assert status == 1
    assert errors["Wampler5"] == (5, 5)


@needs_nist
def test_the_release_with_the_fix_agrees_with_nist(releases, tmp_path):
    for part in ([], ["--held-out"]):
        status, errors, _ = measured(tmp_path, "--pipeline", "pingouin-0-6-1", *part)
        assert status == 0
        assert not any(wrong for wrong, _ in errors.values())


STATSMODELS = """
import sys
import pandas as pd
import statsmodels.api as sm

table = pd.read_csv(sys.argv[1])
model = sm.OLS(table["y"], sm.add_constant(table.drop(columns="y")))
for fit in model.fit(method="qr"), model.fit():
    print(*(fit.tvalues / (fit.tvalues**2 + fit.df_resid) ** 0.5).iloc[1:])
print("The condition number is large" in fit.summary().as_text())
"""


@needs_nist
def test_statsmodels_default_fails_on_the_rescaled_input_too_but_warns(reader, releases, tmp_path):
    answers, rows = reader.read(HERE / "data" / "Longley.dat")
    table = tmp_path / "table.csv"
    table.write_text("\n".join(map(",".join, reader.in_base_units(rows))))
    *python, _ = load(TRUTH).tools["pingouin 0.6.0 and what it runs with"]
    command = [*python, "-c", STATSMODELS, table]
    done = subprocess.run(command, cwd=HERE, capture_output=True, text=True, check=True)
    by_qr, values, warned = done.stdout.splitlines()
    assert [*map(float, by_qr.split())] == pytest.approx([*answers.values()], rel=0, abs=5e-8)
    pairs = list(zip(answers.values(), map(float, values.split()), strict=True))
    assert all(abs(got - truth) > 5e-8 for truth, got in pairs)
    assert sum(got * truth < 0 for truth, got in pairs) == 2
    assert warned == "True"


@needs_nist
def test_a_cut_table_is_reported(releases, capsys):
    assert main(["break", str(TRUTH), "--pipeline", "pingouin-0-6-0"]) == 0
    assert "reported as a failure" in capsys.readouterr().out
