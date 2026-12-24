"""Running the declared commands: read the truth, then the pipeline's steps one by one."""

import hashlib
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .declaration import Declaration, Step


class TruthError(Exception):
    """The truth's files are missing, changed or unreadable."""


class PipelineFailed(Exception):
    """The pipeline reported a failure."""


class NoResult(PipelineFailed):
    """The pipeline reported success, but what it left cannot be read as a result."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fill(words: list[str], places: dict[str, Path | str]) -> list[str]:
    out = []
    for word in words:
        for name, value in places.items():
            word = word.replace(f"{{{name}}}", str(value))
        out.append(word)
    return out


def _run(command: list[str], root: Path) -> str | None:
    """Run in the declaration's folder; the reason it failed, or None."""
    try:
        done = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace")
    except OSError as error:
        return str(error)
    if done.returncode == 0:
        return None
    said = (done.stderr.strip() or done.stdout.strip()).splitlines()
    return f"exit status {done.returncode}" + (f": {said[-1]}" if said else "")


def read_truth(declaration: Declaration, work: Path) -> tuple[dict[str, Any], Path]:
    """Check the truth's bytes, then read it into expected answers and the pipeline's inputs."""
    for f in declaration.files:
        path = declaration.directory / f.path
        if not path.is_file():
            raise TruthError(f"{f.path} is missing; `outside-truth fetch` downloads it")
        if (found := sha256(path)) != f.sha256:
            raise TruthError(f"{f.path} is not the declared file: its sha256 is {found}")
    cases, inputs = work / "cases.json", work / "inputs"
    inputs.mkdir()
    places = {
        "python": sys.executable,
        "truth": declaration.directory,
        "cases": cases,
        "inputs": inputs,
    }
    if reason := _run(fill(declaration.read, places), declaration.root):
        raise TruthError(f"reading the truth failed, {reason}")
    try:
        expected = json.loads(cases.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise TruthError(f"the truth's cases cannot be read: {error}") from None
    if not isinstance(expected, dict) or not expected:
        raise TruthError("the truth's cases must be a JSON object, with at least one case")
    return expected, inputs


def run_pipeline(
    declaration: Declaration,
    steps: list[Step],
    inputs: Path,
    work: Path,
    after_step: Callable[[Step, Path], None] | None = None,
) -> dict[str, Any]:
    """The pipeline's answers. `work` must be new, so that no earlier output can pass for one."""
    work.mkdir()
    results = work / "results.json"
    places = {"python": sys.executable, "inputs": inputs, "work": work, "results": results}
    for step in steps:
        if reason := _run(fill(step.command, places), declaration.root):
            raise PipelineFailed(f"step {step.name}: {reason}")
        output = Path(fill([step.output], places)[0])
        if not output.is_file():
            raise PipelineFailed(f"step {step.name}: exit status 0, but it wrote no output")
        if after_step:
            after_step(step, output)
    try:
        answers = json.loads(results.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise NoResult(f"the results cannot be read: {error}") from None
    if not isinstance(answers, dict):
        raise NoResult("the results are not a JSON object")
    return answers
