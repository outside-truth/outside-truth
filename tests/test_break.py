"""`break`: a step cut short must come out as a failure that the pipeline itself reports."""

import sys

import pytest
from toy import write_project

from outside_truth.breaking import cut_short
from outside_truth.cli import main

SHORT = 'if lines[-1:] != ["end"]:\n    '

COLLECT = """
[[pipeline.main.step]]
name = "collect"
command = ["{python}", "collect.py", "{work}/doubled.json", "{results}"]
output = "{results}"
"""


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def when_cut(declaration, do):
    """Make `double` do this when its input is cut, instead of failing."""
    old = "if checks and lines"
    edit(declaration.parent / "double.py", old, f"{SHORT}{do}\n{old}")


def three_steps(root):
    """The toy with a third step, which copies what `double` wrote."""
    declaration = write_project(root, extra=COLLECT)
    text = declaration.read_text()
    head, tail = text.split('name = "double"')
    tail = tail.replace("{results}", "{work}/doubled.json", 2)
    declaration.write_text(f'{head}name = "double"{tail}')
    (root / "collect.py").write_text(
        "import sys\nfrom pathlib import Path\n"
        "Path(sys.argv[2]).write_text(Path(sys.argv[1]).read_text())\n"
    )
    return declaration


def verdicts(out):
    lines = [line.strip() for line in out.splitlines() if "bytes kept" in line]
    return {line.split(" (")[0]: line.split("): ")[1] for line in lines}


@pytest.mark.parametrize(
    ("whole", "kept"),
    [(b"ab\ncdefg\n", b"ab\n"), (b"abcdef", b"abc"), (b"x", b"")],
)
def test_the_cut_keeps_whole_lines_of_the_first_half_or_half_a_line(tmp_path, whole, kept):
    (tmp_path / "out").write_bytes(whole)
    said = cut_short(tmp_path / "out", tmp_path)
    assert (tmp_path / "out").read_bytes() == kept
    assert said == f"{len(kept)} of {len(whole)} bytes kept"


def test_a_later_step_that_fails_has_reported_the_cut(tmp_path, capsys):
    assert main(["break", str(write_project(tmp_path / "p"))]) == 0
    out = capsys.readouterr().out
    assert verdicts(out) == {"copy": "reported as a failure"}
    assert "step double: exit status 1: numbers cut short" in out


def test_the_last_output_is_not_cut_and_that_is_said(tmp_path, capsys):
    main(["break", str(write_project(tmp_path / "p"))])
    out = capsys.readouterr().out
    assert "double: not cut, because no step reads its output afterwards" in out


def test_a_full_result_with_changed_answers_is_not_reported(tmp_path, capsys):
    # An answer that is wrong with or without the cut has not changed.
    declaration = write_project(tmp_path / "p", checks=False, wrong={"many.0": 5.0})
    assert main(["break", str(declaration)]) == 1
    out = capsys.readouterr().out
    assert verdicts(out) == {"copy": "NOT REPORTED"}
    # The toy fills what it lost with zeros: the cut keeps 4 of 8 numbers.
    assert "4 of 8 answers changed" in out


@pytest.mark.parametrize(
    ("do", "said"),
    [
        ("sys.exit(0)", "step double: exit status 0, but it wrote no output"),
        ("out.write_text('{'); sys.exit(0)", "the results cannot be read"),
        ("out.write_text('[]'); sys.exit(0)", "the results are not a JSON object"),
        ("lines.append('end')", "4 of 8 answers are missing"),
    ],
)
def test_what_the_tool_noticed_is_not_credited_to_the_pipeline(tmp_path, capsys, do, said):
    declaration = write_project(tmp_path / "p")
    when_cut(declaration, do)
    assert main(["break", str(declaration)]) == 1
    out = capsys.readouterr().out
    assert verdicts(out) == {"copy": "NOT REPORTED"}
    assert said in out


