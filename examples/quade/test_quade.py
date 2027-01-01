"""Only the fetched example needs the reference file or uv's cached packages."""

import csv
import hashlib
import json
import shutil
import subprocess
from itertools import combinations
from pathlib import Path

import pytest

from outside_truth.binding import bind
from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load
from outside_truth.running import read_truth, run_pipeline

HERE = Path(__file__).parent
TRUTH = HERE / "truth.toml"
PIPELINE = "scikit-posthocs-0-20-0"
PAIRS = [f"{a}-{b}" for a, b in combinations("ABCDE", 2)]
PUBLISHED_TOLERANCE = 0.0005000001
FULL_PRECISION_TOLERANCE = 1e-12
needs_reference = pytest.mark.skipif(
    not all((HERE / "data" / f.path).is_file() for f in load(TRUTH).files),
    reason="the handbook is not here: run `outside-truth fetch examples/quade/truth.toml`",
)
needs_r = pytest.mark.skipif(shutil.which("Rscript") is None, reason="base R is not installed")

# Invented counts and p-values, in the layout of the handbook. This is a reader fixture.
INVENTED = """<h3>Other example</h3>
<p>Pairwise comparisons using Quade's test with TDist approximation<br>unrelated table</p>
<h3>Example from Conover</h3>
<p>Store&nbsp;A&nbsp;B&nbsp;C&nbsp;D&nbsp;E<br>
1 2 2 5 4 1<br>2 4 5 6 7 8<br>3 1 3 6 8 9<br>4 8 6 4 2 0</p>
<p>5 1 2 3 4 5<br>6 9 8 6 5 4<br>7 7 1 3 2 0<br>&quot;)</p>
<p>Pairwise comparisons using Quade's test with TDist approximation<br>
A B C D<br>B 0.111 - - -<br>C 0.222 0.333 - -<br>
D 0.444 0.555 0.666 -<br>E 0.777 0.888 0.999 0.010<br>
P value adjustment method: fdr</p><h3>References</h3>"""
INVENTED_ANSWERS = {
    "A-B": 0.111,
    "A-C": 0.222,
    "B-C": 0.333,
    "A-D": 0.444,
    "B-D": 0.555,
    "C-D": 0.666,
    "A-E": 0.777,
    "B-E": 0.888,
    "C-E": 0.999,
    "D-E": 0.010,
}


@pytest.fixture
def reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    import read_quade

    return read_quade


@pytest.fixture
def release(monkeypatch):
    monkeypatch.setenv("UV_OFFLINE", "1")
    try:
        bind(load(TRUTH), strict=True, pipeline=PIPELINE)
    except DeclarationError as error:
        pytest.skip(f"uv's cache lacks the packages; run `measure` once ({error})")


def test_the_reader_splits_the_ten_labelled_answers_from_the_counts(reader, tmp_path):
    path = tmp_path / "invented.html"
    path.write_text(INVENTED, encoding="utf-8")
    answers, rows = reader.read(path)
    assert answers == INVENTED_ANSWERS
    assert list(answers) == PAIRS
    assert rows == [
        list("ABCDE"),
        ["2", "2", "5", "4", "1"],
        ["4", "5", "6", "7", "8"],
        ["1", "3", "6", "8", "9"],
        ["8", "6", "4", "2", "0"],
        ["1", "2", "3", "4", "5"],
        ["9", "8", "6", "5", "4"],
        ["7", "1", "3", "2", "0"],
    ]
    declaration = load(TRUTH)
    assert declaration.absolute_tolerance == PUBLISHED_TOLERANCE
    assert declaration.relative_tolerance == 0


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("7 7 1 3 2 0<br>", ""),  # missing block
        ("7 7 1 3 2 0", "6 7 1 3 2 0"),  # duplicate block
        ("D 0.444 0.555 0.666 -<br>", ""),  # missing comparison row
        ("D 0.444", "C 0.444"),  # duplicate row label
        ("0.010", "1.001"),
        ("0.010", "NaN"),
        ("0.111 - - -", "0.111 0.100 - -"),  # unexpected comparison
    ],
)
def test_the_reader_refuses_a_broken_table(reader, tmp_path, before, after):
    path = tmp_path / "invented.html"
    path.write_text(INVENTED.replace(before, after), encoding="utf-8")
    with pytest.raises(ValueError):
        reader.read(path)


