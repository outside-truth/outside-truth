"""The colour example. Its runs are skipped without the published pairs or without the packages.

The runs keep uv offline, so they use the packages only if an earlier `outside-truth measure` left
them in uv's cache.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from outside_truth.cli import main
from outside_truth.declaration import load
from outside_truth.running import fill

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
OLD, FIXED = "blessed-1-52-0", "blessed-1-53-0"
needs_pairs = pytest.mark.skipif(
    not (HERE / "data" / "ciede2000testdata.txt").is_file(),
    reason="the pairs are not here: run `outside-truth fetch examples/ciede2000/truth.toml`",
)

# What blessed 1.52's own tests ask of the colour distances, on the same colours.
OWN_TESTS = """
from blessed.color import dist_cie2000 as distance
for colour in [(0, 0, 0), (255, 255, 255), (55, 234, 102)]:
    assert distance(colour, colour) == 0
for one, other in [
    ((0, 0, 0), (0, 0, 1)),
    ((25, 30, 4), (4, 30, 25)),
    ((200, 200, 200), (100, 100, 101)),
]:
    assert distance(one, other) > 0
"""


@pytest.fixture
def packages(monkeypatch):
    """Each version's command that names its packages, once both are known to work offline."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    tools = load(TRUTH).tools
    commands = {name: fill(tools[name], {"python": sys.executable}) for name in (OLD, FIXED)}
    for name, command in commands.items():
        try:
            subprocess.run(command, cwd=HERE, check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            run = f"outside-truth measure examples/ciede2000/truth.toml --pipeline {name}"
            pytest.skip(f"{name} is not in uv's cache, or uv is missing: run `{run}`")
    return commands


def test_the_reader_keeps_the_differences_from_the_pipeline():
    sys.path.insert(0, str(HERE))
    from read_pairs import split

    # Invented numbers in the layout of the file; not a published pair.
    answers, table = split("1.0\t2.0\t3.0\t4.0\t5.0\t6.0\t0.1234\n\n")
    assert answers == {"pair-01": 0.1234}
    assert table == ["pair,L1,a1,b1,L2,a2,b2", "pair-01,1.0,2.0,3.0,4.0,5.0,6.0"]
    with pytest.raises(SystemExit, match="pair 1 has 6 columns"):
        split("1 2 3 4 5 6")


def test_the_last_step_takes_roots_and_refuses_a_cut_table(tmp_path):
    table, results = tmp_path / "squared.csv", tmp_path / "results.json"
    command = [sys.executable, "pipeline/differences.py", str(table), str(results)]
    table.write_text("a,4.0\nb,0.25\n#end,2\n")
    subprocess.run(command, cwd=HERE, check=True)
    assert json.loads(results.read_text()) == {"a": 2.0, "b": 0.5}
    table.write_text("a,4.0\n")
    done = subprocess.run(command, cwd=HERE, capture_output=True, text=True)
    assert done.returncode == 1
    assert "cut short" in done.stderr


@needs_pairs
def test_the_reader_reads_every_pair(tmp_path):
    (tmp_path / "inputs").mkdir()
    command = ["read_pairs.py", "data", tmp_path / "cases.json", tmp_path / "inputs"]
    subprocess.run([sys.executable, *map(str, command)], cwd=HERE, check=True)
    cases = json.loads((tmp_path / "cases.json").read_text())
    assert len(cases) == 34
    # Copied from the file by a coding agent.
    assert (cases["pair-01"], cases["pair-19"], cases["pair-34"]) == (2.0425, 31.9030, 0.9082)
    table = (tmp_path / "inputs" / "pairs.csv").read_text().splitlines()
    assert table[34] == "pair-34,2.0776,0.0795,-1.1350,0.9033,-0.0636,-0.5514"


def wrong(tmp_path, pipeline, *part):
    """The exit status, and errors out of cases for each class with cases in this part."""
    path = tmp_path / f"{len(part)}.report.json"  # One for each part
    status = main(["measure", str(TRUTH), "--report", str(path), "--pipeline", pipeline, *part])
    rows = json.loads(path.read_text())["classes"]
    return status, [(row["errors"], row["cases"]) for row in rows if row["cases"]]


@needs_pairs
def test_the_old_version_is_wrong_and_the_fixed_one_is_right(tmp_path, packages):
    assert wrong(tmp_path, OLD) == (1, [(6, 6), (10, 10), (4, 4), (4, 4)])
    assert wrong(tmp_path, OLD, "--held-out") == (1, [(10, 10)])
    assert wrong(tmp_path, FIXED) == (0, [(0, 6), (0, 10), (0, 4), (0, 4)])
    assert wrong(tmp_path, FIXED, "--held-out") == (0, [(0, 10)])


def test_both_versions_pass_what_the_old_tests_asked(packages):
    for command in packages.values():
        subprocess.run([*command[:-1], "-c", OWN_TESTS], cwd=HERE, check=True)


@needs_pairs
def test_a_cut_table_is_reported(capsys, packages):
    assert main(["break", str(TRUTH), "--pipeline", OLD]) == 0
    assert "reported as a failure" in capsys.readouterr().out
