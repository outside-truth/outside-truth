"""The example on Optiland. The two runs of its releases are skipped without the packages.

They use uv's cache only, so that the tests never download anything.
"""

import json
import shutil
import tomllib
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
LENSES = tomllib.loads((HERE / "truth" / "lenses.toml").read_text())


@pytest.fixture
def reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import read_reported_values

    return read_reported_values


@pytest.fixture
def optics(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import paraxial_trace

    return paraxial_trace


@pytest.fixture
def releases(monkeypatch):
    """Both releases of Optiland and what they run with, from uv's cache."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once to get them ({error})")


def test_the_trace_gives_every_reported_value_to_its_last_digit(reader):
    answers = reader.reported(HERE / "truth")
    assert len(answers) == 21
    traced = {case: f"{value:.6f}" for case, value in reader.traced(HERE / "truth").items()}
    assert traced == {case: f"{value:.6f}" for case, value in answers.items()}


def test_a_value_that_the_trace_does_not_confirm_stops_the_reader(reader, monkeypatch, tmp_path):
    folder = shutil.copytree(HERE / "truth", tmp_path / "truth")
    table = folder / "reported_values.csv"
    table.write_text(table.read_text().replace("-0.140017", "-0.140018"))
    monkeypatch.setattr("sys.argv", ["", str(folder), str(tmp_path / "cases.json")])
    with pytest.raises(SystemExit, match=r"gauss\.axial: reported as -0\.140018"):
        reader.main()


def test_a_thin_lens_by_hand(optics):
    # f = 100 mm and an Abbe number of 50, so blue comes to a focus 100 / 50 = 2 mm before red.
    # Formula 3 with these numbers is n * n = 1.5 * 1.5 + 0.015 * w, for w = 1, 0, -1.
    glass = {"formula": 3, "coefficients": [2.25, 0.015, 1]}
    lens = {"surfaces": [[100.0, 0.0, "glass"], [-100.0, 100.0, "air"]], "stop": 1}
    lens |= {"wavelengths": [1.0, 0.0, -1.0], "pupil_diameter": 10.0, "field": 5.0}
    found = optics.aberrations(lens, {"glass": glass})
    assert found["axial"] == pytest.approx(-2, rel=1e-4)
    # The stop is at the lens, so every colour goes straight through its centre.
    assert found["lateral"] == pytest.approx(0, abs=1e-12)


@pytest.mark.parametrize("name", LENSES["lens"])
def test_the_colour_terms_are_near_the_differences_between_blue_and_red_rays(optics, name):
    lens, glasses = LENSES["lens"][name], LENSES["glass"]
    focus, height = [], []
    for n in optics.indices(lens, glasses):
        (y, _, u), (y_chief, _, u_chief) = (path[-1] for path in optics.marginal_and_chief(lens, n))
        focus.append(-y / u)
        height.append(y_chief + u_chief * lens["surfaces"][-1][1])
    found = optics.aberrations(lens, glasses)
    # They are the first order of these differences, so they are near and have the same sign.
    assert found["axial"] == pytest.approx(focus[0] - focus[2], rel=0.1)
    assert found["lateral"] == pytest.approx(height[2] - height[0], rel=0.1)


def measured(tmp_path, pipeline):
    path = tmp_path / "r.report.json"
    status = main(["measure", str(TRUTH), "--report", str(path), "--pipeline", pipeline])
    report = json.loads(path.read_text())
    return status, {row["class"]: (row["errors"], row["cases"]) for row in report["classes"]}


def test_release_0_6_1_is_wrong_in_colour_only(releases, tmp_path):
    status, errors = measured(tmp_path, "optiland-0-6-1")
    assert status == 1
    assert errors == {"colour terms": (6, 6), "S1 to S5": (0, 15)}


def test_release_0_6_3_agrees_everywhere(releases, tmp_path):
    status, errors = measured(tmp_path, "optiland-0-6-3")
    assert status == 0
    assert errors == {"colour terms": (0, 6), "S1 to S5": (0, 15)}
