"""Breaking on purpose: cut one step's output short and see what the pipeline says."""

from pathlib import Path
from typing import Any

from .declaration import Declaration, Step
from .running import NoResult, PipelineFailed, run_pipeline
from .scoring import right

REPORTED, UNUSABLE, NOT_NOTICED = "reported as a failure", "no usable result", "NOT NOTICED"


def cut_short(path: Path) -> str:
    """Keep the first half, up to a line's end where there is one, and say how much was kept.

    A cut inside a line is the easier one to notice, since the broken line may not parse.
    """
    whole = path.read_bytes()
    half = whole[: len(whole) // 2]
    kept = half[: half.rfind(b"\n") + 1] or half
    path.write_bytes(kept)
    return f"{len(kept)} of {len(whole)} bytes kept"


def break_steps(
    declaration: Declaration, steps: list[Step], expected: dict[str, Any], inputs: Path, work: Path
) -> list[dict[str, Any]]:
    """For each step in turn, what came of a run with its output cut short."""
    whole = run_pipeline(declaration, steps, inputs, work / "whole")
    if missing := [case for case in expected if case not in whole]:
        raise PipelineFailed(f"unbroken, it gives no answer for {len(missing)} cases")
    out = []
    for number, broken in enumerate(steps):
        cut = ""

        def after(step: Step, output: Path, broken: Step = broken) -> None:
            nonlocal cut
            if step is broken:
                cut = cut_short(output)

        row = {"step": broken.name}
        try:
            answers = run_pipeline(declaration, steps, inputs, work / f"cut-{number}", after)
        except NoResult as failure:
            row |= {"verdict": UNUSABLE, "said": str(failure)}
        except PipelineFailed as failure:
            row |= {"verdict": REPORTED, "said": str(failure)}
        else:
            lost = sum(case not in answers for case in expected)
            changed = sum(
                case in answers and not right(whole[case], answers[case], declaration)
                for case in expected
            )
            if lost:
                row |= {
                    "verdict": UNUSABLE,
                    "said": f"exit status 0, but {lost} of {len(expected)} answers are missing",
                }
            else:
                said = f"{changed} of {len(expected)} answers changed"
                row |= {"verdict": NOT_NOTICED, "said": f"exit status 0 and a full result; {said}"}
        out.append(row | {"cut": cut})
    return out
