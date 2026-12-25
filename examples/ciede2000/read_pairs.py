"""Split the published test pairs into the certified answers and the bare colours.

A line of the file has seven columns: L*, a*, b* of one colour, L*, a*, b* of the other, and the
difference between them. The pipeline is handed the first six only.

Usage: read_pairs.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER
"""

import json
import sys
from pathlib import Path


def split(text: str) -> tuple[dict[str, float], list[str]]:
    """The differences by pair, and a table of the colours as the file prints them."""
    answers, table = {}, ["pair,L1,a1,b1,L2,a2,b2"]
    lines = [line for line in text.splitlines() if line.strip()]
    for number, line in enumerate(lines, 1):
        *colours, difference = line.split()
        if len(colours) != 6:
            raise SystemExit(f"pair {number} has {len(colours) + 1} columns, expected 7")
        answers[f"pair-{number:02}"] = float(difference)
        table.append(",".join([f"pair-{number:02}", *colours]))
    return answers, table


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:])
    answers, table = split((truth / "ciede2000testdata.txt").read_text(encoding="ascii"))
    cases.write_text(json.dumps(answers, indent=1))
    (inputs / "pairs.csv").write_text("\n".join(table) + "\n")


if __name__ == "__main__":
    main()
