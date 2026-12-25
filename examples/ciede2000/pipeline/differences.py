"""Step 2: take the square roots, since the package returns the square of the difference.

Usage: differences.py TABLE RESULTS
"""

import json
import math
import sys
from pathlib import Path


def main() -> None:
    table, results = map(Path, sys.argv[1:])
    lines = table.read_text().splitlines()
    if not lines or lines[-1] != f"#end,{len(lines) - 1}":
        raise SystemExit("the table is cut short: its closing count is missing or wrong")
    squares = dict(line.split(",") for line in lines[:-1])
    differences = {name: math.sqrt(float(square)) for name, square in squares.items()}
    results.write_text(json.dumps(differences, indent=1))


if __name__ == "__main__":
    main()
