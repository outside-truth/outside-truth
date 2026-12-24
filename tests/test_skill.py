"""The draft skill keeps to the Agent Skills format's limits on its header."""

import re
from pathlib import Path

SKILL = Path(__file__).parent.parent / "skills" / "outside-truth" / "SKILL.md"


def test_the_header_is_within_the_format():
    header = SKILL.read_text().split("---\n")[1]
    fields = dict(line.split(": ", 1) for line in header.splitlines() if re.match(r"\w+: ", line))
    assert fields["name"] == SKILL.parent.name
    assert 1 <= len(fields["description"]) <= 1024
