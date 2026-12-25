"""`check`: a report holds only for the versions and bytes it was measured on."""

import json

import pytest
from toy import write_project

from outside_truth.cli import main


@pytest.fixture
def measured(tmp_path):
    declaration = write_project(tmp_path / "p")
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    return declaration, report


def test_nothing_changed(measured, capsys):
    capsys.readouterr()
    assert main(["check", str(measured[1])]) == 0
    assert capsys.readouterr().out.startswith("current")


@pytest.mark.parametrize("name", ["double.py", "helper.py", "read.py", "truth.toml"])
def test_a_changed_file_makes_the_report_stale_and_is_named(measured, capsys, name):
    declaration, report = measured
    capsys.readouterr()
    with (declaration.parent / name).open("a") as f:
        f.write("\n# changed\n")
    assert main(["check", str(report)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("stale")
    assert name in out
    assert "copy.py" not in out


def test_a_changed_truth_file_makes_it_stale(measured, capsys):
    declaration, report = measured
    (declaration.parent / "data" / "doubles.json").write_text("{}")
    assert main(["check", str(report)]) == 1
    assert "data/doubles.json" in capsys.readouterr().out


def test_a_removed_file_makes_it_stale(measured, capsys):
    declaration, report = measured
    (declaration.parent / "helper.py").unlink()
    assert main(["check", str(report)]) == 1
    assert "helper.py" in capsys.readouterr().out


def test_a_changed_tool_version_makes_it_stale(measured, capsys):
    _, report = measured
    held = json.loads(report.read_text())
    held["bound"]["tools"]["python"] = "Python 2.7.18"
    report.write_text(json.dumps(held))
    assert main(["check", str(report)]) == 1
    out = capsys.readouterr().out
    assert "python" in out and "Python 2.7.18" in out


def test_every_line_of_a_version_is_bound_and_only_the_changed_one_is_named(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('"--version"]', '"versions.py"]'))
    versions = declaration.parent / "versions.py"
    versions.write_text("print('numpy==2.0\\nscipy==1.0')")
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    versions.write_text("print('numpy==2.0\\nscipy==9.9')")
    capsys.readouterr()
    assert main(["check", str(report)]) == 1
    out = capsys.readouterr().out
    assert "tools python: was scipy==1.0, now scipy==9.9" in out
    assert "numpy" not in out


def test_what_a_version_command_says_on_stderr_is_bound_too(tmp_path):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('"--version"]', '"versions.py"]'))
    versions = declaration.parent / "versions.py"
    versions.write_text("import sys; print('tool'); print('1.0', file=sys.stderr)")
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    versions.write_text("import sys; print('tool'); print('2.0', file=sys.stderr)")
    assert main(["check", str(report)]) == 1


def test_the_report_holds_no_absolute_path(measured, tmp_path):
    assert str(tmp_path) not in measured[1].read_text()


def test_a_file_that_is_not_a_report_cannot_be_checked(tmp_path):
    (tmp_path / "x.json").write_text("[]")
    assert main(["check", str(tmp_path / "x.json")]) == 2


def test_a_crash_is_not_a_finding(measured, capsys):
    _, report = measured
    held = json.loads(report.read_text())
    held["bound"] = ["not a table"]
    report.write_text(json.dumps(held))
    assert main(["check", str(report)]) == 2
    assert "Traceback" in capsys.readouterr().err
