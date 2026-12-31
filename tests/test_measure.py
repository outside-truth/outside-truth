"""`measure`: errors out of cases per class, and no rate where there are too few cases."""

import json
import os
import subprocess
import sys

import pytest
from toy import write_project

from outside_truth.cli import main


def measure(declaration, *args):
    report = declaration.parent / "out.report.json"
    status = main(["measure", str(declaration), "--report", str(report), *args])
    return status, json.loads(report.read_text()) if report.exists() else None


def rows(report):
    return {row["class"]: row for row in report["classes"]}


def test_a_right_pipeline_has_no_errors_and_an_interval(tmp_path):
    status, report = measure(write_project(tmp_path / "p"))
    assert status == 0
    many = rows(report)["many"]
    assert (many["errors"], many["cases"], many["measured"], many["rate"]) == (0, 6, True, 0.0)
    assert many["interval"] == pytest.approx([0.0, 0.4593], abs=1e-4)


def test_a_wrong_answer_is_counted_named_and_fails_the_command(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", wrong={"many.3": 8.1}))
    assert status == 1
    many = rows(report)["many"]
    assert (many["errors"], many["rate"]) == (1, 1 / 6)
    assert many["interval"] == pytest.approx([0.0042, 0.6412], abs=1e-4)
    assert report["wrong"] == [{"case": "many.3", "expected": 8.0, "got": 8.1}]
    # The two bounds are 0.0042 and 0.6412: small rates keep two digits, the others are whole.
    said = capsys.readouterr()
    out = said.out
    assert "many  1 of 6 wrong (17%), 95% interval 0.42% to 64%\n" in out
    assert "The intervals hold only under the binomial model" in out
    assert "A first run may install packages" in said.err
    assert "Wrong: many.3: the truth is 8.0, the pipeline gave 8.1\n" in out


def test_a_class_under_the_minimum_gets_a_reason_and_no_rate(tmp_path, capsys):
    _, report = measure(write_project(tmp_path / "p"))
    few = rows(report)["few"]
    assert few["measured"] is False
    assert "rate" not in few and "interval" not in few
    assert "  few   0 of 2 wrong; no rate, the minimum is 5 cases\n" in capsys.readouterr().out


def test_an_error_seen_in_an_unmeasured_class_is_not_hidden(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", wrong={"few.0": 0.0}))
    assert status == 1
    assert rows(report)["few"]["errors"] == 1
    assert "rate" not in rows(report)["few"]
    assert "  few   1 of 2 wrong; no rate" in capsys.readouterr().out


def test_a_difference_inside_the_tolerance_is_right(tmp_path):
    status, _ = measure(write_project(tmp_path / "p", wrong={"many.3": 8.000001}))
    assert status == 0


@pytest.mark.parametrize("answer", ["float('nan')", "'8.0'", "None"])
def test_an_answer_that_is_not_the_number_is_wrong(tmp_path, answer):
    status, report = measure(write_project(tmp_path / "p", wrong=f"{{'many.3': {answer}}}"))
    assert (status, rows(report)["many"]["errors"]) == (1, 1)


def test_a_case_without_an_answer_is_wrong(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    script = declaration.parent / "double.py"
    script.write_text(script.read_text().replace("WRONG = {}", "WRONG = {}; answers.pop('many.3')"))
    status, report = measure(declaration)
    assert status == 1
    assert report["wrong"] == [{"case": "many.3", "expected": 8.0, "got": None}]
    assert "the truth is 8.0, the pipeline gave no answer\n" in capsys.readouterr().out


HELD_OUT = """
[held_out]
match = ["many.0", "few.*"]
reason = "kept from tuning"
"""


def test_held_out_cases_are_left_out_and_said_so(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", extra=HELD_OUT, wrong={"many.0": 0.0}))
    assert (status, report["part"]) == (0, "open")
    assert (rows(report)["many"]["cases"], rows(report)["many"]["not_scored"]) == (5, 1)
    out = capsys.readouterr().out
    assert "Part:      open (every case that is not held out)\n" in out
    assert "  many  0 of 5 wrong (0%), 95% interval 0% to 52%; 1 more held out\n" in out
    assert "  few   no cases; no rate, the minimum is 5 cases; 2 more held out\n" in out


def test_the_held_out_part_gives_counts_and_no_names(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", extra=HELD_OUT, wrong={"many.0": 0.0})
    status, report = measure(declaration, "--held-out")
    assert (status, report["part"]) == (1, "held-out")
    assert rows(report)["many"]["errors"] == 1
    assert "wrong" not in report
    out = capsys.readouterr().out
    assert "Part:      held-out (only the cases set aside)\n" in out
    said = "1 of 1 wrong; no rate, the minimum is 5 cases; 5 more in the open part"
    assert f"  many  {said}\n" in out
    assert "many.0" not in out


def test_a_truth_file_that_changed_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "data" / "doubles.json").write_text('{"many.0": 3}')
    status, report = measure(declaration)
    assert (status, report) == (2, None)
    assert "doubles.json" in capsys.readouterr().err


def test_a_pipeline_that_fails_gives_no_report(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "double.py").write_text("raise SystemExit('disk full')")
    status, report = measure(declaration)
    assert (status, report) == (2, None)
    err = capsys.readouterr().err
    assert "double" in err and "disk full" in err


def test_a_case_in_no_class_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('match = ["few.*"]', 'match = ["fw.*"]'))
    assert measure(declaration)[0] == 2
    assert "few.0" in capsys.readouterr().err


def test_a_case_in_two_classes_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('["few.*"]', '["few.*", "many.0"]'))
    assert measure(declaration) == (2, None)
    assert "many.0 is in many and few" in capsys.readouterr().err


def test_a_minimum_of_no_cases_is_refused(tmp_path, capsys):
    assert measure(write_project(tmp_path / "p", minimum=0)) == (2, None)
    assert "minimum_cases must be 1 or more" in capsys.readouterr().err


def test_a_bound_file_that_changes_during_the_run_gives_no_report(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    with (declaration.parent / "double.py").open("a") as f:
        f.write("Path('helper.py').write_text('# changed')\n")
    assert measure(declaration) == (2, None)
    assert "changed while the pipeline ran" in capsys.readouterr().err


def test_a_misspelt_key_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", extra='\n[heldout]\nmatch = ["many.0"]\n')
    assert measure(declaration)[0] == 2
    assert "heldout" in capsys.readouterr().err


def test_a_held_out_pattern_that_matches_nothing_is_refused(tmp_path, capsys):
    extra = HELD_OUT.replace("many.0", "mnay.0")
    assert measure(write_project(tmp_path / "p", extra=extra))[0] == 2
    assert "mnay.0" in capsys.readouterr().err


@pytest.mark.parametrize("folder", [False, True])
def test_a_bound_pattern_that_matches_no_file_is_refused(tmp_path, capsys, folder):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "helper.py").unlink()
    if folder:
        (declaration.parent / "helper.py").mkdir()
    assert measure(declaration)[0] == 2
    assert "helper.py" in capsys.readouterr().err


def test_nothing_measured_is_not_a_pass(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", minimum=7))
    assert status == 2
    assert not any(row["measured"] for row in report["classes"])
    assert "No class was measured" in capsys.readouterr().out


@pytest.mark.parametrize(
    "command", ['["{python}", "--no-such-option"]', '["{python}", "-c", ""]', '["no-such-program"]']
)
def test_a_tool_whose_version_is_unknown_cannot_be_bound(tmp_path, capsys, command):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('["{python}", "--version"]', command))
    assert measure(declaration)[0] == 2
    assert "python" in capsys.readouterr().err


COPY_STEP = 'command = ["{python}", "copy.py", '


@pytest.mark.parametrize(
    ("command", "bound"),
    [
        (COPY_STEP, True),
        ('command = ["{python}", "./copy.py", ', True),
        ('command = ["/usr/bin/env", "{python}", "copy.py", ', True),
        ('command = ["/usr/bin/env", "{python}", "../outside.py", ', False),
        ('command = ["{python}", "ABSOLUTE/copy.py", ', False),
        ('command = ["{python}", "cp", ', False),
        ("""command = ["sh", "-c", "$0 copy.py $1 $2 #LONG", "{python}", """, False),
    ],
)
def test_only_a_word_that_is_a_files_path_in_the_folder_is_bound(tmp_path, capsys, command, bound):
    declaration = write_project(tmp_path / "p")
    root = declaration.parent
    (tmp_path / "outside.py").write_text((root / "copy.py").read_text())
    (root / "cp").mkdir()
    (root / "cp" / "__main__.py").write_text((root / "copy.py").read_text())
    command = command.replace("ABSOLUTE", str(root)).replace("LONG", "x" * 2000)
    declaration.write_text(declaration.read_text().replace(COPY_STEP, command))
    status, report = measure(declaration)
    assert status == 0
    files = {"data/doubles.json", "double.py", "helper.py", "read.py", "truth.toml"}
    # Python imports the `__main__.py` of a folder, so that one is bound as an import.
    files |= {"cp/__main__.py"} if '"cp"' in command else set()
    assert set(report["bound"]["files"]) == files | ({"copy.py"} if bound else set())
    # An omission can be seen without opening the report.
    out = capsys.readouterr().out
    assert ("copy.py" in out) == bound
    assert "helper.py" in out and "Bound tools: python" in out


def test_the_files_of_every_pipeline_and_every_match_of_a_pattern_are_bound(tmp_path):
    other = """
[[pipeline.other.step]]
name = "all"
command = ["{python}", "other.py", "{inputs}", "{results}"]
output = "{results}"
"""
    declaration = write_project(tmp_path / "p", extra=other)
    root = declaration.parent
    declaration.write_text(declaration.read_text().replace('["helper.py"]', '["*.txt"]'))
    for name in ("other.py", "a.txt", "b.txt"):
        (root / name).touch()
    _, report = measure(declaration, "--pipeline", "main")
    assert {"copy.py", "other.py", "a.txt", "b.txt"} <= set(report["bound"]["files"])


def test_two_classes_with_one_name_are_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('name = "few"', 'name = "many"'))
    assert measure(declaration) == (2, None)
    assert "two classes are named many" in capsys.readouterr().err


def test_a_null_expected_value_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    with (declaration.parent / "read.py").open("a") as f:
        f.write("rows['many.3'] = None\ncases.write_text(json.dumps(rows))\n")
    assert measure(declaration) == (2, None)
    err = capsys.readouterr().err
    assert "many.3" in err and "null" in err


@pytest.mark.parametrize(
    "output",
    ["numbers.txt", "/tmp/numbers.txt", "{work}/../numbers.txt", "{work}numbers.txt", "{inputs}/n"],
)
def test_an_output_that_an_earlier_run_may_have_left_is_refused(tmp_path, capsys, output):
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    text = text.replace('output = "{work}/numbers.txt"', f'output = "{output}"')
    declaration.write_text(text)
    assert measure(declaration) == (2, None)
    err = capsys.readouterr().err
    assert "copy" in err and "must be under {work}/" in err


@pytest.mark.parametrize("output", ["{results}", "{work}/results.json", "{work}//Results.json"])
def test_two_steps_with_one_output_are_refused(tmp_path, capsys, output):
    """The second could write nothing and pass on the first one's file."""
    declaration = write_project(tmp_path / "p")
    text = declaration.read_text()
    declaration.write_text(text.replace("{work}/numbers.txt", output))
    assert measure(declaration) == (2, None)
    assert "two steps have the same output" in capsys.readouterr().err


def test_an_empty_held_out_table_is_refused(tmp_path, capsys):
    assert measure(write_project(tmp_path / "p", extra="\n[held_out]\n")) == (2, None)
    assert "[held_out]: match is missing" in capsys.readouterr().err


def test_the_reason_for_holding_out_is_printed(tmp_path, capsys):
    measure(write_project(tmp_path / "p", extra=HELD_OUT))
    assert "kept from tuning" in capsys.readouterr().out


def test_each_part_has_its_own_default_report(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    declaration = write_project(tmp_path / "p", extra=HELD_OUT, minimum=1)
    assert main(["measure", str(declaration)]) == 0
    assert main(["measure", str(declaration), "--held-out"]) == 0
    parts = {p.name: json.loads(p.read_text())["part"] for p in tmp_path.glob("*.report.json")}
    assert parts == {"main.report.json": "open", "main.held-out.report.json": "held-out"}


def test_saving_a_report_preserves_an_existing_part_file(tmp_path):
    declaration = write_project(tmp_path / "p")
    sibling = declaration.parent / "out.report.json.part"
    sibling.write_bytes(b"unfinished download")
    status, report = measure(declaration)
    assert (status, report["part"]) == (0, "open")
    assert sibling.read_bytes() == b"unfinished download"


def test_failed_report_replacement_leaves_no_temporary_file(tmp_path, monkeypatch, capsys):
    declaration = write_project(tmp_path / "p")
    before = set(declaration.parent.iterdir())

    def fail(source, destination):
        raise OSError("cannot replace report")

    monkeypatch.setattr(os, "replace", fail)
    assert measure(declaration) == (2, None)
    assert "cannot replace report" in capsys.readouterr().err
    assert set(declaration.parent.iterdir()) == before


def test_the_report_says_what_it_was_measured_against(tmp_path):
    _, report = measure(write_project(tmp_path / "p"))
    assert report["truth"] == {
        "name": "Doubles",
        "source": "https://example.org/doubles",
        "version": "1",
        "established_by": "arithmetic",
        "does_not_cover": ["negative numbers"],
    }
    rules = report["bound"]["rules"]
    assert (rules["relative_tolerance"], rules["absolute_tolerance"]) == (1e-6, 0.0)
    assert (rules["minimum_cases"], rules["class few"]) == (5, ["few.*"])


def test_an_unexpected_error_is_not_a_finding(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", wrong=f"{{'many.3': {10**400}}}")
    assert measure(declaration) == (2, None)
    assert "OverflowError" in capsys.readouterr().err


def edit_unseen(path, text):
    """Rewrite a file to the same length and time, which Python takes for no edit."""
    old = path.stat()
    assert len(text) == old.st_size
    path.write_text(text)
    os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns))


@pytest.fixture
def cached(tmp_path, monkeypatch):
    """The toy with an imported helper, of which Python has kept a compiled copy."""
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)
    declaration = write_project(tmp_path / "p")
    root = declaration.parent
    (root / "helper.py").write_text("FACTOR = 2\n")
    script = root / "double.py"
    script.write_text(script.read_text().replace("2 * float(v)", "FACTOR * float(v)"))
    script.write_text("from helper import FACTOR\n" + script.read_text())
    subprocess.run([sys.executable, "-c", "import helper"], cwd=root, check=True)
    (copy,) = (root / "__pycache__").iterdir()
    return declaration, root / "helper.py", copy


