"""Binding a report to the bytes and versions it was measured on."""

import difflib
import os.path
import platform
import re
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from importlib.metadata import distributions
from pathlib import Path
from typing import Any

from . import running
from .declaration import Declaration, DeclarationError
from .running import PipelineFailed, fill, fresh, sha256

INSTALLED = re.compile("(.*/(?:site|dist)-packages/)(.*)")
# The standard library, and what a step wrote into a run's own temporary folder.
LEFT_OUT = re.compile(r"/lib(64)?/python3\.\d+t?/|/outside-truth-[a-z0-9_]{8}/")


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


def imported(root: Path, work: Path, folders: str) -> tuple[list[str], set[str]]:
    """The Python files in `root` that a run imported, and the names of what came from elsewhere.

    Python left a compiled copy of each file at the file's own path, in `folders` of `work`.
    """
    inside, installed, names = set(), defaultdict(set), set()
    for copy in work.glob(f"{folders}/**/*.pyc"):
        source = Path("/", *copy.relative_to(work).parts[1:-1], copy.name.split(".")[0] + ".py")
        if place := INSTALLED.match(str(source)):
            installed[place[1]].add(place[2])
        elif source.is_relative_to(root) and source.is_file():
            # The copy holds the time and size that its source had when it was imported.
            name, now = str(source.relative_to(root)), source.stat()
            if copy.read_bytes()[8:16] != struct.pack("<LL", int(now.st_mtime), now.st_size):
                raise PipelineFailed(f"changed while the pipeline ran: files {name}")
            inside.add(name)
        elif not LEFT_OUT.search(str(source)):
            while any(copy.parent.glob("__init__.*.pyc")):
                copy = copy.parent
            names.add(copy.name.split(".")[0])
    for site, files in installed.items():
        for package in distributions(path=[site]):
            if own := files & {str(f) for f in package.files or ()}:
                names.add(package.name)
                files -= own
        names |= {f.split("/")[0].removesuffix(".py") for f in files}
    return sorted(inside), names


def not_bound(names: set[str], tools: dict[str, str]) -> list[str]:
    """The names that no version command has, as whole names, in its own name or its output."""
    # Python runs the first by itself, and the second is bound anyway.
    known = ["sitecustomize", "outside_truth"]
    said = " ".join([*known, *tools, *tools.values()]).lower().replace("_", "-")
    whole = r"(?<![\w.-]){}(?!\w|[.-][a-z])"
    plain = {name: re.escape(name.lower().replace("_", "-")) for name in names}
    return sorted(n for n in names if n[0] != "_" and not re.search(whole.format(plain[n]), said))


def bind(
    declaration: Declaration, *, strict: bool, pipeline: str = "", imported: Any = ([], [])
) -> dict[str, dict[str, Any]]:
    """What a measurement depends on; `imported` names the files that reader and steps imported."""
    own, root = Path(running.__file__).parent, declaration.root
    paths = _files(declaration, strict) | {root / name for name in imported[0] + imported[1]}
    files = {str(p.relative_to(root)): sha256(p) for p in sorted(paths) if p.is_file()}
    reader = {os.path.normpath(word) for word in declaration.read + imported[0]}
    return {
        # What decides which answers count and which are right, whatever the pipeline does.
        "rules": {
            "relative_tolerance": declaration.relative_tolerance,
            "absolute_tolerance": declaration.absolute_tolerance,
            "minimum_cases": declaration.minimum_cases,
            "held_out": [*declaration.held_out, declaration.held_out_reason],
            "reader's command": declaration.read,
            **{f"reader {name}": files[name] for name in files if name in reader},
            **{f"class {c.name}": c.match for c in declaration.classes},
            **{f"truth {f.path}": f.sha256 for f in declaration.files},
        },
        "steps": {s.name: s.command for s in declaration.pipelines.get(pipeline, [])},
        "files": files,
        "tools": {
            name: _version(name, command, root, strict)
            for name, command in declaration.tools.items()
        },
        "platform": {"system": f"{platform.system()} {platform.machine()}"},
        "outside_truth": {p.name: sha256(p) for p in sorted(own.glob("*.py"))},
    }


def _what_changed(old: Any, new: Any) -> str:
    """The lines or words that differ, and not the shared ones; of a checksum only that it does."""
    if old is None or new is None:
        return "added" if old is None else "removed"
    old, new = ("\n".join(x) if isinstance(x, list) else str(x) for x in (old, new))
    if re.fullmatch("[0-9a-f]{64}", new):
        return "changed"
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=0, lineterm=""))[2:]
    gone, come = (", ".join(line[1:] for line in diff if line[0] == sign) for sign in "-+")
    return f"was {gone or 'absent'}, now {come or 'absent'}"


def differences(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """What differs, one line each."""
    pairs = {name: (before.get(name), after.get(name)) for name in before.keys() | after.keys()}
    changed = sorted(name for name, (old, new) in pairs.items() if old != new)
    return [f"{name}: {_what_changed(*pairs[name])}" for name in changed]


def changes(held: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """What differs in each group of what a report is bound to."""
    return [f"{group} {d}" for group in now for d in differences(held.get(group, {}), now[group])]
