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
    assert report["not_bound"] == ["Scale_Kit", "mathkit"]
    said = "Imported but not bound, so `check` cannot see a change: Scale_Kit, mathkit\n"
    assert said in capsys.readouterr().out
    # `check` cannot look into the environment of a run that is over.
    assert main(["check", str(elsewhere.parent / "out.report.json")]) == 0
    out = capsys.readouterr().out
    assert "current: " in out and "the pipeline was not run again" in out
    assert "Not bound, though the run imported them: Scale_Kit, mathkit\n" in out


def test_a_package_that_a_version_command_names_is_bound(elsewhere, capsys):
    text = elsewhere.read_text()
    command = """["{python}", "-c", "print('scale-kit==1.4')"]\nmathkit = ["{python}", "-V"]"""
    elsewhere.write_text(text.replace('["{python}", "--version"]', command))
    _, report = measure(elsewhere)
    assert report["not_bound"] == []
    assert "not bound" not in capsys.readouterr().out


def test_a_name_inside_another_name_does_not_bind_a_package(elsewhere):
    text = elsewhere.read_text()
    command = """["{python}", "-c", "print('scale-kit-extra==1', 'mathkit-1.0', 'my-mathkit')"]"""
    elsewhere.write_text(text.replace('["{python}", "--version"]', command))
    assert measure(elsewhere)[1]["not_bound"] == ["Scale_Kit"]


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
    assert report["not_bound"] == []
    assert "not bound" not in capsys.readouterr().out


@pytest.mark.parametrize("script", ["read.py", "double.py"])
def test_an_imported_file_that_changes_during_the_run_gives_no_report(importing, capsys, script):
    name = "split.py" if script == "read.py" else "parts/factor.py"
    with (importing.parent / script).open("a") as f:
        f.write(f"Path({name!r}).write_text('FACTOR = 2  # edited')\n")
    assert measure(importing) == (2, None)
    assert f"changed while the pipeline ran: files {name}\n" in capsys.readouterr().err


def test_a_module_that_the_run_made_and_removed_is_named(importing):
    """Its bytes are gone, so nothing can be bound to them."""
    with (importing.parent / "double.py").open("a") as f:
        f.write("Path('made.py').touch()\nimport made\nPath('made.py').unlink()\n")
    status, report = measure(importing)
    assert (status, report["not_bound"]) == (0, ["made"])


def test_a_module_that_a_step_writes_into_its_own_folder_is_not_named(importing):
    with (importing.parent / "double.py").open("a") as f:
        f.write("source.with_name('own.py').touch()\nsys.path.append(str(source.parent))\n")
        f.write("import own\n")
    assert measure(importing)[1]["not_bound"] == []


def test_a_long_word_in_the_readers_command_is_no_file(importing):
    text = importing.read_text()
    old = """read = ["{python}", "read.py","""
    assert old in text
    shell = """read = ["sh", "-c", "$0 read.py $1 $2 $3 #LONG", "{python}","""
    importing.write_text(text.replace(old, shell.replace("LONG", "x" * 2000)))
    assert measure(importing)[0] == 0
