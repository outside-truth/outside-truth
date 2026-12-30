"""The draft skill keeps to the Agent Skills format, its core needs no tool, its template works."""

import hashlib
import re
from pathlib import Path

import pytest

from outside_truth.cli import main
from outside_truth.declaration import DeclarationError, load

SKILL = Path(__file__).parent.parent / "skills" / "outside-truth" / "SKILL.md"
REFERENCE = "references/with-the-tool.md"
TEMPLATE = SKILL.parent / "assets" / "declaration.toml"

TRUTH = '{"a": 2, "b": 4, "late": 6}'
READER = """
import shutil, sys
truth, cases, inputs = sys.argv[1:]
shutil.copy(truth + "/doubles.json", cases)
open(inputs + "/numbers.txt", "w").write("a 1\\nb 2\\nlate 3\\n")
"""
STEP = """
import json, sys
from helper import double
rows = [line.split() for line in open(sys.argv[1] + "/numbers.txt")]
json.dump({name: double(int(number)) for name, number in rows}, open(sys.argv[2], "w"))
"""
FILLED = {
    "name of the truth": "Doubles",
    "where it is published": "https://example.org/doubles",
    "its version or date": "1",
    "who established it": "arithmetic",
    "where it does not apply": "negative numbers",
    "truth folder": "data",
    "reader script": "read.py",
    "truth file": "doubles.json",
    "its https address": "https://example.org/doubles.json",
    "its sha256": hashlib.sha256(TRUTH.encode()).hexdigest(),
    "pattern of held-out cases": "late*",
    "why these cases": "kept for the end",
    "why this tolerance": "doubles of whole numbers are exact",
    "relative tolerance": "0",
    "absolute tolerance": "0",
    "minimum cases": "1",
    "class name": "doubles",
    "pattern of its cases": "*",
    "bound file": "helper.py",
    "step name": "double",
    "step script": "double.py",
}


def test_the_header_is_within_the_format():
    header = SKILL.read_text().split("---\n")[1]
    fields = dict(line.split(": ", 1) for line in header.splitlines() if re.match(r"\w+: ", line))
    assert fields["name"] == SKILL.parent.name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fields["name"]) and len(fields["name"]) <= 64
    assert 1 <= len(fields["description"]) <= 1024
    assert "\n  status: early draft, no gain shown in a first pilot\n" in header


def test_the_tool_is_named_only_in_the_last_section():
    body = SKILL.read_text().split("---\n", 2)[2]
    core, last = body.split("\n## With the tool\n")
    assert "\n## " not in last
    assert f"]({REFERENCE})" in last
    assert "](../assets/declaration.toml)" in (SKILL.parent / REFERENCE).read_text()
    for word in ("outside-truth", "truth.toml", "--held-out", "[bind]", "references/", "assets/"):
        assert word not in core


def test_the_blank_template_is_refused(tmp_path):
    (tmp_path / "truth.toml").write_text(TEMPLATE.read_text())
    with pytest.raises(DeclarationError):
        load(tmp_path / "truth.toml")


def test_the_filled_template_measures(tmp_path):
    text = TEMPLATE.read_text()
    assert set(re.findall(r"<([^>.]+)>", text)) == set(FILLED)
    for blank, value in FILLED.items():
        text = text.replace(f"<{blank}>", value)
    (tmp_path / "truth.toml").write_text(text)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "doubles.json").write_text(TRUTH)
    (tmp_path / "read.py").write_text(READER)
    (tmp_path / "double.py").write_text(STEP)
    (tmp_path / "helper.py").write_text("def double(n):\n    return 2 * n\n")
    command = ["measure", str(tmp_path / "truth.toml"), "--report", str(tmp_path / "report.json")]
    assert main(command) == 0
    # The two parts are never compared, so neither replaces the other's report.
    assert main([*command[:-1], str(tmp_path / "held-out.json"), "--held-out"]) == 0
    # Python takes an edit of the same length in the same second for no edit, and runs its cached
    # copy of an imported file. So this one is longer.
    (tmp_path / "helper.py").write_text("def double(n):\n    return 2 * n + 1\n")
    assert main(command) == 1