@pytest.fixture
def matrix_reader(monkeypatch):
    monkeypatch.syspath_prepend(HERE / "pipeline")
    from compare import pairwise_values

    return pairwise_values


def test_the_matrix_is_read_by_unordered_pairs_once(matrix_reader):
    labels = list(range(5))
    matrix = [[1.0] * 5 for _ in labels]
    for (i, j), pair in zip(combinations(labels, 2), PAIRS, strict=True):
        matrix[i][j] = matrix[j][i] = INVENTED_ANSWERS[pair]
    assert matrix_reader(labels, labels, matrix) == INVENTED_ANSWERS
    with pytest.raises(ValueError, match="labels"):
        matrix_reader([0, 1, 1, 3, 4], labels, matrix)
    with pytest.raises(ValueError, match="labels"):
        matrix_reader(labels, labels[:-1], matrix)
    with pytest.raises(ValueError, match="incomplete"):
        matrix_reader(labels, labels, matrix[:-1])
    matrix[0][1] = 0.9
    with pytest.raises(ValueError, match="asymmetric"):
        matrix_reader(labels, labels, matrix)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -0.1, 1.1])
def test_the_matrix_refuses_invalid_p_values(matrix_reader, bad):
    labels = list(range(5))
    matrix = [[1.0] * 5 for _ in labels]
    matrix[0][1] = matrix[1][0] = bad
    with pytest.raises(ValueError, match="invalid"):
        matrix_reader(labels, labels, matrix)


@pytest.fixture
def planted_declaration(tmp_path):
    """An invented truth and a pipeline with one value deliberately made wrong."""
    data = tmp_path / "data"
    data.mkdir()
    file = data / "F_11.html"
    file.write_text(INVENTED, encoding="utf-8")
    shutil.copyfile(HERE / "read_quade.py", tmp_path / "read_quade.py")
    # PLANTED FAULT: A-B is deliberately changed. No statistical library is involved.
    planted = INVENTED_ANSWERS | {"A-B": 0.9}
    (tmp_path / "planted.py").write_text(
        f"import json, sys\nfrom pathlib import Path\n"
        f"Path(sys.argv[1]).write_text(json.dumps({planted!r}))\n",
        encoding="utf-8",
    )
    declaration = tmp_path / "truth.toml"
    declaration.write_text(
        f'''[truth]
name = "invented fixture, planted fault"
source = "synthetic test fixture"
version = "1"
established_by = "test fixture"
does_not_cover = ["real data and a statistical implementation"]
directory = "data"
read = ["{{python}}", "read_quade.py", "{{truth}}", "{{cases}}", "{{inputs}}"]
[[truth.file]]
path = "F_11.html"
sha256 = "{hashlib.sha256(file.read_bytes()).hexdigest()}"
[compare]
relative_tolerance = 0.0
absolute_tolerance = {PUBLISHED_TOLERANCE}
[measure]
minimum_cases = 5
[[class]]
name = "invented pairs"
match = ["*-*"]
[[pipeline.planted-wrong-p.step]]
name = "planted fault"
command = ["{{python}}", "planted.py", "{{results}}"]
output = "{{results}}"
''',
        encoding="utf-8",
    )
    return declaration