def test_a_step_that_fails_after_a_silent_one_has_reported_the_cut(tmp_path, capsys):
    declaration = three_steps(tmp_path / "p")
    when_cut(declaration, "sys.exit(0)")
    main(["break", str(declaration)])
    out = capsys.readouterr().out
    assert verdicts(out)["copy"] == "reported as a failure"
    assert "step double: exit status 0, but it wrote no output; step collect: exit status 1" in out


def test_a_step_that_cannot_start_has_not_reported_anything(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    # The first step writes a program whose first line names its interpreter; the cut breaks it.
    program = f"#!{'/' * 60}{sys.executable}\nexec(open('double.py').read())\n"
    (declaration.parent / "copy.py").write_text(
        "import sys\nfrom pathlib import Path\nout = Path(sys.argv[2])\n"
        f"out.write_text({program!r})\nout.chmod(0o755)\n"
        "numbers = (Path(sys.argv[1]) / 'numbers.txt').read_text() + 'end\\n'\n"
        "out.with_name('plain.txt').write_text(numbers)\n"
    )
    edit(
        declaration,
        '["{python}", "double.py", "{work}/numbers.txt"',
        '["{work}/numbers.txt", "{work}/plain.txt"',
    )
    assert main(["break", str(declaration)]) == 1
    out = capsys.readouterr().out
    assert verdicts(out) == {"copy": "NOT REPORTED"}
    assert "step double: could not be started" in out


@pytest.mark.parametrize("start", [2, 3])
def test_a_failure_before_the_cut_is_no_verdict(tmp_path, capsys, start):
    """At start 2 the step to be cut fails; at start 3 the one before it does."""
    declaration = three_steps(tmp_path / "p")
    with (declaration.parent / "copy.py").open("a") as f:
        f.write(
            "count = Path('starts')\n"
            "count.write_text((count.read_text() if count.exists() else '') + 'x')\n"
            f"if len(count.read_text()) == {start}:\n    sys.exit('server busy')\n"
        )
    assert main(["break", str(declaration)]) == 2
    said = capsys.readouterr()
    assert "server busy" in said.err and "was not cut" in said.err
    assert said.out == ""


def test_a_missing_output_before_the_cut_is_no_verdict(tmp_path, capsys):
    declaration = three_steps(tmp_path / "p")
    with (declaration.parent / "copy.py").open("a") as f:
        f.write("if Path('ran').exists():\n    out.unlink()\nPath('ran').touch()\n")
    assert main(["break", str(declaration)]) == 2
    assert "step copy: exit status 0, but it wrote no output" in capsys.readouterr().err


def test_an_empty_output_cannot_be_cut(tmp_path, capsys):
    declaration = three_steps(tmp_path / "p")
    edit(declaration, 'output = "{work}/numbers.txt"', 'output = "{work}/log.txt"')
    with (declaration.parent / "copy.py").open("a") as f:
        f.write("out.with_name('log.txt').touch()\n")
    assert main(["break", str(declaration)]) == 2
    said = capsys.readouterr()
    assert "copy was not cut" in said.err and "empty" in said.err
    assert said.out == ""


LINKS = {
    "symbolic": "out.symlink_to(source)",
    "hard": "import os; os.link(source, out)",
    "copy": "out.write_bytes(source.read_bytes())",
}


def first_step(root, source, do):
    """Replace `copy.py`: `source` is a whole table of numbers, and `do` makes `out` from it."""
    rows = [f"many.{i} {i + 1}\n" for i in range(6)] + [f"few.{i} {i + 1}\n" for i in range(2)]
    (root / "raw.txt").write_text("".join(rows) + "end\n")
    edit(root / "read.py", "for k, v in rows.items())", 'for k, v in rows.items()) + "end\\n"')
    (root / "copy.py").write_text(
        f"import sys\nfrom pathlib import Path\nout = Path(sys.argv[2])\nsource = {source}\n{do}\n"
    )


@pytest.mark.parametrize("link", ["symbolic", "hard"])
def test_a_file_behind_a_link_is_never_cut(tmp_path, capsys, link):
    declaration = write_project(tmp_path / "p")
    first_step(declaration.parent, "Path('raw.txt').resolve()", LINKS[link])
    before = (declaration.parent / "raw.txt").read_bytes()
    assert main(["break", str(declaration)]) == 0
    assert (declaration.parent / "raw.txt").read_bytes() == before
    # What the next step reads is cut all the same.
    out = capsys.readouterr().out
    assert f"of {len(before)} bytes kept" in out and "numbers cut short" in out


def test_a_link_to_the_inputs_gives_the_same_rows_as_a_copy(tmp_path, capsys):
    """The inputs are shared by all the runs, so a cut there would spoil every later row."""
    said = {}
    for link, do in LINKS.items():
        declaration = write_project(tmp_path / link)
        first_step(declaration.parent, "Path(sys.argv[1], 'numbers.txt').resolve()", do)
        log = """[[pipeline.main.step]]
name = "log"
command = ["{python}", "log.py", "{work}/log.txt"]
output = "{work}/log.txt"

[[pipeline.main.step]]
name = "double\""""
        edit(declaration, '[[pipeline.main.step]]\nname = "double"', log)
        (declaration.parent / "log.py").write_text(
            "import sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text('all well')\n"
        )
        assert main(["break", str(declaration)]) == 1
        said[link] = capsys.readouterr().out
    assert verdicts(said["copy"]) == {"copy": "reported as a failure", "log": "NOT REPORTED"}
    assert said["symbolic"] == said["hard"] == said["copy"]


def test_an_output_in_a_linked_folder_is_not_cut(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    root = declaration.parent
    (root / "store").mkdir()
    edit(declaration, "{work}/numbers.txt", "{work}/store/numbers.txt")
    first_step(
        root,
        "Path('raw.txt').resolve()",
        "out.parent.symlink_to(Path('store').resolve())\nout.write_bytes(source.read_bytes())",
    )
    assert main(["break", str(declaration)]) == 2
    said = capsys.readouterr()
    assert "copy was not cut" in said.err and "outside {work}" in said.err
    assert said.out == ""
    assert (root / "store" / "numbers.txt").read_bytes() == (root / "raw.txt").read_bytes()


def test_the_cut_file_can_still_be_run(tmp_path, capsys):
    """A lost permission would fail the next step, and the cut would get the credit."""
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "copy.py").write_text(
        "import sys\nfrom pathlib import Path\nout = Path(sys.argv[2])\n"
        "whole = (Path(sys.argv[1]) / 'numbers.txt').read_text() + 'end\\n'\n"
        "out.with_name('plain.txt').write_text(whole)\n"
        f"start = '#!{sys.executable}\\nexec(open(\"double.py\").read())\\n'\n"
        "out.write_text(start + '#' * 2 * len(start))\nout.chmod(0o755)\n"
    )
    edit(
        declaration,
        '["{python}", "double.py", "{work}/numbers.txt"',
        '["{work}/numbers.txt", "{work}/plain.txt"',
    )
    assert main(["break", str(declaration)]) == 1
    assert "full result; 0 of 8 answers changed" in capsys.readouterr().out


def test_a_single_step_cannot_be_tried(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    before, _, last = declaration.read_text().split("[[pipeline.main.step]]")
    declaration.write_text(f"{before}[[pipeline.main.step]]{last}")
    assert main(["break", str(declaration)]) == 2
    assert "single step" in capsys.readouterr().err


def test_a_pipeline_that_fails_unbroken_cannot_be_tried(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "copy.py").write_text("raise SystemExit(3)")
    assert main(["break", str(declaration)]) == 2
    assert "copy" in capsys.readouterr().err


def test_a_pipeline_that_loses_an_answer_unbroken_cannot_be_tried(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    edit(declaration.parent / "double.py", "WRONG = {}", "WRONG = {}; answers.pop('many.3')")
    assert main(["break", str(declaration)]) == 2
    assert "unbroken, it gives no answer for 1 cases" in capsys.readouterr().err
