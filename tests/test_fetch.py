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


def test_bytes_that_do_not_match_are_never_on_the_disk(tmp_path, served):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    data.unlink()
    data.parent.rmdir()
    served["body"] = b"something else"
    assert cli.main(["fetch", str(declaration)]) == 2
    assert not data.parent.exists()


def test_a_file_that_is_already_right_is_not_downloaded(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    assert cli.main(["fetch", str(declaration)]) == 0
    assert "already here" in capsys.readouterr().out


def test_an_existing_file_with_other_bytes_is_refused_and_kept(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.write_text("someone's work")
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "move it away" in capsys.readouterr().err
    assert data.read_text() == "someone's work"


@pytest.mark.parametrize("name", ["doubles.json", "doubles.json.part"])
def test_a_link_shipped_in_the_folder_is_not_written_through(tmp_path, served, name):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.unlink()
    victim = tmp_path / "victim"
    victim.write_text("mine")
    data.with_name(name).symlink_to(victim)
    cli.main(["fetch", str(declaration)])
    assert victim.read_text() == "mine"
    assert data.with_name(name).is_symlink()


def test_a_dangling_link_inside_the_folder_is_not_written_through(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.unlink()
    data.symlink_to(declaration.parent / "new.py")
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "move it away" in capsys.readouterr().err
    assert not (declaration.parent / "new.py").exists()


def test_the_final_file_is_created_and_never_replaced(tmp_path, served, monkeypatch):
    """Something appears at the path while the download runs."""
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    body = data.read_bytes()
    data.unlink()

    def appears(*_, **__):
        data.write_text("someone's work")
        return io.BytesIO(body)

    monkeypatch.setattr(cli.urllib.request, "urlopen", appears)
    assert cli.main(["fetch", str(declaration)]) == 2
    assert data.read_text() == "someone's work"


def test_a_write_that_fails_partway_leaves_nothing(tmp_path, served):
    resource = pytest.importorskip("resource")
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.unlink()
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (len(served["body"]) // 2, hard))
    try:
        status = cli.main(["fetch", str(declaration)])
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
    assert status == 2
    assert list(data.parent.iterdir()) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('path = "doubles.json"', 'path = "../../outside.json"'),
        ('directory = "data"', 'directory = ".."'),
        ('directory = "data"', 'directory = "/tmp"'),
        ('path = "doubles.json"', 'path = ".."'),
    ],
)
def test_a_path_that_leaves_the_folder_is_refused(tmp_path, served, capsys, old, new):
    declaration = write_project(tmp_path / "p")
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    declaration.write_text(declaration.read_text().replace(old, new))
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "the declaration's folder" in capsys.readouterr().err
    assert not (tmp_path / "outside.json").exists()
    assert not list(tmp_path.glob("*.part"))


def test_a_link_that_leaves_the_folder_is_not_written_through(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data"
    served["body"] = (data / "doubles.json").read_bytes()
    (data / "doubles.json").unlink()
    data.rmdir()
    (tmp_path / "elsewhere").mkdir()
    data.symlink_to(tmp_path / "elsewhere")
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "the declaration's folder" in capsys.readouterr().err
    assert list((tmp_path / "elsewhere").iterdir()) == []