def test_a_step_runs_the_code_that_is_there_now(cached):
    declaration, helper, copy = cached
    before = copy.read_bytes()
    assert measure(declaration)[0] == 0
    edit_unseen(helper, "FACTOR = 3\n")
    status, report = measure(declaration)
    assert (status, rows(report)["many"]["errors"]) == (1, 6)
    assert [p.read_bytes() for p in copy.parent.iterdir()] == [before]


def test_a_version_command_runs_the_code_that_is_there_now(cached, capsys):
    declaration, helper, _ = cached
    text = declaration.read_text().replace('files = ["helper.py"]\n', "")
    declaration.write_text(text.replace('"--version"]', '"versions.py"]'))
    (declaration.parent / "versions.py").write_text("import helper; print(helper.FACTOR)\n")
    assert measure(declaration)[0] == 0
    edit_unseen(helper, "FACTOR = 3\n")
    assert main(["check", str(declaration.parent / "out.report.json")]) == 1
    assert "tools python: was 2, now 3" in capsys.readouterr().out


def test_a_step_runs_a_module_that_an_earlier_step_rewrote_unseen(tmp_path):
    """The first step makes a module, imports it and makes it anew, as long and as old as before."""
    declaration = write_project(tmp_path / "p")
    root = declaration.parent
    with (root / "copy.py").open("a") as f:
        f.write(
            "import importlib, os\nmodule = Path('made.py')\n"
            "for factor in (3, 2):\n"
            "    module.write_text(f'FACTOR = {factor}\\n')\n"
            "    os.utime(module, (1, 1))\n"
            "    factor == 3 and importlib.import_module('made')\n"
        )
    script = root / "double.py"
    script.write_text(script.read_text().replace("2 * float(v)", "FACTOR * float(v)"))
    script.write_text("from made import FACTOR\n" + script.read_text())
    status, report = measure(declaration)
    assert (status, rows(report)["many"]["errors"]) == (0, 0)


