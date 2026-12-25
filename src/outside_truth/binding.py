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
        said = (done.stdout + done.stderr).strip()
        reason = f"exit status {done.returncode}"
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


def bind(
    declaration: Declaration, *, strict: bool, also: Iterable[Path] = ()
) -> dict[str, dict[str, str]]:
    """What a measurement depends on: file hashes, tool versions, the machine and this tool."""
    own = Path(running.__file__).parent
    return {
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


def _lines_changed(old: str, new: str) -> str:
    """The lines that differ between two versions, and not the ones that they share."""
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=0, lineterm=""))[2:]
    gone, come = (", ".join(line[1:] for line in diff if line[0] == sign) for sign in "-+")
    return f"was {gone or 'absent'}, now {come or 'absent'}"


def changes(held: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """What differs, one line each."""
    out = []
    for group in now:
        before, after = held.get(group, {}), now[group]
        for name in sorted(before.keys() | after.keys()):
            old, new = before.get(name), after.get(name)
            if old == new:
                continue
            label = f"{group} {name}"
            if old is None:
                out.append(f"{label}: added")
            elif new is None:
                out.append(f"{label}: removed")
            elif group in ("tools", "platform"):
                out.append(f"{label}: {_lines_changed(old, new)}")
            else:
                out.append(f"{label}: changed")
    return out
