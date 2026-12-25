"""The unit example. What needs NIST's PDF or the packages is skipped without them.

The runs of the packages use uv's cache only, so that the tests never download anything.
"""

import csv
import json
import math
from fractions import Fraction as F
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
needs_nist = pytest.mark.skipif(
    not (HERE / "data" / "nistspecialpublication811e2008.pdf").is_file(),
    reason="NIST's PDF is not here: run `outside-truth fetch examples/unit-conversions/truth.toml`",
)

GRAVITY, INCH, POUND = F("9.80665"), F("0.0254"), F("0.45359237")
# NIST's factors for the units that a package gets wrong, from definitions and without its table.
# Conventional mercury has 13 595.1 kilograms per cubic meter, and conventional water 1000.
FROM_DEFINITIONS = {
    "foot_survey": F(1200, 3937),
    "point_computer": INCH / 72,
    "point_printers": F("0.013837") * INCH,
    "pound_troy": 5760 * POUND / 7000,
    "ton_force": 2000 * POUND * GRAVITY,
    "foot_of_mercury": 12 * INCH * F("13595.1") * GRAVITY,
    "foot_of_water": 12 * INCH * 1000 * GRAVITY,
    "free_fall_standard": GRAVITY,
    "gal": F(1, 100),
    "rankine_interval": F(5, 9),
    "torr": F(101325, 760),
    "debye": F(1, 10**21) / 299792458,
}


@pytest.fixture
def reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import read_sp811

    return read_sp811


@pytest.fixture
def packages(monkeypatch):
    """All four packages, from uv's cache."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once to get them ({error})")


def test_a_page_is_read_in_the_order_it_is_printed(reader):
    # An invented row, in the way the PDF writes its text.
    stream = rb"/TT0 1 Tf [(sm)-3(oot \(st\))] TJ (....meter) Tj [(...1.70)]TJ (18 E)Tj"
    stream += b" /C2_0 1 Tf <00ED>Tj /TT0 1 Tf (01)Tj"
    assert reader.page_text(stream) == "smoot(st)....meter...1.7018E-01"


def test_every_unit_has_one_row_and_every_name_a_unit():
    with (HERE / "units.csv").open(newline="", encoding="utf-8") as f:
        units = [row["unit"] for row in csv.DictReader(f)]
    assert len(units) == len(set(units)) == 156
    files = sorted((HERE / "names").glob("*.csv"))
    assert len(files) == 4
    for path in files:
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))[1:]
        # In the order of units.csv, each once; a unit without a name says why.
        assert [unit for unit in units if unit in {row[0] for row in rows}] == [r[0] for r in rows]
        assert all(name or note for _, name, note in rows)


@needs_nist
def test_the_reader_finds_what_the_table_prints(reader):
    pdf = (HERE / "data" / reader.PDF).read_bytes()
    rows = reader.table(pdf)
    assert (rows[0], rows[-1]) == (
        ("abampere", "ampere(A)", "1.0E+01"),
        ("year(tropical)", "second(s)", "3.155693E+07"),
    )
    found = {unit: float(factor) for unit, factor in reader.factors(rows).items()}
    # Copied from the PDF by a coding agent.
    assert found["foot_of_mercury"] == 40636.66
    assert found["foot_of_water"] == 2989.067
    assert found["mile_per_hour"] == 0.44704
    assert found["point_printers"] == 0.0003514598


@needs_nist
def test_the_disputed_factors_follow_from_definitions(reader):
    rows = reader.table((HERE / "data" / reader.PDF).read_bytes())
    found = reader.factors(rows)
    for unit, exact in FROM_DEFINITIONS.items():
        assert math.isclose(float(found[unit]), exact, rel_tol=5e-7), unit


@needs_nist
def test_what_the_four_packages_answer(packages, tmp_path):
    path = tmp_path / "r.report.json"
    assert main(["measure", str(TRUTH), "--report", str(path)]) == 1
    report = json.loads(path.read_text())
    cases = {row["class"]: row["cases"] for row in report["classes"]}
    answers = {row["case"]: row["got"] for row in report["wrong"]}
    assert sum(cases.values()) == 117 + 71 + 143 + 51
    assert min(cases.values()) >= 5
    refused = {case for case, got in answers.items() if isinstance(got, str)}
    assert refused == {
        "unitpy/mass-force-pressure/ton_force",
        "unitpy/other/free_fall_standard",
        "unitpy/other/gal",
    }
    assert {case: got for case, got in answers.items() if case not in refused} == {
        "unitpy/length/foot_survey": pytest.approx(0.3280833),
        "unitpy/length/point_computer": pytest.approx(0.003527778),
        "unitpy/length/point_printers": pytest.approx(0.003514598),
        "unitpy/mass-force-pressure/pound_troy": pytest.approx(0.03732417),
        "unitpy/mass-force-pressure/foot_of_mercury": pytest.approx(40.63666),
        "unitpy/mass-force-pressure/foot_of_water": pytest.approx(2.989067),
        "unitpy/other/rankine_interval": pytest.approx(1.8),
        "dimtensor/mass-force-pressure/torr": pytest.approx(133.322),
        "pint/energy-power-time/therm_ec": pytest.approx(105505600),
        "astropy/energy-power-time/horsepower_electric": pytest.approx(745.69987),
        "astropy/other/debye": pytest.approx(1e-29 / 3, abs=0),
    }


@needs_nist
def test_a_cut_answer_file_is_reported(packages, capsys):
    assert main(["break", str(TRUTH)]) == 0
    assert "NOT REPORTED" not in capsys.readouterr().out
