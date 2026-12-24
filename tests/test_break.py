"""`break`: a step cut short must come out as a failure, not as a result."""

from toy import write_project

from outside_truth.cli import main


def test_a_pipeline_that_notices_passes(tmp_path, capsys):
    assert main(["break", str(write_project(tmp_path / "p"))]) == 0
    out = capsys.readouterr().out
    assert "numbers cut short" in out
    assert "NOT NOTICED" not in out


def test_a_pipeline_that_gives_a_result_anyway_is_reported(tmp_path, capsys):
    assert main(["break", str(write_project(tmp_path / "p", checks=False))]) == 1
    out = capsys.readouterr().out
    assert "NOT NOTICED" in out
    # The toy fills what it lost with zeros: the cut keeps 4 of 8 numbers.
    assert "4 of 8 answers changed" in out


def test_a_pipeline_that_fails_unbroken_cannot_be_tried(tmp_path, capsys):
    declaration = write_project(tmp_path / "p")
    (declaration.parent / "copy.py").write_text("raise SystemExit(3)")
    assert main(["break", str(declaration)]) == 2
    assert "copy" in capsys.readouterr().err


def test_a_cut_final_file_is_not_credited_to_the_pipeline(tmp_path, capsys):
    main(["break", str(write_project(tmp_path / "p"))])
    copy, double = [line for line in capsys.readouterr().out.splitlines() if "bytes kept" in line]
    assert copy.endswith("reported as a failure")
    assert double.endswith("no usable result")
