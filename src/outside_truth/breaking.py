"""Breaking on purpose: cut one step's output short and see what the pipeline says."""

from pathlib import Path
from typing import Any

from .declaration import Declaration, Step
from .running import NoResult, PipelineFailed, run_pipeline
from .scoring import right

REPORTED, NOT_REPORTED = "reported as a failure", "NOT REPORTED"


def cut_short(path: Path, work: Path) -> str:
    """Keep the first half, up to a line's end where there is one, and say how much was kept.

    A cut inside a line is the easier one to notice, since the broken line may not parse.
    The half is a new file: the old one may be a link to a file of the user's, or to the inputs.
    """
    if not path.parent.resolve().is_relative_to(work.resolve()):
        raise PipelineFailed("a link puts its output outside {work}")
    whole, mode = path.read_bytes(), path.stat().st_mode
    if not whole:
        raise PipelineFailed("its output is empty")
    half = whole[: len(whole) // 2]
    kept = half[: half.rfind(b"\n") + 1] or half
    path.unlink()
    path.write_bytes(kept)
    path.chmod(mode)
    return f"{len(kept)} of {len(whole)} bytes kept"


def break_steps(
    declaration: Declaration, steps: list[Step], expected: dict[str, Any], inputs: Path, work: Path
) -> list[dict[str, Any]]:
    """For each step but the last, whether a later step reported that its output was cut short."""
    if len(steps) == 1:
        raise PipelineFailed("a pipeline with a single step has no later step to report a cut")
    whole = run_pipeline(declaration, steps, inputs, work / "whole")
    if missing := [case for case in expected if case not in whole]:
        raise PipelineFailed(f"unbroken, it gives no answer for {len(missing)} cases")
    out = []
    for number, broken in enumerate(steps[:-1]):
        cut, folder = "", work / f"cut-{number}"

        def after(step: Step, output: Path, broken: Step = broken, folder: Path = folder) -> None:
            nonlocal cut
            if step is broken:
                cut = cut_short(output, folder)

        row = {"step": broken.name}
        try:
            answers = run_pipeline(declaration, steps, inputs, folder, after)
        except PipelineFailed as failure:
            if not cut:
                raise PipelineFailed(f"no verdict, {broken.name} was not cut: {failure}") from None
            verdict = NOT_REPORTED if isinstance(failure, NoResult) else REPORTED
            row |= {"verdict": verdict, "said": str(failure)}
        else:
            lost = sum(case not in answers for case in expected)
            changed = sum(
                case in answers and not right(whole[case], answers[case], declaration)
                for case in expected
            )
            said = f"exit status 0 and a full result; {changed} of {len(expected)} answers changed"
            if lost:
                said = f"exit status 0, but {lost} of {len(expected)} answers are missing"
            row |= {"verdict": NOT_REPORTED, "said": said}
        out.append(row | {"cut": cut})
    return out
