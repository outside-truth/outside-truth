"""`measure` beside an earlier report: which cases changed sides, and whether the rules did."""

import json
import os

import pytest
from toy import write_project

from outside_truth.cli import main

NONE_WRONG = "0 became right, 0 became wrong, 0 stayed wrong\n"


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def spoil(declaration, wrong):
    """Let the pipeline give these answers instead of its own; it changes no rule."""
    script = declaration.parent / "double.py"
    lines = script.read_text().splitlines()
    lines[next(i for i, line in enumerate(lines) if line.startswith("WRONG = "))] = (
        f"WRONG = {wrong}"
    )
    script.write_text("\n".join(lines) + "\n")


@pytest.fixture
def run(tmp_path, capsys, monkeypatch):
    """Measure, and return the exit status, what was printed, and the report."""
    monkeypatch.chdir(tmp_path)

    def measure(*args):
        capsys.readouterr()
        status = main(["measure", "p/truth.toml", *args])
        said = capsys.readouterr()
        held = ".held-out" * ("--held-out" in args)
        path = tmp_path / f"main{held}.report.json"
        return status, said.out + said.err, json.loads(path.read_text()) if path.exists() else None

    return measure


@pytest.fixture
def declaration(tmp_path):
    return write_project(tmp_path / "p")


def test_the_first_report_has_nothing_to_compare_with(declaration, run):
    _, out, report = run()
    assert "No earlier main.report.json to compare with\n" in out
    assert "Against" not in out
    assert report["rules_changed"] == []


def test_nothing_changed(declaration, run):
    run()
    status, out, _ = run()
    assert status == 0
    assert f"Against the earlier main.report.json: {NONE_WRONG}Report saved as main" in out
    assert "No earlier" not in out and "CHANGED" not in out


def test_the_cases_that_changed_sides_are_named(declaration, run):
    spoil(declaration, {"many.0": 0.0, "many.1": 0.0})
    run()
    spoil(declaration, {"many.1": 1.0, "few.0": 0.0})
    status, out, _ = run()
    assert status == 1
    sides = "1 became right (many.0), 1 became wrong (few.0), 1 stayed wrong (many.1)\n"
    assert f"Against the earlier main.report.json: {sides}  Also changed: files double.py\n" in out
    assert "RULES" not in out


def test_a_loosened_tolerance_is_said_in_every_later_run(declaration, run):
    spoil(declaration, {"many.3": 8.1, "many.4": 0.0})
    run()
    edit(declaration, "relative_tolerance = 1e-6", "relative_tolerance = 0.1")
    spoil(declaration, {"many.3": 8.1})
    status, out, _ = run()
    assert status == 0
    changed = "RULES CHANGED since the first report: relative_tolerance: was 1e-06, now 0.1\n"
    assert changed in out
    assert "2 became right (many.3, many.4)" in out
    _, out, report = run()
    assert NONE_WRONG in out and changed in out
    assert report["rules_changed"] == ["relative_tolerance: was 1e-06, now 0.1"]


HELD_OUT = '\n[held_out]\nmatch = ["many.0"]\nreason = "kept"\n'


@pytest.mark.parametrize(
    ("name", "old", "new", "said"),
    [
        ("truth.toml", "minimum_cases = 5", "minimum_cases = 2", "minimum_cases: was 5, now 2"),
        ("truth.toml", '["few.*"]', '["few.0", "few.1"]', "class few: was few.*, now few.0, few.1"),
        ("truth.toml", "[bind]", f"{HELD_OUT}\n[bind]", "held_out: was absent, now many.0, kept"),
        ("read.py", "import json", "import json, os", "reader read.py: changed"),
    ],
)
def test_each_rule_is_named(declaration, run, name, old, new, said):
    run()
    edit(declaration.parent / name, old, new)
    assert f"RULES CHANGED since the first report: {said}\n" in run()[1]


def test_a_changed_truth_is_a_changed_rule(declaration, run):
    import hashlib

    run()
    data = declaration.parent / "data" / "doubles.json"
    before = hashlib.sha256(data.read_bytes()).hexdigest()
    edit(data, "8.0", "9.0")
    edit(declaration, before, hashlib.sha256(data.read_bytes()).hexdigest())
    assert "RULES CHANGED since the first report: truth doubles.json: changed\n" in run()[1]


