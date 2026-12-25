"""Give the reported values as the expected answers, after computing each one a second way.

The values are in truth/reported_values.csv as they were reported, signs included. The second way is
paraxial_trace.py beside this file, from the shapes and glasses in truth/lenses.toml. If the two
differ by more than the rounding of the last reported digit, this stops and nothing is measured.

Usage: read_reported_values.py TRUTH_FOLDER CASES_JSON
"""

import csv
import json
import sys
import tomllib
from pathlib import Path

from paraxial_trace import aberrations

ROUNDING = 0.501e-6  # half of the sixth decimal, and a little for binary fractions


def reported(folder: Path) -> dict[str, float]:
    with (folder / "reported_values.csv").open(encoding="ascii", newline="") as f:
        return {
            f"{row['lens']}.{row['quantity']}": float(row["value"]) for row in csv.DictReader(f)
        }


def traced(folder: Path) -> dict[str, float]:
    truth = tomllib.loads((folder / "lenses.toml").read_text(encoding="ascii"))
    return {
        f"{name}.{quantity}": value
        for name, lens in truth["lens"].items()
        for quantity, value in aberrations(lens, truth["glass"]).items()
    }


def main() -> None:
    folder, cases = map(Path, sys.argv[1:])
    answers, second = reported(folder), traced(folder)
    if answers.keys() != second.keys():
        raise SystemExit("the reports and the trace do not have the same values")
    for case, value in answers.items():
        if abs(value - second[case]) > ROUNDING:
            raise SystemExit(f"{case}: reported as {value}, but the trace gives {second[case]}")
    cases.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
