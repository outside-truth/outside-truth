"""The draft skill keeps to the Agent Skills format, and its core needs no tool."""

import re
from pathlib import Path

SKILL = Path(__file__).parent.parent / "skills" / "outside-truth" / "SKILL.md"
REFERENCE = "references/with-the-tool.md"


def test_the_header_is_within_the_format():
    header = SKILL.read_text().split("---\n")[1]
    fields = dict(line.split(": ", 1) for line in header.splitlines() if re.match(r"\w+: ", line))
    assert fields["name"] == SKILL.parent.name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fields["name"]) and len(fields["name"]) <= 64
    assert 1 <= len(fields["description"]) <= 1024
    assert "\n  status: early draft, not evaluated\n" in header


def test_the_tool_is_named_only_in_the_last_section():
    body = SKILL.read_text().split("---\n", 2)[2]
    core, last = body.split("\n## With the tool\n")
    assert "\n## " not in last
    assert f"]({REFERENCE})" in last
    assert (SKILL.parent / REFERENCE).is_file()
    for word in ("outside-truth", "truth.toml", "--held-out", "[bind]", "references/"):
        assert word not in core
