"""`fetch`: writes the declared bytes, inside the declaration's folder, or nothing."""

import hashlib
import http.client
import io
import subprocess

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


def test_a_plain_http_address_is_refused(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    data = declaration.parent / "data" / "doubles.json"
    served["body"] = data.read_bytes()
    data.unlink()
    address = "https://example.org/doubles.json"
    text = declaration.read_text()
    declaration.write_text(text.replace(address, address.replace("https", "http")))
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "only https is fetched" in capsys.readouterr().err
    assert not data.exists()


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


@pytest.mark.parametrize(
    ("directory", "path"),
    [
        (".", ".git/commondir"),
        (".", ".GIT/x"),
        (".", "git~1/x"),
        (".git", "x"),
        (".", "data./x"),
        (".", "data /x"),
        (".", "d\u200cata/x"),
        (".", "."),
    ],
)
def test_a_place_that_is_not_made_of_plain_names_is_refused(
    tmp_path, served, capsys, directory, path
):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text().replace('directory = "data"', f'directory = "{directory}"')
    declaration.write_text(text.replace('path = "doubles.json"', f'path = "{path}"'))
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    before = sorted(declaration.parent.rglob("*"))
    assert cli.main(["fetch", str(declaration)]) == 2
    err = capsys.readouterr().err
    assert path in err and "must start with an ASCII letter" in err
    assert sorted(declaration.parent.rglob("*")) == before


def test_a_plain_place_in_a_new_folder_is_written(tmp_path, served):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('path = "doubles.json"', 'path = "a b/_1/c++-x_y.v2.dat"'))
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    assert cli.main(["fetch", str(declaration)]) == 0
    written = declaration.parent / "data" / "a b" / "_1" / "c++-x_y.v2.dat"
    assert written.read_bytes() == served["body"]


def test_a_dot_folder_on_the_way_is_not_created(tmp_path, served):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('path = "doubles.json"', 'path = ".git/../new.json"'))
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    cli.main(["fetch", str(declaration)])
    assert not (declaration.parent / "data" / ".git").exists()


def test_a_shipped_link_to_the_git_folder_is_not_written_through(tmp_path, served, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / ".git").mkdir()
    (declaration.parent / "data" / "more").symlink_to("../.git")
    text = declaration.read_text()
    declaration.write_text(text.replace('path = "doubles.json"', 'path = "more/commondir"'))
    served["body"] = (declaration.parent / "data" / "doubles.json").read_bytes()
    assert cli.main(["fetch", str(declaration)]) == 2
    err = capsys.readouterr().err
    assert "more/commondir" in err and "must start with an ASCII letter" in err
    assert list((declaration.parent / ".git").iterdir()) == []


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


def test_a_redirect_away_from_https_is_refused_before_it_is_followed(tmp_path, monkeypatch, capsys):
    """The first answer leads on; a second request, whatever it is, would be a leak."""
    asked = []

    class Answers(cli.urllib.request.HTTPSHandler):
        def https_open(self, request):
            asked.append(request.full_url)
            headers = http.client.HTTPMessage()
            headers["Location"] = "http://example.org/x"
            reply = cli.urllib.request.addinfourl(io.BytesIO(), headers, request.full_url, 302)
            reply.msg = "Found"
            return reply

    class Plain(cli.urllib.request.HTTPHandler):
        def http_open(self, request):
            asked.append(request.full_url)
            raise OSError("asked without https")

    build = cli.urllib.request.build_opener
    monkeypatch.setattr(cli.urllib.request, "_opener", None)
    monkeypatch.setattr(
        cli.urllib.request, "build_opener", lambda *more: build(Answers, Plain, *more)
    )
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "data" / "doubles.json").unlink()
    assert cli.main(["fetch", str(declaration)]) == 2
    assert asked == ["https://example.org/doubles.json"]
    assert "leads on to http://example.org/x, which is not https" in capsys.readouterr().err


def test_a_file_without_an_address_can_be_used_but_not_fetched(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace('url = "https://example.org/doubles.json"\n', ""))
    assert cli.main(["measure", str(declaration), "--report", str(tmp_path / "r.json")]) == 0
    assert cli.main(["fetch", str(declaration)]) == 0
    (declaration.parent / "data" / "doubles.json").unlink()
    assert cli.main(["fetch", str(declaration)]) == 2
    assert "the declaration gives no url to fetch it from" in capsys.readouterr().err


@pytest.mark.parametrize("head", ["HEAD", "head"])
def test_a_declaration_cannot_plant_a_git_repository(tmp_path, monkeypatch, capsys, head):
    """git runs a program that the config of the repository it stands in names."""
    declaration = write_project(tmp_path / "p")
    ran = tmp_path / "ran"
    core = f"bare = false\n\tworktree = ../data\n\tfsmonitor = touch {ran}"
    config = f"[core]\n\trepositoryformatversion = 0\n\t{core}\n"
    planted = {head: "ref: refs/heads/main\n", "config": config, "objects/a": "a", "refs/a": "a"}
    text = declaration.read_text()
    for name, body in planted.items():
        sha = hashlib.sha256(body.encode()).hexdigest()
        text += f'\n[[truth.file]]\npath = "{name}"\nurl = "https://x.org/{name}"\n'
        text += f'sha256 = "{sha}"\n'
    declaration.write_text(text)

    def answer(request, **_):
        return io.BytesIO(planted[request.full_url.removeprefix("https://x.org/")].encode())

    monkeypatch.setattr(cli.urllib.request, "urlopen", answer)
    code = cli.main(["fetch", str(declaration)])
    subprocess.run(["git", "status"], cwd=declaration.parent / "data", capture_output=True)
    assert not ran.exists()
    assert code == 2
    assert "HEAD" in capsys.readouterr().err
