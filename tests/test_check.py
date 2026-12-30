"""`check`: a report holds only for the versions and bytes it was measured on."""

import json
import platform
import re
import shutil
from pathlib import Path

import pytest
from toy import write_project

from outside_truth import running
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
    said = capsys.readouterr()
    assert said.out.startswith("current")
    assert said.err.startswith("Running declared commands without showing progress.")


def test_without_version_commands_check_does_not_say_that_it_runs_any(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(re.sub(r"\[bind\.tools\]\n(\w.*\n)+", "", text))
    assert "[bind.tools]" in text and "[bind.tools]" not in declaration.read_text()
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    capsys.readouterr()
    assert main(["check", str(report)]) == 0
    assert capsys.readouterr().err == ""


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


@pytest.mark.parametrize("name", ["helper.py", "copy.py", "data/doubles.json"])
def test_a_removed_file_makes_it_stale(measured, capsys, name):
    declaration, report = measured
    (declaration.parent / name).unlink()
    assert main(["check", str(report)]) == 1
    assert f"files {name}: removed" in capsys.readouterr().out


def test_a_new_file_that_a_pattern_matches_makes_it_stale(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('["helper.py"]', '["help*.py"]'))
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    (declaration.parent / "helper2.py").touch()
    assert main(["check", str(report)]) == 1
    assert "files helper2.py: added" in capsys.readouterr().out


def test_a_tool_that_no_longer_works_makes_it_stale(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('"--version"]', '"versions.py"]'))
    versions = declaration.parent / "versions.py"
    versions.write_text("print('1.0')")
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    versions.unlink()
    assert main(["check", str(report)]) == 1
    assert "tools python: was 1.0, now unknown: exit status 2" in capsys.readouterr().out


def test_a_changed_tool_version_makes_it_stale(measured, capsys):
    _, report = measured
    held = json.loads(report.read_text())
    held["bound"]["tools"]["python"] = "Python 2.7.18"
    report.write_text(json.dumps(held))
    assert main(["check", str(report)]) == 1
    out = capsys.readouterr().out
    assert "python" in out and "Python 2.7.18" in out


@pytest.mark.parametrize("part", ["system", "machine"])
def test_another_platform_makes_it_stale(measured, capsys, monkeypatch, part):
    monkeypatch.setattr(platform, part, lambda: "Another")
    assert main(["check", str(measured[1])]) == 1
    assert "platform system: was" in capsys.readouterr().out


def test_a_change_to_this_tool_makes_it_stale(tmp_path, capsys, monkeypatch):
    own = shutil.copytree(Path(running.__file__).parent, tmp_path / "tool")
    monkeypatch.setattr(running, "__file__", str(own / "running.py"))
    report = tmp_path / "out.report.json"
    assert main(["measure", str(write_project(tmp_path / "p")), "--report", str(report)]) == 0
    with (own / "scoring.py").open("a") as f:
        f.write("# changed\n")
    assert main(["check", str(report)]) == 1
    assert "outside_truth scoring.py: changed" in capsys.readouterr().out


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


def test_a_notice_beside_a_version_is_not_bound(tmp_path):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    command = '"-c", "import sys, time; print(1); print(time.time_ns(), file=sys.stderr)"]'
    declaration.write_text(text.replace('"--version"]', command))
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    assert main(["check", str(report)]) == 0


def test_a_version_that_is_only_on_stderr_is_bound(tmp_path):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('"--version"]', '"versions.py"]'))
    versions = declaration.parent / "versions.py"
    versions.write_text("import sys; print('1.0', file=sys.stderr)")
    report = tmp_path / "out.report.json"
    assert main(["measure", str(declaration), "--report", str(report)]) == 0
    versions.write_text("import sys; print('2.0', file=sys.stderr)")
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


def test_a_report_in_the_old_format_is_refused(measured, capsys):
    _, report = measured
    report.write_text(json.dumps(json.loads(report.read_text()) | {"format": 1}))
    assert main(["check", str(report)]) == 2
    assert "its format is 1, not 2" in capsys.readouterr().err


def test_a_report_that_names_an_absolute_path_is_refused(measured, capsys):
    declaration, report = measured
    held = json.loads(report.read_text()) | {"declaration": str(declaration)}
    report.write_text(json.dumps(held))
    assert main(["check", str(report)]) == 2
    assert "names its declaration by an absolute path" in capsys.readouterr().err


def test_the_declaration_that_was_used_is_said(measured, capsys, monkeypatch):
    declaration, report = measured
    monkeypatch.chdir(declaration.parent)
    capsys.readouterr()
    main(["check", str(report)])
    assert capsys.readouterr().out.endswith("Declaration: truth.toml\n")
