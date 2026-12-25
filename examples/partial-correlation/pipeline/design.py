"""Step 1: gather the datasets into one long table, closed by a line that counts its rows.

A dataset with the single predictor x is Wampler's: its model has the powers x, x^2, ..., x^5.

Usage: design.py INPUTS_FOLDER TABLE
"""

import csv
import sys
from pathlib import Path

POWERS = 5


def main() -> None:
    inputs, table = map(Path, sys.argv[1:])
    rows = 0
    with table.open("w") as out:
        for path in sorted(inputs.glob("*.csv")):
            with path.open(newline="") as f:
                for number, row in enumerate(csv.DictReader(f)):
                    if "x" in row:
                        x = int(row.pop("x"))
                        row |= {f"x{power}": x**power for power in range(1, POWERS + 1)}
                    for variable, value in row.items():
                        out.write(f"{path.stem},{number},{variable},{value}\n")
                        rows += 1
        out.write(f"#end,{rows}\n")


if __name__ == "__main__":
    main()
