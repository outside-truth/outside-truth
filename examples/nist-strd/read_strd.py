"""Split NIST StRD files into the certified answers and the bare data.

The pipeline is handed the bare data only, so it is never given the answers.

Usage: read_strd.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER
"""

import csv
import json
import re
import sys
from pathlib import Path

UNIVARIATE = {"PiDigits.dat": "pidigits", "NumAcc4.dat": "numacc4"}
NUMBER = r"(-?[\d.]+(?:E[-+]?\d+)?)"


def certified(text: str, label: str) -> float:
    found = re.findall(label + r"\s*" + NUMBER, text)
    if len(found) != 1:
        raise SystemExit(f"{label!r} found {len(found)} times, expected once")
    return float(found[0])


def data_lines(text: str) -> list[str]:
    """The lines the file's own header gives as its data."""
    found = re.search(r"Data\s*(?::\s*lines|\(lines)\s*(\d+)\s*to\s*(\d+)", text)
    first, last = map(int, found.groups())
    return text.splitlines()[first - 1 : last]


def univariate(path: Path, name: str) -> tuple[dict[str, float], list[list[str]]]:
    text = path.read_text(encoding="ascii")
    answers = {
        f"{name}.mean": certified(text, r"Sample Mean\s+ybar:"),
        f"{name}.sd": certified(text, r"Sample Standard Deviation \(denom\. = n-1\)\s+s:"),
        f"{name}.autocorrelation": certified(
            text, r"Sample Autocorrelation Coefficient \(lag 1\) r\(1\):"
        ),
    }
    return answers, [["y"], *([line.strip()] for line in data_lines(text))]


def longley(path: Path) -> tuple[dict[str, float], list[list[str]]]:
    """The regression's certified values, its analysis of variance table left out."""
    text = path.read_text(encoding="ascii")
    answers = {}
    for i, estimate, error in re.findall(rf"^\s+B(\d)\s+{NUMBER}\s+{NUMBER}\s*$", text, re.M):
        answers[f"longley.coefficient.b{i}"] = float(estimate)
        answers[f"longley.standard_error.b{i}"] = float(error)
    answers["longley.residual_sd"] = certified(text, r"Residual\s+Standard Deviation")
    answers["longley.r_squared"] = certified(text, r"R-Squared")
    rows = [line.split() for line in data_lines(text)]
    return answers, [["y", *(f"x{i}" for i in range(1, len(rows[0])))], *rows]


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:])
    read = {name: univariate(truth / file, name) for file, name in UNIVARIATE.items()}
    read["longley"] = longley(truth / "Longley.dat")
    answers = {}
    for name, (values, rows) in read.items():
        answers |= values
        with (inputs / f"{name}.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    cases.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