def test_a_comment_in_the_declaration_is_no_changed_rule(declaration, run):
    run()
    declaration.write_text("# A comment.\n" + declaration.read_text())
    out = run()[1]
    assert "RULES" not in out and "  Also changed: files truth.toml\n" in out


def test_the_steps_are_printed_and_a_new_one_is_named(declaration, run):
    _, out, report = run()
    assert "Pipeline:  main: copy > double\n" in out
    assert list(report["bound"]["steps"]) == ["copy", "double"]
    edit(declaration, "{results}", "{work}/doubled.json")
    (declaration.parent / "fix.py").write_text(
        "import shutil, sys\nshutil.copy(*sys.argv[1:])\n",
    )
    with declaration.open("a") as f:
        f.write(
            '[[pipeline.main.step]]\nname = "fix"\noutput = "{results}"\n'
            'command = ["{python}", "fix.py", "{work}/doubled.json", "{results}"]\n'
        )
    out = run()[1]
    assert "Pipeline:  main: copy > double > fix\n" in out
    assert "steps fix: added" in out and "RULES" not in out


def test_a_case_that_is_no_longer_scored_is_counted(declaration, run):
    spoil(declaration, {"many.0": 0.0})
    run()
    edit(
        declaration.parent / "read.py",
        "cases.write",
        "del rows['many.0'], rows['many.1']\ncases.write",
    )
    out = run()[1]
    gone = "2 no longer scored (many.0, many.1), 1 of those wrong before (many.0)\n"
    assert f"0 became right, 0 became wrong, 0 stayed wrong, {gone}" in out


def test_of_the_held_out_part_only_counts_are_compared(declaration, run):
    edit(declaration, "[bind]", '[held_out]\nmatch = ["few.*"]\nreason = "kept"\n\n[bind]')
    run("--held-out")
    assert (
        "Against the earlier main.held-out.report.json: the same counts\n" in run("--held-out")[1]
    )
    spoil(declaration, {"few.0": 0.0})
    _, out, _ = run("--held-out")
    assert "report.json: few: was 0 of 2 wrong, now 1 of 2 wrong\n" in out
    assert "few.0" not in out


def test_another_report_can_be_compared_with(declaration, run, tmp_path):
    """Two versions of one pipeline; or, where the project is checked, the main branch's report."""
    spoil(declaration, {"many.0": 0.0})
    run()
    (tmp_path / "main.report.json").rename(tmp_path / "base.json")
    spoil(declaration, {})
    run()
    status, out, _ = run("--against", "base.json")
    assert status == 0
    assert "Against the earlier base.json: 1 became right (many.0), 0 became wrong" in out
    assert "RULES" not in out


def test_other_rules_than_in_the_report_named_fail_the_command(declaration, run, tmp_path):
    run()
    base = (tmp_path / "main.report.json").read_text()
    (tmp_path / "base.json").write_text(base)
    edit(declaration, "relative_tolerance = 1e-6", "relative_tolerance = 0.1")
    changed = "relative_tolerance: was 1e-06, now 0.1\n"
    assert run()[0] == 0
    for _ in range(2):
        status, out, report = run("--against", "base.json")
        assert status == 1
        assert f"OTHER RULES than in base.json: {changed}" in out
        # The history comes from the report that is replaced, whatever it is compared with.
        assert f"RULES CHANGED since the first report: {changed}" in out
        assert len(report["rules_changed"]) == 1


def test_comparing_with_another_report_does_not_wipe_the_history(declaration, run, tmp_path):
    run()
    edit(declaration, "relative_tolerance = 1e-6", "relative_tolerance = 0.1")
    run()
    (tmp_path / "main.report.json").rename(tmp_path / "new.json")
    run()
    (tmp_path / "main.report.json").rename(tmp_path / "clean.json")
    (tmp_path / "new.json").rename(tmp_path / "main.report.json")
    status, out, report = run("--against", "clean.json")
    assert status == 0
    assert "OTHER RULES" not in out
    assert "RULES CHANGED since the first report: relative_tolerance" in out
    assert len(report["rules_changed"]) == 1


