"""`measure`: errors out of cases per class, and no rate where there are too few cases."""

import json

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
    assert rows(report)["many"]["errors"] == 1
    assert report["wrong"] == [{"case": "many.3", "expected": 8.0, "got": 8.1}]
    assert "1 of 6 wrong" in capsys.readouterr().out


def test_a_class_under_the_minimum_gets_a_reason_and_no_rate(tmp_path, capsys):
    _, report = measure(write_project(tmp_path / "p"))
    few = rows(report)["few"]
    assert few["measured"] is False
    assert few["reason"] == "2 cases, the minimum is 5"
    assert "rate" not in few and "interval" not in few
    assert "not measured" in capsys.readouterr().out


def test_an_error_seen_in_an_unmeasured_class_is_not_hidden(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", wrong={"few.0": 0.0}))
    assert status == 1
    assert rows(report)["few"]["errors"] == 1
    assert "rate" not in rows(report)["few"]
    assert "1 of them wrong" in capsys.readouterr().out


def test_a_difference_inside_the_tolerance_is_right(tmp_path):
    status, _ = measure(write_project(tmp_path / "p", wrong={"many.3": 8.000001}))
    assert status == 0


@pytest.mark.parametrize("answer", ["float('nan')", "'8.0'", "None"])
def test_an_answer_that_is_not_the_number_is_wrong(tmp_path, answer):
    status, report = measure(write_project(tmp_path / "p", wrong=f"{{'many.3': {answer}}}"))
    assert (status, rows(report)["many"]["errors"]) == (1, 1)


def test_a_case_without_an_answer_is_wrong(tmp_path):
    declaration = write_project(tmp_path / "p")
    script = declaration.parent / "double.py"
    script.write_text(script.read_text().replace("WRONG = {}", "WRONG = {}; answers.pop('many.3')"))
    status, report = measure(declaration)
    assert status == 1
    assert report["wrong"] == [{"case": "many.3", "expected": 8.0, "got": None}]


HELD_OUT = """
[held_out]
match = ["many.0", "few.*"]
reason = "kept from tuning"
"""


def test_held_out_cases_are_left_out_and_said_so(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", extra=HELD_OUT, wrong={"many.0": 0.0}))
    assert (status, report["part"]) == (0, "open")
    assert rows(report)["many"]["cases"] == 5
    assert "3 held-out cases were not scored" in capsys.readouterr().out


def test_the_held_out_part_gives_counts_and_no_names(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", extra=HELD_OUT, wrong={"many.0": 0.0})
    status, report = measure(declaration, "--held-out")
    assert (status, report["part"]) == (1, "held-out")
    assert rows(report)["many"]["errors"] == 1
    assert "wrong" not in report
    assert "many.0" not in capsys.readouterr().out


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


def test_a_misspelt_key_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p", extra='\n[heldout]\nmatch = ["many.0"]\n')
    assert measure(declaration)[0] == 2
    assert "heldout" in capsys.readouterr().err


def test_a_held_out_pattern_that_matches_nothing_is_refused(tmp_path, capsys):
    extra = HELD_OUT.replace("many.0", "mnay.0")
    assert measure(write_project(tmp_path / "p", extra=extra))[0] == 2
    assert "mnay.0" in capsys.readouterr().err


def test_a_bound_pattern_that_matches_nothing_is_refused(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "helper.py").unlink()
    assert measure(declaration)[0] == 2
    assert "helper.py" in capsys.readouterr().err


def test_a_class_that_is_all_held_out_says_so(tmp_path):
    _, report = measure(write_project(tmp_path / "p", extra=HELD_OUT))
    assert rows(report)["few"]["reason"] == (
        "0 cases in this part and 2 in the other, the minimum is 5"
    )


def test_nothing_measured_is_not_a_pass(tmp_path, capsys):
    status, report = measure(write_project(tmp_path / "p", minimum=7))
    assert status == 2
    assert not any(row["measured"] for row in report["classes"])
    assert "No class was measured" in capsys.readouterr().out


def test_a_tool_whose_version_is_unknown_cannot_be_bound(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    declaration.write_text(declaration.read_text().replace('"--version"', '"--no-such-option"'))
    assert measure(declaration)[0] == 2
    assert "python" in capsys.readouterr().err
