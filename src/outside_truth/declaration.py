"""The declaration: a TOML file that names the truth, the pipeline and what is measured.

An unknown key is refused. A misspelt `held_out` that is silently ignored would score the cases
that were meant to be kept back.
"""

import math
import os.path
import re
import tomllib
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any


class DeclarationError(Exception):
    """The declaration cannot be used as written."""


@dataclass(frozen=True)
class TruthFile:
    path: str
    url: str
    sha256: str


@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    output: str


@dataclass(frozen=True)
class ResultClass:
    name: str
    match: list[str]


@dataclass(frozen=True)
class Declaration:
    path: Path
    name: str
    source: str
    version: str
    established_by: str
    does_not_cover: list[str]
    directory: Path
    read: list[str]
    files: list[TruthFile]
    relative_tolerance: float
    absolute_tolerance: float
    minimum_cases: int
    classes: list[ResultClass]
    held_out: list[str]
    held_out_reason: str
    bound_files: list[str]
    tools: dict[str, list[str]]
    pipelines: dict[str, list[Step]]

    @property
    def root(self) -> Path:
        return self.path.parent

    def steps(self, pipeline: str | None) -> tuple[str, list[Step]]:
        """The named pipeline, or the only one there is."""
        if pipeline is None and len(self.pipelines) == 1:
            pipeline = next(iter(self.pipelines))
        if pipeline not in self.pipelines:
            raise DeclarationError(f"choose a pipeline: {', '.join(self.pipelines)}")
        return pipeline, self.pipelines[pipeline]

    def split(self, cases: dict[str, Any]) -> tuple[dict[str, str], set[str]]:
        """Each case's class, and the held-out cases."""
        class_of = {}
        for case in cases:
            names = [c.name for c in self.classes if matches(case, c.match)]
            if len(names) != 1:
                found = " and ".join(names) or "no class"
                raise DeclarationError(f"case {case} is in {found}; it must be in exactly one")
            class_of[case] = names[0]
        for pattern in self.held_out:
            if not any(fnmatchcase(case, pattern) for case in cases):
                raise DeclarationError(f"held_out pattern {pattern} matches no case")
        return class_of, {case for case in cases if matches(case, self.held_out)}


def matches(case: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(case, pattern) for pattern in patterns)


_NEEDED = object()
RESULTS = "results.json"  # what `{results}` stands for, in the work folder


def _take(table: dict, where: str, **wanted: Any) -> dict[str, Any]:
    """`wanted`'s keys from `table`, each of its default's type; `(type, default)` or a type."""
    if not isinstance(table, dict):
        raise DeclarationError(f"{where} must be a table")
    if unknown := set(table) - set(wanted):
        raise DeclarationError(f"{where}: unknown key {', '.join(sorted(unknown))}")
    out = {}
    for key, spec in wanted.items():
        kind, default = spec if isinstance(spec, tuple) else (spec, _NEEDED)
        value = table.get(key, default)
        if value is _NEEDED:
            raise DeclarationError(f"{where}: {key} is missing")
        if kind is float and type(value) is int:
            value = float(value)
        if type(value) is not kind:
            raise DeclarationError(f"{where}: {key} must be a {kind.__name__}")
        out[key] = value
    return out