def test_outside_truth_catches_the_planted_fault_and_stale_report(planted_declaration, tmp_path):
    report = tmp_path / "planted.report.json"
    assert main(["measure", str(planted_declaration), "--report", str(report)]) == 1
    found = json.loads(report.read_text())
    assert found["classes"][0]["errors"] == 1
    assert found["classes"][0]["cases"] == 10
    assert found["wrong"] == [{"case": "A-B", "expected": 0.111, "got": 0.9}]
    assert main(["check", str(report)]) == 0
    path = tmp_path / "planted.py"
    path.write_text(path.read_text() + "\n# edited\n")
    assert main(["check", str(report)]) == 1


def test_missing_reference_gives_no_verdict(planted_declaration, tmp_path, capsys):
    (tmp_path / "data" / "F_11.html").unlink()
    report = tmp_path / "missing.report.json"
    assert main(["measure", str(planted_declaration), "--report", str(report)]) == 2
    assert "outside-truth fetch" in capsys.readouterr().err
    assert not report.exists()


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")
def test_missing_packages_give_no_verdict_offline(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("UV_OFFLINE", "1")
    monkeypatch.setenv("UV_CACHE_DIR", str(tmp_path / "empty-cache"))
    report = tmp_path / "missing.report.json"
    assert main(["measure", str(TRUTH), "--report", str(report)]) == 2
    assert "gives no version" in capsys.readouterr().err
    assert not report.exists()


@needs_r
def test_average_ranks_with_ties_in_counts_and_in_block_ranges():
    # Invented three-block design; two blocks have the same range of three.
    script = """source("quade_independent.R")
x <- rbind(c(1, 1, 4), c(7, 10, 7), c(2, 3, 4))
ranked <- quade_scores(x)
stopifnot(identical(as.numeric(ranked$weights), c(2.5, 2.5, 1)),
          all(ranked$within == rbind(c(1.5, 1.5, 3), c(1.5, 3, 1.5), c(1, 2, 3))),
          all(ranked$scores == rbind(c(-1.25, -1.25, 2.5), c(-1.25, 2.5, -1.25), c(-1, 0, 1))))
"""
    subprocess.run(["Rscript", "--vanilla", "-e", script], cwd=HERE, check=True)


@needs_reference
def test_the_release_agrees_with_the_published_values(release, tmp_path):
    report = tmp_path / "quade.report.json"
    assert main(["measure", str(TRUTH), "--pipeline", PIPELINE, "--report", str(report)]) == 0
    found = json.loads(report.read_text())
    assert found["cases"] == PAIRS
    assert found["wrong"] == found["of_no_case"] == []
    assert found["classes"][0]["cases"] == 10
    assert found["classes"][0]["errors"] == 0
    assert main(["check", str(report)]) == 0


@needs_reference
@needs_r
def test_full_precision_with_an_independent_r_calculation(release, tmp_path):
    declaration = load(TRUTH)
    expected, inputs = read_truth(declaration, tmp_path)
    with (inputs / "sales.csv").open(newline="") as f:
        rows = list(csv.reader(f))
    assert rows[0] == list("ABCDE")
    counts = [[int(value) for value in row] for row in rows[1:]]
    assert len(counts) == 7 and all(len(row) == 5 for row in counts)
    assert sum(len(set(row)) < 5 for row in counts) == 5
    assert len({max(row) - min(row) for row in counts}) == 7
    answers = run_pipeline(declaration, declaration.steps(PIPELINE)[1], inputs, tmp_path / "run")
    r_output = tmp_path / "r.csv"
    subprocess.run(
        [
            "Rscript",
            "--vanilla",
            str(HERE / "quade_independent.R"),
            str(inputs / "sales.csv"),
            str(r_output),
        ],
        check=True,
    )
    with r_output.open(newline="") as f:
        independent = {row["case"]: float(row["p_bh"]) for row in csv.DictReader(f)}
    assert list(expected) == list(answers) == list(independent) == PAIRS
    assert independent == pytest.approx(expected, abs=PUBLISHED_TOLERANCE, rel=0)
    assert answers == pytest.approx(independent, abs=FULL_PRECISION_TOLERANCE, rel=0)
