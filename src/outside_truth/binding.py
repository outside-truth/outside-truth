"""Binding a report to the bytes and versions it was measured on."""

import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import running
from .declaration import Declaration, DeclarationError
from .running import fill, sha256


def _files(declaration: Declaration, strict: bool) -> set[Path]:
    """The declaration, the truth, every file a command names, and the listed patterns' files.

    `strict` refuses a pattern that matches nothing: a mistake when measuring, and a removed file
    when an old report is checked.
    """
    root = declaration.root
    found = {declaration.path, *(declaration.directory / f.path for f in declaration.files)}
    commands = [declaration.read, *(s.command for p in declaration.pipelines.values() for s in p)]
    found |= {root / word for command in commands for word in command if (root / word).is_file()}
    for pattern in declaration.bound_files:
        matched = [p for p in root.glob(pattern) if p.is_file()]
        if strict and not matched:
            raise DeclarationError(f"[bind] files: {pattern} matches no file")
        found.update(matched)
    return found


def _version(name: str, command: list[str], root: Path, strict: bool) -> str:
    """What the tool says its version is. `strict` refuses a tool that does not say."""
    try:
        done = subprocess.run(
            fill(command, {"python": sys.executable}), cwd=root, capture_output=True, text=True
        )
    except OSError as error:
        said, reason = "", str(error)
    else:
        said = done.stdout.strip() or done.stderr.strip()
        reason = f"exit status {done.returncode}"
        if done.returncode == 0 and said:
            return said.splitlines()[0]
    if strict:
        raise DeclarationError(f"[bind.tools] {name} gives no version: {reason}")
    return f"unknown: {reason}"


def bind(declaration: Declaration, *, strict: bool) -> dict[str, dict[str, str]]:
    """What a measurement depends on: file hashes, tool versions, the machine and this tool."""
    own = Path(running.__file__).parent
    return {
        "files": {
            p.relative_to(declaration.root).as_posix(): sha256(p)
            for p in sorted(_files(declaration, strict))
            if p.is_file()
        },
        "tools": {
            name: _version(name, command, declaration.root, strict)
            for name, command in declaration.tools.items()
        },
        "platform": {"system": f"{platform.system()} {platform.machine()}"},
        "outside_truth": {p.name: sha256(p) for p in sorted(own.glob("*.py"))},
    }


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
                out.append(f"{label}: was {old}, now {new}")
            else:
                out.append(f"{label}: changed")
    return out
