"""Draw the picture at the top of the README from a real run.

    uv run outside-truth fetch examples/ciede2000/truth.toml
    uv run python docs/images/make_picture.py

It asks blessed 1.52.0 what that release's own colour tests asked, measures the same release against
the published pairs, and writes what came out into two SVG files, for a light and a dark page.
"""

import json
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from outside_truth.cli import main
from outside_truth.declaration import load
from outside_truth.running import fill

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
EXAMPLE = ROOT / "examples" / "ciede2000"
RELEASE = "blessed-1-52-0"

INKS = {
    "light": {"page": "#ffffff", "edge": "#d1d9e0", "ink": "#1f2328", "soft": "#59636e"},
    "dark": {"page": "#0d1117", "edge": "#3d444d", "ink": "#f0f6fc", "soft": "#9198a1"},
}
GOOD, BAD = "#0a8a1e", "#dc3c3d"


def own_tests_pass() -> None:
    """Stop unless the release still passes what its own tests asked of the colour distance."""
    sys.path.insert(0, str(EXAMPLE))
    from test_ciede2000_example import OWN_TESTS

    *command, _script = fill(
        load(EXAMPLE / "truth.toml").tools[RELEASE], {"python": sys.executable}
    )
    subprocess.run([*command, "-c", OWN_TESTS], cwd=EXAMPLE, check=True)


def measured() -> list[str]:
    """Errors out of cases, for each class that has enough cases for a rate."""
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.json"
        command = ["measure", str(EXAMPLE / "truth.toml"), "--pipeline", RELEASE]
        main([*command, "--report", str(report)])
        classes = json.loads(report.read_text(encoding="utf-8"))["classes"]
    rows = [row for row in classes if row["measured"]]
    if len(rows) != 2 or not all(row["errors"] for row in rows):
        sys.exit("the result has changed, so the picture's words no longer fit it")
    return [f"{row['errors']} of {row['cases']}" for row in rows]


def row(y: int, colour: str, mark: str, title: str, text: str) -> str:
    return f"""  <circle cx="50" cy="{y}" r="20" fill="{colour}"/>
  <path d="{mark}" transform="translate(50 {y})" class="mark"/>
  <text x="88" y="{y - 6}" class="title">{escape(title)}</text>
  <text x="88" y="{y + 24}" class="text">{escape(text)}</text>
"""


def draw(inks: dict[str, str], wrong: list[str]) -> str:
    told = (
        "blessed 1.52.0 passed its own colour tests. Against published pairs of colours it was "
        f"wrong on {' and '.join(wrong)}, in two kinds of pair. "
        "Others found the bug, and it is fixed."
    )
    passed = row(104, GOOD, "M-9 1 L-3 7 L9 -6", "Its own colour tests", "passed")
    failed = row(
        *(186, BAD, "M-7 -7 L7 7 M7 -7 L-7 7", "Published pairs of colours"),
        f"wrong on two kinds: {' and '.join(wrong)}",
    )
    size = 'width="560" height="232" viewBox="0 0 560 232"'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" {size} role="img">
  <title>{escape(told)}</title>
  <style>
    text {{ font-family: -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif }}
    .head {{ font-size: 23px; fill: {inks["soft"]} }}
    .title {{ font-size: 25px; font-weight: 600; fill: {inks["ink"]} }}
    .text {{ font-size: 23px; fill: {inks["ink"]} }}
    .mark {{ fill: none; stroke: #ffffff; stroke-width: 4; stroke-linecap: round }}
  </style>
  <rect x="1" y="1" width="558" height="230" rx="10" fill="{inks["page"]}" stroke="{inks["edge"]}"/>
  <text x="30" y="48" class="head">blessed 1.52.0: others found this bug, now fixed</text>
{passed}{failed}</svg>
"""


if __name__ == "__main__":
    own_tests_pass()
    wrong = measured()
    for theme, inks in INKS.items():
        path = HERE / f"lead-{theme}.svg"
        path.write_text(draw(inks, wrong), encoding="utf-8")
        print(path.relative_to(ROOT))
