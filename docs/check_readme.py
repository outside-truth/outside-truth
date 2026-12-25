"""Run every command that the README quotes, and compare the quoted output with what comes out.

    uv run python docs/check_readme.py

A line with only "…" stands for lines left out. An output that has one may also start late and end
early. The script removes the NIST example's downloaded
files and fetches them again, and it edits one bound file for a moment to make a report stale.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
NIST = ROOT / "examples" / "nist-strd"


def run(command: str) -> list[str]:
    # The README's first command also clones the repository. The output is that of its last line.
    line = command.strip().splitlines()[-1]
    done = subprocess.run(
        ["bash", "-c", line], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    return done.stdout.splitlines()


def run_after_an_edit(command: str) -> list[str]:
    edited = NIST / "pipeline" / "tidy.py"
    before = edited.read_bytes()
    try:
        edited.write_bytes(before + b"# edited\n")
        return run(command)
    finally:
        edited.write_bytes(before)


def same(quoted: list[str], real: list[str]) -> bool:
    """Whether the quoted lines are the real ones, in order, with gaps only where "…" says so."""
    if "…" not in quoted:
        return quoted == real
    at, gap = 0, True
    for line in quoted:
        if line == "…":
            gap = True
            continue
        found = next((i for i in range(at, len(real)) if real[i].strip() == line.strip()), None)
        if found is None or (found != at and not gap):
            return False
        at, gap = found + 1, False
    return True


def main() -> int:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```(\w*)\n(.*?)^```", text, re.MULTILINE | re.DOTALL)
    # An output follows its command, except at the top of the page, where the result comes first.
    command = next(block for language, block in blocks if language)
    wrong = 0
    for language, block in blocks:
        if language:
            command = block
            continue
        if " fetch " in command.splitlines()[-1]:
            shutil.rmtree(NIST / "data", ignore_errors=True)
        real = (run_after_an_edit if block.startswith("stale") else run)(command)
        ok = same(block.splitlines(), real)
        wrong += not ok
        print("same     " if ok else "DIFFERENT", command.strip().splitlines()[-1].strip())
        if not ok:
            print("\n".join(real))
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
