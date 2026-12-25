"""The worked example. The runs on NIST's files are skipped until `outside-truth fetch` ran."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from outside_truth.cli import main

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
needs_nist = pytest.mark.skipif(
    not (HERE / "data" / "Longley.dat").is_file(),
    reason="NIST's files are not here: run `outside-truth fetch examples/nist-strd/truth.toml`",
)

# Invented numbers in the layout of a StRD univariate file; not a NIST dataset.
INVENTED = """File Format:   ASCII
               Certified Values: lines 5 to    7     (=    3)
               Data            : lines 10 to 12     (= 3)

Sample Mean                                ybar:   2.0 (exact)
Sample Standard Deviation (denom. = n-1)      s:   1.0        (exact)
Sample Autocorrelation Coefficient (lag 1) r(1):   -0.5E+00     (exact)

Data: Y
  1.0
  2.0
  3.0
"""


def test_the_reader_splits_the_answers_from_the_data(tmp_path):
    sys.path.insert(0, str(HERE))
    from read_strd import univariate

    path = tmp_path / "Invented.dat"
    path.write_text(INVENTED, newline="\r\n")
    answers, rows = univariate(path, "invented")
    assert answers == {
        "invented.mean": 2.0,
        "invented.sd": 1.0,
        "invented.autocorrelation": -0.5,
    }
    assert rows == [["y"], ["1.0"], ["2.0"], ["3.0"]]


@needs_nist
def test_the_reader_reads_every_certified_value_it_should(tmp_path):
    (tmp_path / "inputs").mkdir()
    command = ["read_strd.py", "data", tmp_path / "cases.json", tmp_path / "inputs"]
    subprocess.run([sys.executable, *map(str, command)], cwd=HERE, check=True)
    cases = json.loads((tmp_path / "cases.json").read_text())
    assert len(cases) == 22
    # Copied from the files by a coding agent.
    assert cases["pidigits.sd"] == 2.86733906028871
    assert cases["numacc4.autocorrelation"] == -0.999
    assert cases["longley.coefficient.b2"] == -0.0358191792925910
    assert cases["longley.standard_error.b6"] == 455.478499142212
    assert cases["longley.r_squared"] == 0.995479004577296
    lines = {p.name: len(p.read_text().splitlines()) for p in (tmp_path / "inputs").iterdir()}
    assert lines == {"longley.csv": 17, "numacc4.csv": 1002, "pidigits.csv": 5001}


def measured(tmp_path, *args):
    report = tmp_path / f"{len(args)}.report.json"  # One for each part
    status = main(["measure", str(TRUTH), "--report", str(report), *args])
    return status, json.loads(report.read_text())


@needs_nist
def test_the_sound_pipeline_agrees_with_nist(tmp_path):
    status, report = measured(tmp_path, "--pipeline", "sound")
    assert status == 0
    assert any(row["measured"] for row in report["classes"])
    assert any(not row["measured"] for row in report["classes"])
    assert measured(tmp_path, "--pipeline", "sound", "--held-out")[0] == 0


@needs_nist
def test_the_planted_variance_is_caught(tmp_path):
    status, report = measured(tmp_path, "--pipeline", "planted-variance")
    assert status == 1
    assert report["wrong"] == [{"case": "numacc4.sd", "expected": 0.1, "got": 0.0}]


@needs_nist
def test_a_cut_table_is_reported_only_with_the_end_check(capsys):
    assert main(["break", str(TRUTH), "--pipeline", "sound"]) == 0
    assert "NOT REPORTED" not in capsys.readouterr().out
    assert main(["break", str(TRUTH), "--pipeline", "planted-no-end-check"]) == 1
    assert "NOT REPORTED" in capsys.readouterr().out