@pytest.mark.parametrize("value", ["inf", "nan", "-1e-6"])
@pytest.mark.parametrize("key", ["relative_tolerance", "absolute_tolerance"])
def test_a_tolerance_that_is_no_size_is_refused(tmp_path, capsys, key, value):
    declaration = write_project(tmp_path / "p", wrong={"many.3": 0.0})
    text = declaration.read_text().replace("relative_tolerance = 1e-6", "relative_tolerance = 0")
    text = text.replace("[measure]", "absolute_tolerance = 0\n\n[measure]")
    declaration.write_text(text.replace(f"{key} = 0", f"{key} = {value}"))
    assert measure(declaration) == (2, None)
    assert f"{key} must be a finite number, 0 or more" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("relative", "absolute", "said"),
    [
        ("1e-6", "0", "within 0.0001% of the truth"),
        ("0", "0.5", "within 0.5 of the truth"),
        ("0.01", "0.00005", "within 5e-05 or 1% of the truth"),
        ("0", "0", "equal to the truth"),
    ],
)
def test_the_tolerance_is_printed(tmp_path, capsys, relative, absolute, said):
    declaration = write_project(tmp_path / "p")
    tolerances = f"relative_tolerance = {relative}\nabsolute_tolerance = {absolute}"
    text = declaration.read_text().replace("relative_tolerance = 1e-6", tolerances)
    declaration.write_text(text)
    measure(declaration)
    assert f"Right if:  {said}\n" in capsys.readouterr().out


def test_answers_that_belong_to_no_case_are_named(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", wrong="{}; answers |= {'x.2': 1, 'x.1': 2}")
    status, report = measure(declaration)
    assert (status, report["of_no_case"]) == (0, ["x.1", "x.2"])
    assert "Answers that belong to no case of the truth: 2 (x.1, x.2)\n" in capsys.readouterr().out


@pytest.mark.parametrize("does", ["print(time.time_ns())", "print(sys.pycache_prefix)"])
def test_a_version_that_differs_each_time_is_named(tmp_path, capsys, does):
    declaration = write_project(tmp_path / "p")
    command = f'["{{python}}", "-c", "import sys, time; {does}"]'
    declaration.write_text(declaration.read_text().replace('["{python}", "--version"]', command))
    assert measure(declaration) == (2, None)
    assert "changed while the pipeline ran: tools python: was " in capsys.readouterr().err


def test_the_reason_why_a_version_command_failed_is_said(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    command = """["{python}", "-c", "import sys; sys.exit('trying\\\\nno network')"]"""
    declaration.write_text(declaration.read_text().replace('["{python}", "--version"]', command))
    assert measure(declaration) == (2, None)
    assert "python gives no version: exit status 1: no network\n" in capsys.readouterr().err
