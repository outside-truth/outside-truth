"""What a run imported: bound without being listed inside the folder."""

import json

import pytest
from toy import write_project

from outside_truth.cli import main


@pytest.fixture
def importing(tmp_path, monkeypatch):
    """The toy with a package that `double` imports and a module that the reader does, unlisted."""
    # Many machines of developers set this. The tool needs the compiled files all the same.
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    declaration = write_project(tmp_path / "p")
    root = declaration.parent
    declaration.write_text(declaration.read_text().replace('files = ["helper.py"]\n', ""))
    (root / "parts").mkdir()
    (root / "parts" / "__init__.py").touch()
    (root / "parts" / "factor.py").write_text("FACTOR = 2\n")
    (root / "split.py").touch()
    script = root / "double.py"
    script.write_text(script.read_text().replace("2 * float(v)", "FACTOR * float(v)"))
    script.write_text("from parts.factor import FACTOR\n" + script.read_text())
    (root / "read.py").write_text("import split\n" + (root / "read.py").read_text())
    return declaration


def measure(declaration, *args):
    path = declaration.parent / "out.report.json"
    status = main(["measure", str(declaration), "--report", str(path), *args])
    return status, json.loads(path.read_text()) if path.exists() else None


def test_an_imported_file_in_the_folder_is_bound_without_being_listed(importing, capsys):
    status, report = measure(importing)
    assert status == 0
    bound = set(report["bound"]["files"])
    assert {"parts/__init__.py", "parts/factor.py", "split.py"} <= bound
    assert "helper.py" not in bound
    assert "parts/factor.py" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("name", "text"), [("parts/factor.py", "FACTOR = 3\n"), ("split.py", None)]
)
def test_a_changed_import_makes_the_report_stale(importing, capsys, name, text):
    measure(importing)
    report = str(importing.parent / "out.report.json")
    assert main(["check", report]) == 0
    path = importing.parent / name
    path.write_text(text) if text else path.unlink()
    capsys.readouterr()
    assert main(["check", report]) == 1
    assert f"files {name}: {'changed' if text else 'removed'}" in capsys.readouterr().out


@pytest.fixture
def elsewhere(tmp_path, monkeypatch):
    """The toy, whose last step imports a loose package and an installed one from elsewhere."""
    declaration = write_project(tmp_path / "p")
    loose, site = tmp_path / "loose", tmp_path / "env" / "lib" / "python3.12" / "site-packages"
    (loose / "mathkit").mkdir(parents=True)
    (loose / "mathkit" / "__init__.py").write_text("from . import deep\n")
    (loose / "mathkit" / "deep.py").touch()
    (site / "scale").mkdir(parents=True)
    (site / "scale" / "core.py").write_text("FACTOR = 2\n")
    (site / "_hook.py").touch()
    (site / "Scale_Kit-1.4.dist-info").mkdir()
    (site / "Scale_Kit-1.4.dist-info" / "METADATA").write_text("Name: Scale_Kit\nVersion: 1.4\n")
    (site / "Scale_Kit-1.4.dist-info" / "RECORD").write_text("scale/core.py,,\n")
    monkeypatch.setenv("PYTHONPATH", f"{loose}:{site}")
    script = declaration.parent / "double.py"
    lines = "import _hook, mathkit, json, decimal\nfrom scale.core import FACTOR\n"
    script.write_text(lines + script.read_text())
    return declaration


def test_a_package_from_elsewhere_is_recorded_and_named_as_not_bound(elsewhere, capsys):
    status, report = measure(elsewhere)
    assert status == 0
    assert report["bound"]["packages"] == {"Scale_Kit": "1.4", "mathkit": "no version"}
    assert report["not_bound"] == ["Scale_Kit", "mathkit"]
    said = "Imported but not bound, so `check` cannot see a change: Scale_Kit, mathkit\n"
    assert said in capsys.readouterr().out
    # `check` cannot look into the environment of a run that is over.
    assert main(["check", str(elsewhere.parent / "out.report.json")]) == 0
    out = capsys.readouterr().out
    assert "current: " in out and "the numbers were not checked" in out
    assert "Not bound, though the run imported them: Scale_Kit, mathkit\n" in out


def test_a_package_that_a_version_command_names_is_bound(elsewhere, capsys):
    text = elsewhere.read_text()
    command = """["{python}", "-c", "print('scale-kit==1.4')"]\nmathkit = ["{python}", "-V"]"""
    elsewhere.write_text(text.replace('["{python}", "--version"]', command))
    _, report = measure(elsewhere)
    assert report["not_bound"] == []
    assert "not bound" not in capsys.readouterr().out


def test_a_long_list_of_names_is_cut_to_five(elsewhere, tmp_path, capsys):
    names = [f"extra{n}" for n in range(6)]
    for name in names:
        (tmp_path / "loose" / f"{name}.py").touch()
    with (elsewhere.parent / "double.py").open("a") as f:
        f.write(f"import {', '.join(names)}\n")
    measure(elsewhere)
    assert "Scale_Kit, extra0, extra1, extra2, extra3 and 3 more\n" in capsys.readouterr().out


def test_nothing_is_said_of_the_standard_library(importing, capsys):
    _, report = measure(importing)
    assert report["bound"]["packages"] == {}
    assert "not bound" not in capsys.readouterr().out
