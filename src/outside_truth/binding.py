"""Binding a report to the bytes and versions it was measured on."""

import difflib
import os.path
import platform
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from collections.abc import Iterable
from importlib.metadata import distributions
from pathlib import Path
from typing import Any

from . import running
from .declaration import Declaration, DeclarationError
from .running import fill, fresh, sha256

INSTALLED = re.compile("(.*/(?:site|dist)-packages/)(.*)")
STANDARD = re.compile(r"/lib(64)?/python3\.\d+t?/")


def _files(declaration: Declaration, strict: bool) -> set[Path]:
    """The declaration, the truth, the files that are words of a command, and the listed ones.

    Such a word is exactly the path of a file inside the folder; an absolute path is not one.
    `strict` refuses a pattern that matches nothing: a mistake when measuring, and a removed file
    when an old report is checked.
    """
    root = declaration.root
    found = {declaration.path, *(declaration.directory / f.path for f in declaration.files)}
    commands = [declaration.read, *(s.command for p in declaration.pipelines.values() for s in p)]
    words = {word for command in commands for word in command if not os.path.isabs(word)}
    paths = {Path(os.path.normpath(root / word)) for word in words}
    found |= {p for p in paths if p.is_relative_to(root) and os.path.isfile(p)}
    for pattern in declaration.bound_files:
        matched = [p for p in root.glob(pattern) if p.is_file()]
        if strict and not matched:
            raise DeclarationError(f"[bind] files: {pattern} matches no file")
        found.update(matched)
    return found


def _version(name: str, command: list[str], root: Path, strict: bool) -> str:
    """All that the tool's version command says. `strict` refuses a tool that says nothing."""
    words = fill(command, {"python": sys.executable})
    try:
        with tempfile.TemporaryDirectory(prefix="outside-truth-") as bytecode:
            env = fresh(bytecode)
            done = subprocess.run(words, cwd=root, env=env, capture_output=True, text=True)
    except OSError as error:
        reason = str(error)
    else:
        # On stderr some tools print a notice or a time, and some only their version.
        said = done.stdout.strip() or done.stderr.strip()
        reason = ": ".join([f"exit status {done.returncode}", *done.stderr.splitlines()[-1:]])
        if done.returncode == 0 and said:
            return said
    if strict:
        raise DeclarationError(f"[bind.tools] {name} gives no version: {reason}")
    return f"unknown: {reason}"


def imported(root: Path, work: Path) -> tuple[set[Path], dict[str, str]]:
    """The Python files in the folder that a run imported, and each package from elsewhere.

    Python left a compiled copy of each file at the file's own path, under one of the run's
    `bytecode` folders. Its standard library and what it runs at every start are left out.
    """
    inside, elsewhere, versions = set(), defaultdict(set), {}
    for copy in work.glob("*bytecode/**/*.pyc"):
        source = Path("/", *copy.relative_to(work).parts[1:-1], copy.name.split(".")[0] + ".py")
        if installed := INSTALLED.match(str(source)):
            elsewhere[installed[1]].add(installed[2])
        elif source.is_relative_to(root):
            inside.add(source)
        elif not STANDARD.search(str(source)) and work.name not in source.parts:
            top = source
            while any(copy.parent.glob("__init__.*.pyc")):
                copy, top = copy.parent, top.parent
            elsewhere[str(top.parent)].add(top.name)
    for folder, names in elsewhere.items():
        for package in distributions(path=[folder]):
            if own := names & {str(f) for f in package.files or ()}:
                versions[package.name] = package.version
                names -= own
        for name in {name.split("/")[0].removesuffix(".py") for name in names}:
            if not name.startswith("_") and name not in ("sitecustomize", "outside_truth"):
                versions[name] = "no version"
    return inside, dict(sorted(versions.items()))


def not_bound(bound: dict[str, dict[str, str]]) -> list[str]:
    """The packages that no version command names, neither in its own name nor in its output."""
    said = " ".join([*bound["tools"], *bound["tools"].values()]).lower().replace("_", "-")
    plain = {name: re.escape(name.lower().replace("_", "-")) for name in bound["packages"]}
    return [name for name in plain if not re.search(rf"\b{plain[name]}\b", said)]


def rules(declaration: Declaration) -> dict[str, Any]:
    """What decides which answers count and which are right, whatever the pipeline does."""
    reader = [declaration.root / word for word in declaration.read]
    return {
        "relative_tolerance": declaration.relative_tolerance,
        "absolute_tolerance": declaration.absolute_tolerance,
        "minimum_cases": declaration.minimum_cases,
        "held_out": [*declaration.held_out, declaration.held_out_reason],
        "reader": [*declaration.read, *(sha256(p) for p in reader if p.is_file())],
        **{f"class {c.name}": c.match for c in declaration.classes},
        **{f"truth {f.path}": f.sha256 for f in declaration.files},
    }


def bind(
    declaration: Declaration, *, strict: bool, pipeline: str = "", also: Iterable[Path] = ()
) -> dict[str, dict[str, Any]]:
    """What a measurement depends on: rules, commands, files, versions, machine and this tool."""
    own = Path(running.__file__).parent
    return {
        "rules": rules(declaration),
        "steps": {s.name: s.command for s in declaration.pipelines.get(pipeline, [])},
        "files": {
            p.relative_to(declaration.root).as_posix(): sha256(p)
            for p in sorted(_files(declaration, strict) | set(also))
            if p.is_file()
        },
        "tools": {
            name: _version(name, command, declaration.root, strict)
            for name, command in declaration.tools.items()
        },
        "platform": {"system": f"{platform.system()} {platform.machine()}"},
        "outside_truth": {p.name: sha256(p) for p in sorted(own.glob("*.py"))},
    }


def _what_changed(old: Any, new: Any) -> str:
    """The lines or words that differ, and not the shared ones; of a checksum only that it does."""
    old, new = ("\n".join(x) if isinstance(x, list) else str(x) for x in (old, new))
    if re.search(r"\b[0-9a-f]{64}$", new):
        return "changed"
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=0, lineterm=""))[2:]
    gone, come = (", ".join(line[1:] for line in diff if line[0] == sign) for sign in "-+")
    return f"was {gone or 'absent'}, now {come or 'absent'}"


def differences(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """What differs, one line each."""
    out = []
    for name in sorted(before.keys() | after.keys()):
        if name not in before:
            out.append(f"{name}: added")
        elif after.get(name) is None:
            out.append(f"{name}: removed")
        elif before[name] != after[name]:
            out.append(f"{name}: {_what_changed(before[name], after[name])}")
    return out


def changes(held: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """What differs in each group of what a report is bound to."""
    return [f"{group} {d}" for group in now for d in differences(held.get(group, {}), now[group])]
