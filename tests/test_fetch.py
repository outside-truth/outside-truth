"""`fetch`: writes the declared bytes, inside the declaration's folder, or nothing."""

import io

import pytest
from toy import write_project

from outside_truth import cli


@pytest.fixture
def served(monkeypatch):
    """What the declared URL answers with; no test here uses the network."""
    reply = {"body": b""}
    monkeypatch.setattr(cli.urllib.request, "urlopen", lambda *_, **__: io.BytesIO(reply["body"]))
    return reply


def test_the_declared_bytes_are_written(tmp_path, served):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.unlink()
    assert cli.main(["fetch", str(declaration)]) == 0
    assert data.read_bytes() == served["body"]


def test_other_bytes_are_refused_and_not_left_behind(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    data.unlink()
    served["body"] = b"something else"
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "other bytes" in capsys.readouterr().err
    assert list(data.parent.iterdir()) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('path = "doubles.json"', 'path = "../../outside.json"'),
        ('directory = "data"', 'directory = ".."'),
        ('directory = "data"', 'directory = "/tmp"'),
    ],
)
def test_a_path_that_leaves_the_folder_is_refused(tmp_path, served, capsys, old, new):
    declaration = write_project(tmp_path / "p")
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    declaration.write_text(declaration.read_text().replace(old, new))
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "outside the declaration's folder" in capsys.readouterr().err
    assert not (tmp_path / "outside.json").exists()


def test_a_link_that_leaves_the_folder_is_not_written_through(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data"
    served["body"] = (data / "doubles.json").read_bytes()
    (data / "doubles.json").unlink()
    data.rmdir()
    (tmp_path / "elsewhere").mkdir()
    data.symlink_to(tmp_path / "elsewhere")
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "outside the declaration's folder" in capsys.readouterr().err
    assert list((tmp_path / "elsewhere").iterdir()) == []
