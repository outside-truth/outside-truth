"""Draw the picture at the top of the README from a real run.

    uv run outside-truth fetch examples/nist-strd/truth.toml
    uv run python docs/images/make_picture.py

It runs the easy tests on the planted standard deviation, measures the same pipeline against NIST's
values, and writes what came out into two SVG files, for a light and a dark page.
"""

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

from outside_truth.cli import main

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
EXAMPLE = ROOT / "examples" / "nist-strd"

INKS = {
    "light": {"page": "#ffffff", "edge": "#d1d9e0", "ink": "#1f2328", "soft": "#59636e"},
    "dark": {"page": "#0d1117", "edge": "#3d444d", "ink": "#f0f6fc", "soft": "#9198a1"},
}
GOOD, BAD = "#0a8a1e", "#dc3c3d"


def easy_tests(folder: Path) -> int:
    """How many easy tests the planted function was given. All of them must pass."""
    report = folder / "tests.xml"
    # The tests run once per function: 0 is the sound one, 1 the planted one.
    tests = str(EXAMPLE / "test_easy_numbers.py")
    command = [sys.executable, "-m", "pytest", "-q", tests, "-k", "standard_deviation1"]
    subprocess.run([*command, f"--junitxml={report}"], cwd=ROOT, stdout=subprocess.DEVNULL)
    suite = ET.parse(report).getroot().find("testsuite")
    if suite.get("tests") == "0" or any(
        int(suite.get(k)) for k in ("failures", "errors", "skipped")
    ):
        sys.exit("an easy test did not pass, so the picture would be wrong")
    return int(suite.get("tests"))


def wrong_case(folder: Path) -> dict:
    report = folder / "report.json"
    command = ["measure", str(EXAMPLE / "truth.toml"), "--pipeline", "planted-variance"]
    main([*command, "--report", str(report)])
    [case] = json.loads(report.read_text(encoding="utf-8"))["wrong"]
    if case["case"] != "numacc4.sd":
        sys.exit(f"another case is wrong now: {case['case']}")
    return case


def row(y: int, colour: str, mark: str, title: str, text: str) -> str:
    return f"""  <circle cx="50" cy="{y}" r="20" fill="{colour}"/>
  <path d="{mark}" transform="translate(50 {y})" class="mark"/>
  <text x="88" y="{y - 6}" class="title">{escape(title)}</text>
  <text x="88" y="{y + 24}" class="text">{escape(text)}</text>
"""


def draw(inks: dict[str, str], tests: int, case: dict) -> str:
    told = (
        f"A standard deviation with a planted fault passes {tests} easy tests, "
        f"but gives {case['got']} where NIST certifies {case['expected']}."
    )
    passed = row(104, GOOD, "M-9 1 L-3 7 L9 -6", f"{tests} easy tests", "all pass")
    failed = row(
        *(186, BAD, "M-7 -7 L7 7 M7 -7 L-7 7", "NIST's certified dataset NumAcc4"),
        f"wrong: the truth is {case['expected']}, the code gave {case['got']}",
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
  <text x="30" y="48" class="head">A standard deviation, wrong on purpose</text>
{passed}{failed}</svg>
"""


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        tests, case = easy_tests(Path(name)), wrong_case(Path(name))
    for theme, inks in INKS.items():
        path = HERE / f"planted-fault-{theme}.svg"
        path.write_text(draw(inks, tests, case), encoding="utf-8")
        print(path.relative_to(ROOT))