def _words(value: Any, where: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        raise DeclarationError(f"{where} must be a list of strings, with at least one")
    return value


def _placeholders(texts: list[str], allowed: set[str], where: str) -> None:
    for name in re.findall(r"\{(\w+)\}", " ".join(texts)):
        if name not in allowed:
            raise DeclarationError(f"{where}: {{{name}}} is not one of {sorted(allowed)}")


def plain_place(path: str, place: str) -> None:
    """Refuse to write at `place` unless its parts are plain names: no `..`, no `.git`."""
    for part in place.split(os.sep):
        # git takes a folder for a repository only if it has a HEAD, and runs what its config names.
        if part.casefold() == "head":
            raise DeclarationError(f"{path}: nothing may be called HEAD, git would read it")
        if not re.fullmatch(r"[A-Za-z0-9_]([A-Za-z0-9._+ -]*[A-Za-z0-9_+-])?", part):
            where = f"{path} leads to {place!r} from the declaration's folder"
            rule = "each part must start with an ASCII letter, digit or _, hold only those, . - +"
            raise DeclarationError(f"{where}; {rule} or spaces, and not end in a dot or a space")


def load(path: Path) -> Declaration:
    path = path.resolve()
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DeclarationError(f"{path.name}: {error}") from None
    top = _take(
        raw,
        path.name,
        truth=dict,
        compare=dict,
        measure=dict,
        bind=(dict, {}),
        held_out=(dict, {}),
        pipeline=dict,
        **{"class": list},
    )
    truth = _take(
        top["truth"],
        "[truth]",
        name=str,
        source=str,
        version=str,
        established_by=str,
        does_not_cover=list,
        directory=str,
        read=list,
        file=list,
    )
    _words(truth["does_not_cover"], "[truth] does_not_cover")
    _placeholders(
        _words(truth["read"], "[truth] read"),
        {"python", "truth", "cases", "inputs"},
        "[truth] read",
    )
    files = [
        TruthFile(**_take(f, "[[truth.file]]", path=str, url=(str, ""), sha256=str))
        for f in truth["file"]
    ]
    if not files:
        raise DeclarationError("[[truth.file]]: at least one is needed")
    for f in files:
        if not re.fullmatch(r"[0-9a-f]{64}", f.sha256):
            raise DeclarationError(f"[[truth.file]] {f.path}: sha256 must be 64 hex digits")
        plain_place(f.path, os.path.normpath(os.path.join(truth["directory"], f.path)))
    compare = _take(
        top["compare"],
        "[compare]",
        relative_tolerance=float,
        absolute_tolerance=(float, 0.0),
    )
    for key, value in compare.items():
        if not 0 <= value < math.inf:
            raise DeclarationError(f"[compare] {key} must be a finite number, 0 or more")
    minimum = _take(top["measure"], "[measure]", minimum_cases=int)["minimum_cases"]
    if minimum < 1:
        raise DeclarationError("[measure] minimum_cases must be 1 or more")
    classes = [ResultClass(**_take(c, "[[class]]", name=str, match=list)) for c in top["class"]]
    for c in classes:
        _words(c.match, f"[[class]] {c.name}: match")
        if [other.name for other in classes].count(c.name) > 1:
            raise DeclarationError(f"[[class]]: two classes are named {c.name}")
    held_out = {"match": [], "reason": ""}
    if "held_out" in raw:
        held_out = _take(top["held_out"], "[held_out]", match=list, reason=str)
        _words(held_out["match"], "[held_out] match")
    bind = _take(top["bind"], "[bind]", files=(list, []), tools=(dict, {}))
    for name, command in bind["tools"].items():
        _placeholders(_words(command, f"[bind.tools] {name}"), {"python"}, f"[bind.tools] {name}")
    pipelines = {}
    for name, table in top["pipeline"].items():
        where = f"[[pipeline.{name}.step]]"
        steps = [
            Step(**_take(s, where, name=str, command=list, output=str))
            for s in _take(table, f"[pipeline.{name}]", step=list)["step"]
        ]
        for step in steps:
            at = f"{where} {step.name}"
            words = [*_words(step.command, at), step.output]
            _placeholders(words, {"python", "inputs", "work", "results"}, at)
            # Anywhere else, a file that an earlier run left could pass for this run's.
            inside = step.output.startswith("{work}/") and ".." not in Path(step.output).parts
            if not inside and step.output != "{results}":
                raise DeclarationError(f"{at}: output must be under {{work}}/ or be {{results}}")
        if not steps or steps[-1].output != "{results}":
            raise DeclarationError(f"{where}: the last step's output must be {{results}}")
        # The second of two could write nothing and pass on the first one's file.
        outputs = {Path(s.output.replace("{results}", "{work}/" + RESULTS).lower()) for s in steps}
        if len(outputs) < len(steps):
            raise DeclarationError(f"{where}: two steps have the same output")
        pipelines[name] = steps
    if not pipelines:
        raise DeclarationError("[pipeline]: at least one is needed")
    return Declaration(
        path=path,
        name=truth["name"],
        source=truth["source"],
        version=truth["version"],
        established_by=truth["established_by"],
        does_not_cover=truth["does_not_cover"],
        directory=path.parent / truth["directory"],
        read=truth["read"],
        files=files,
        minimum_cases=minimum,
        classes=classes,
        held_out=held_out["match"],
        held_out_reason=held_out["reason"],
        bound_files=bind["files"],
        tools=bind["tools"],
        pipelines=pipelines,
        **compare,
    )
