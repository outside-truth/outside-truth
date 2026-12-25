"""The example on Optiland. The two runs of its releases are skipped without the packages.

They use uv's cache only, so that the tests never download anything.
"""

import csv
import json
from fractions import Fraction
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
REAL_COLOUR = "colour, three real lenses"
REAL_SUMS = "S1 to S5, three real lenses"
FAR = "colour, thin lens, distant object"
NEAR = "colour, thin lens, near object"


@pytest.fixture
def reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import read_reported_values

    return read_reported_values


@pytest.fixture
def releases(monkeypatch):
    """Both releases of Optiland and what they run with, from uv's cache."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once to get them ({error})")


def test_the_two_commercial_programs_agree_in_value_and_after_our_change_of_sign(reader):
    path = HERE / "truth" / "reported_values.csv"
    answers = reader.reported(path)
    with path.open(newline="") as f:
        code_v = {f"{r['lens']}.{r['quantity']}": float(r["code_v"]) for r in csv.DictReader(f)}
    assert len(answers) == 21
    # The largest gap, 0.34%, is a glass that CODE V lacks. The rest is the last printed digit.
    glass = "cooke.axial"
    assert code_v.pop(glass) == pytest.approx(answers.pop(glass), rel=4e-3)
    assert code_v == pytest.approx(answers, rel=0, abs=3.1e-6)


def focus(r1, r2, index: Fraction, distance: float | None) -> Fraction:
    """Where a thin lens images the axial point, exactly."""
    curvature = sum(sign / Fraction(r) for sign, r in ((1, r1), (-1, r2)) if r)
    return 1 / ((index - 1) * curvature - (1 / Fraction(distance) if distance else 0))


def test_the_formula_is_the_shift_of_focus_between_two_nearly_equal_colours(reader):
    # Third-order colour is a first derivative, so the indices are brought together here and the
    # shift is scaled up. No formula for it is used: only the thin lens equation, twice.
    closer = 10**6
    for r1, r2, n, blue, red, near in reader.THIN_LENSES.values():
        middle, step = Fraction(str(n)), Fraction(str(blue)) - Fraction(str(red))
        for distance in None, near:
            ends = [focus(r1, r2, middle + s * step / closer / 2, distance) for s in (1, -1)]
            shift = float((ends[0] - ends[1]) * closer)
            expected = reader.thin_lens_colour(r1, r2, n, blue, red, distance)
            assert expected == pytest.approx(shift, rel=1e-9)


def test_two_thin_lenses_by_hand(reader):
    r1, r2, *glass, near = reader.THIN_LENSES["crown-equiconvex"]
    # f = 100 mm and V = 50, so -100/50; an object at 2f has its image at 2f, so -200*200/(100*50).
    assert reader.thin_lens_colour(r1, r2, *glass, None) == pytest.approx(-2)
    assert reader.thin_lens_colour(r1, r2, *glass, near) == pytest.approx(-8)


def measured(tmp_path, pipeline):
    path = tmp_path / "r.report.json"
    status = main(["measure", str(TRUTH), "--report", str(path), "--pipeline", pipeline])
    report = json.loads(path.read_text())
    return status, {row["class"]: (row["errors"], row["cases"]) for row in report["classes"]}


def test_release_0_6_1_is_wrong_in_colour_only(releases, tmp_path):
    status, errors = measured(tmp_path, "optiland-0-6-1")
    assert status == 1
    assert errors == {REAL_COLOUR: (6, 6), REAL_SUMS: (0, 15), FAR: (0, 5), NEAR: (5, 5)}


def test_release_0_6_3_agrees_everywhere(releases, tmp_path):
    status, errors = measured(tmp_path, "optiland-0-6-3")
    assert status == 0
    assert errors == {REAL_COLOUR: (0, 6), REAL_SUMS: (0, 15), FAR: (0, 5), NEAR: (0, 5)}
