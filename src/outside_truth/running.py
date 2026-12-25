"""Running the declared commands: read the truth, then the pipeline's steps one by one."""

import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .declaration import RESULTS, Declaration, Step


class TruthError(Exception):
    """The truth's files are missing, changed or unreadable."""


class PipelineFailed(Exception):
    """A step exited non-zero, or the run cannot be judged."""


class NoResult(PipelineFailed):
    """No step exited non-zero, but what the pipeline left cannot be read as a result."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fill(words: list[str], places: dict[str, Path | str]) -> list[str]:
    out = []
    for word in words:
        for name, value in places.items():
            word = word.replace(f"{{{name}}}", str(value))
        out.append(word)
    return out


def fresh(bytecode: Path | str) -> dict[str, str]:
    """An environment in which Python keeps its compiled files in `bytecode`, a new folder.

    Python would run an old one for a source edited to the same length and time. The new ones also
    tell what was imported, so the setting that stops Python from writing them is left out.
    """
    kept = {name: v for name, v in os.environ.items() if name != "PYTHONDONTWRITEBYTECODE"}
    return {**kept, "PYTHONPYCACHEPREFIX": str(bytecode)}


def _run(command: list[str], root: Path, bytecode: Path) -> tuple[int | None, str]:
    """Run in the declaration's folder; its exit status, if it started, and why it failed."""
    env = fresh(bytecode)
    try:
        done = subprocess.run(
            command, cwd=root, env=env, capture_output=True, text=True, errors="replace"
        )
    except OSError as error:
        return None, f"could not be started: {error}"
    if done.returncode == 0:
        return 0, ""
    said = (done.stderr.strip() or done.stdout.strip()).splitlines()
    return done.returncode, f"exit status {done.returncode}" + (f": {said[-1]}" if said else "")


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
    if reason := _run(fill(declaration.read, places), declaration.root, work / "bytecode")[1]:
        raise TruthError(f"reading the truth failed, {reason}")
    try:
        expected = json.loads(cases.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise TruthError(f"the truth's cases cannot be read: {error}") from None
    if not isinstance(expected, dict) or not expected:
        raise TruthError("the truth's cases must be a JSON object, with at least one case")
    if null := [case for case, value in expected.items() if value is None]:
        raise TruthError(f"the truth's value for {null[0]} is null, which is not an answer")
    return expected, inputs


def run_pipeline(
    declaration: Declaration,
    steps: list[Step],
    inputs: Path,
    work: Path,
    after_step: Callable[[Step, Path], None] | None = None,
) -> dict[str, Any]:
    """The pipeline's answers. `work` must be new, so that no earlier output can pass for one.

    A step that leaves no output does not end the run: a later step may still report the failure.
    """
    work.mkdir()
    results = work / RESULTS
    places = {"python": sys.executable, "inputs": inputs, "work": work, "results": results}
    lacking = []
    for number, step in enumerate(steps):
        # One for each step: a module that a step writes may change unseen before the next one.
        bytecode = work.with_name(f"{work.name}-{number}-bytecode")
        status, reason = _run(fill(step.command, places), declaration.root, bytecode)
        output = Path(fill([step.output], places)[0])
        if status == 0 and not output.is_file():
            reason = "exit status 0, but it wrote no output"
        if reason:
            lacking.append(f"step {step.name}: {reason}")
        if status:
            raise PipelineFailed("; ".join(lacking))
        if after_step and not lacking:
            after_step(step, output)
    if lacking:
        raise NoResult("; ".join(lacking))
    try:
        answers = json.loads(results.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise NoResult(f"the results cannot be read: {error}") from None
    if not isinstance(answers, dict):
        raise NoResult("the results are not a JSON object")
    return answers
