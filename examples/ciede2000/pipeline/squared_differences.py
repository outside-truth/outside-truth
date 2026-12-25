"""Step 1: ask the installed blessed for the squared CIEDE2000 difference of each pair.

`dist_cie2000` takes RGB colours and converts them with `rgb_to_lab`. The published pairs are
already in Lab, so this script replaces that conversion by one that hands the values through.
What runs is the package's own formula. Its conversion from RGB does not run and is not checked.

Usage: squared_differences.py PAIRS TABLE
"""

import csv
import sys

from blessed import color


def main() -> None:
    pairs, table = sys.argv[1:]
    color.rgb_to_lab = lambda *lab: lab
    with open(pairs, newline="") as f, open(table, "w") as out:
        rows = 0
        for name, *values in list(csv.reader(f))[1:]:
            lab = [float(value) for value in values]
            out.write(f"{name},{color.dist_cie2000(tuple(lab[:3]), tuple(lab[3:]))!r}\n")
            rows += 1
        out.write(f"#end,{rows}\n")


if __name__ == "__main__":
    main()
