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
