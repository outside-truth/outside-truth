"""The example on the Census Bureau's table. What needs its files or PyPUMS is skipped without them.

The runs of PyPUMS use uv's cache only, so that the tests never download anything.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.breaking import cut_short
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
ESTIMATES = ("person estimates", "housing estimates")
needs_census = pytest.mark.skipif(
    not all((HERE / "data" / f.path).is_file() for f in load(TRUTH).files),
    reason="the Census Bureau's files are not here: "
    "run `outside-truth fetch examples/census-pums/truth.toml`",
)


@pytest.fixture
def step(monkeypatch):
    monkeypatch.syspath_prepend(HERE / "pipeline")
    import select_records

    return select_records


@pytest.fixture
def pypums(monkeypatch):
    """PyPUMS and what it runs with, from uv's cache."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once to get them ({error})")


def true_names(characteristics, record):
    return [name for name, has in characteristics.items() if has(record)]


def test_every_person_has_one_age_group_one_sex_and_one_place(step):
    # Invented records, one for each age that the data dictionary allows.
    for years in range(100):
        record = {"AGEP": f"{years:02}", "SEX": "1", "RELSHIPP": "38"}
        names = true_names(step.CHARACTERISTICS["person"], record)
        (group,) = (name for name in names if name.startswith("Age"))
        first, last = group.removeprefix("Age ").replace(" and over", "-99").split("-")
        assert int(first) <= years <= int(last)
        assert [name for name in names if name != group] == [
            "Total population",
            "GQ population (RELSHIPP=37-38)",
            "GQ noninstitutional population (RELSHIPP=38)",
            "Total males (SEX=1)",
        ]


@pytest.mark.parametrize(
    "record, expected",
    [
        (("1", "2", "3", ""), ["Total occupied", "Renter", "Rented for cash"]),
        (("1", "0", "", "4"), ["Total vacant", "All Other Vacant"]),
        # A placeholder for group quarters: one person, no tenure, no vacancy.
        (("2", "1", "", ""), []),
    ],
)
def test_blanks_are_not_codes_and_group_quarters_are_not_housing_units(step, record, expected):
    record = dict(zip(("TYPEHUGQ", "NP", "TEN", "VACS"), record, strict=True))
    names = true_names(step.CHARACTERISTICS["housing"], record)
    expected = ["Total housing units"] * bool(expected) + expected
    assert len(names) == len(expected)
    assert all(name.startswith(start) for name, start in zip(names, expected, strict=True))


@pytest.fixture
def inputs(tmp_path):
    """What the reader gives the pipeline, and the expected answers beside it."""
    folder = tmp_path / "inputs"
    folder.mkdir()
    command = [sys.executable, "read_pums.py", "data", tmp_path / "cases.json", folder]
    subprocess.run(command, cwd=HERE, check=True)
    return folder


@needs_census
def test_the_reader_keeps_the_answers_from_the_pipeline(inputs, tmp_path):
    cases = json.loads((tmp_path / "cases.json").read_text())
    assert len(cases) == 128
    # Read by eye from the table.
    assert cases["wyoming.person.estimate.Total population"] == 587618
    assert cases["wyoming.housing.standard_error.For rent (VACS=1)"] == 627
    assert cases["vermont.housing.estimate.No cash rent (TEN=4)"] == 3782
    microdata = {f"csv_{kind}{state}.zip" for kind in "hp" for state in ("vt", "wy")}
    assert {path.name for path in inputs.iterdir()} == microdata | {"record_counts.json"}
    assert json.loads((inputs / "record_counts.json").read_text()) == {
        "vermont.housing": 3875,
        "vermont.person": 6938,
        "wyoming.housing": 3024,
        "wyoming.person": 6199,
    }


def measured(tmp_path, *args):
    path = tmp_path / "r.report.json"
    status = main(["measure", str(TRUTH), "--report", str(path), *args])
    rows = json.loads(path.read_text())["classes"]
    return status, {row["class"]: (row["errors"], row["cases"]) for row in rows}


@needs_census
@pytest.mark.parametrize("part", [[], ["--held-out"]])
def test_pypums_agrees_with_the_bureau(pypums, tmp_path, part):
    status, errors = measured(tmp_path, "--pipeline", "sound", *part)
    assert status == 0
    assert [*errors.values()] == [(0, 20), (0, 20), (0, 12), (0, 12)]


@needs_census
@pytest.mark.parametrize("part", [[], ["--held-out"]])
def test_the_planted_scale_spoils_the_standard_errors_only(pypums, tmp_path, part):
    status, errors = measured(tmp_path, "--pipeline", "planted-scale", *part)
    assert status == 1
    assert [errors.pop(name) for name in ESTIMATES] == [(0, 20), (0, 12)]
    assert [*errors.values()] == [(17, 20), (12, 12)]


@needs_census
def test_a_cut_table_is_reported_only_by_the_count_check(pypums, capsys):
    assert main(["break", str(TRUTH), "--pipeline", "planted-no-count-check"]) == 1
    assert "NOT REPORTED" in capsys.readouterr().out
    assert main(["break", str(TRUTH), "--pipeline", "sound"]) == 0
    assert "records, the Bureau published" in capsys.readouterr().out


@needs_census
def test_half_a_table_still_looks_like_a_state(pypums, inputs, tmp_path):
    """The figures that the README gives for the cut table."""
    table, results = tmp_path / "table.csv", tmp_path / "half.json"
    subprocess.run([sys.executable, "pipeline/select_records.py", inputs, table], cwd=HERE)
    cut_short(table, tmp_path)
    *python, _ = load(TRUTH).tools["pypums 0.3.1 and what it runs with"]
    command = [*python, "pipeline/estimate.py", table, inputs / "record_counts.json", results]
    subprocess.run([*command, "--planted-no-count-check"], cwd=HERE, check=True)
    whole, half = json.loads((tmp_path / "cases.json").read_text()), json.loads(results.read_text())

    def figures(answers):
        people = answers["wyoming.person.estimate.Total population"]
        men = answers["wyoming.person.estimate.Total males (SEX=1)"]
        homes = answers["wyoming.housing.estimate.Total occupied units"]
        owned = answers["wyoming.housing.estimate.Owner occupied units (TEN in 1,2)"]
        return people, f"{men / people:.1%}", f"{owned / homes:.1%}"

    assert figures(whole) == (587618, "51.3%", "71.6%")
    assert figures(half) == (275100, "51.5%", "72.8%")