@pytest.mark.parametrize("text", ["my notes", '{"format": 1}', "[]"])
def test_a_file_that_is_no_report_is_not_overwritten(declaration, run, tmp_path, text):
    path = tmp_path / "main.report.json"
    path.write_text(text)
    assert main(["measure", str(declaration)]) == 2
    assert path.read_text() == text


def test_the_two_parts_are_not_compared(declaration, run):
    edit(declaration, "[bind]", '[held_out]\nmatch = ["few.*"]\nreason = "kept"\n\n[bind]')
    run()
    status, out, _ = run("--held-out", "--against", "main.report.json")
    assert status == 2
    assert "main.report.json is about the open part" in out


def test_only_cases_that_both_reports_scored_can_change_sides(declaration, run):
    """A wrong case leaves the held-out part, and the reader renames another: nothing changed."""
    edit(declaration, "[bind]", f"{HELD_OUT}\n[bind]")
    spoil(declaration, {"many.0": 0.0, "many.1": 0.0})
    run()
    edit(declaration, HELD_OUT, "")
    for name in ("read.py", "double.py"):
        text = (declaration.parent / name).read_text()
        rename = "{k.replace('many.1', 'many.x'): v for k, v in %s.items()}"
        old = "json.dumps(rows)" if name == "read.py" else "json.dumps(answers)"
        assert old in text
        (declaration.parent / name).write_text(
            text.replace(old, f"json.dumps({rename % old[11:-1]})")
        )
    out = run()[1]
    said = "1 no longer scored (many.1), 1 of those wrong before (many.1), "
    assert f"{NONE_WRONG.strip()}, {said}2 not in the earlier report (many.0, many.x)\n" in out


def test_a_file_that_the_reader_imports_is_a_rule(declaration, run, tmp_path):
    (declaration.parent / "pick.py").write_text("DROP = []\n")
    edit(declaration.parent / "read.py", "cases.write", "[rows.pop(k) for k in DROP]\ncases.write")
    edit(declaration.parent / "read.py", "import json", "from pick import DROP\nimport json")
    spoil(declaration, {"many.0": 0.0})
    run()
    (tmp_path / "base.json").write_text((tmp_path / "main.report.json").read_text())
    (declaration.parent / "pick.py").write_text("DROP = ['many.0']\n")
    status, out, _ = run("--against", "base.json")
    assert status == 1
    assert "OTHER RULES than in base.json: reader pick.py: changed\n" in out
    changed = "RULES CHANGED since the first report: reader pick.py: changed\n"
    assert changed in out and changed in run()[1]
    assert main(["check", "main.report.json"]) == 0


def test_the_earlier_report_of_another_pipeline_is_said_to_be_one(declaration, run):
    text = declaration.read_text()
    steps = text[text.index("[[pipeline.main.step]]") :]
    declaration.write_text(text + steps.replace("pipeline.main", "pipeline.other"))
    run("--pipeline", "main")
    _, out, _ = run("--pipeline", "other", "--report", "main.report.json")
    assert f"Against the earlier main.report.json, of pipeline main: {NONE_WRONG}" in out


def test_a_report_that_is_not_there(declaration, run, capsys):
    assert "outside-truth: there is no report x.json\n" in run("--against", "x.json")[1]
    assert main(["check", "x.json"]) == 2
    assert "there is no report x.json\n" in capsys.readouterr().err


def test_a_crash_while_writing_keeps_the_old_report(declaration, run, tmp_path, monkeypatch):
    run()
    report = tmp_path / "main.report.json"
    before = report.read_bytes()
    files = set(tmp_path.iterdir())
    fdopen = os.fdopen

    def full_disk(*args, **kwargs):
        stream = fdopen(*args, **kwargs)
        write = stream.write

        def partial_write(text):
            write(text[:100])
            stream.flush()
            raise OSError("No space left on device")

        monkeypatch.setattr(stream, "write", partial_write)
        return stream

    monkeypatch.setattr(os, "fdopen", full_disk)
    status, out, _ = run()
    assert status == 2
    assert "No space left on device" in out
    assert report.read_bytes() == before
    assert set(tmp_path.iterdir()) == files
