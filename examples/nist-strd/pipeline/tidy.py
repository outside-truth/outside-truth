"""Step 1: gather the datasets into one long table, closed by a line that counts its rows.

Usage: tidy.py INPUTS_FOLDER TABLE
"""

import csv
import sys
from pathlib import Path


def main() -> None:
    inputs, table = map(Path, sys.argv[1:])
    rows = 0
    with table.open("w") as out:
        for path in sorted(inputs.glob("*.csv")):
            with path.open(newline="") as f:
                for number, row in enumerate(csv.DictReader(f)):
                    for variable, value in row.items():
                        out.write(f"{path.stem},{number},{variable},{value}\n")
                        rows += 1
        out.write(f"#end,{rows}\n")


if __name__ == "__main__":
    main()
