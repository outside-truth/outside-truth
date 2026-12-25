"""Step 1: unzip the microdata, recode the records and keep their weights. No package is involved.

The table gets one row per record: its state, its kind, a 1 or a 0 for each characteristic, and its
81 weights. The rows are in the order of the Bureau's serial numbers, so that a household and its
members stay together. The serial numbers themselves are left out.

Usage: select_records.py INPUTS_FOLDER TABLE
"""

import csv
import io
import sys
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path

Record = dict[str, str]
STATES = {"50": "vermont", "56": "wyoming"}


def code(variable: str, *codes: int) -> Callable[[Record], bool]:
    """Whether the variable has one of the codes. A blank, "not applicable", has none."""
    return lambda record: record[variable] != "" and int(record[variable]) in codes


def age(first: int, last: int = 99) -> Callable[[Record], bool]:
    return code("AGEP", *range(first, last + 1))


# The names are those of the Bureau's table. Where a name holds the variable and its codes, they
# are used as they stand. The rest comes from the 2024 data dictionary: AGEP is the age, NP the
# number of persons in a housing unit and 0 in a vacant one, and TYPEHUGQ is 1 for a housing unit.
CHARACTERISTICS: dict[str, dict[str, Callable[[Record], bool]]] = {
    "person": {
        "Total population": lambda record: True,
        "Housing unit population (RELSHIPP=20-36)": code("RELSHIPP", *range(20, 37)),
        "GQ population (RELSHIPP=37-38)": code("RELSHIPP", 37, 38),
        "GQ institutional population (RELSHIPP=37)": code("RELSHIPP", 37),
        "GQ noninstitutional population (RELSHIPP=38)": code("RELSHIPP", 38),
        "Total males (SEX=1)": code("SEX", 1),
        "Total females (SEX=2)": code("SEX", 2),
        "Age 0-4": age(0, 4),
        "Age 5-9": age(5, 9),
        "Age 10-14": age(10, 14),
        "Age 15-19": age(15, 19),
        "Age 20-24": age(20, 24),
        "Age 25-34": age(25, 34),
        "Age 35-44": age(35, 44),
        "Age 45-54": age(45, 54),
        "Age 55-59": age(55, 59),
        "Age 60-64": age(60, 64),
        "Age 65-74": age(65, 74),
        "Age 75-84": age(75, 84),
        "Age 85 and over": age(85),
    },
    "housing": {
        "Total housing units (TYPEHUGQ=1)": code("TYPEHUGQ", 1),
        "Total occupied units": lambda r: r["TYPEHUGQ"] == "1" and int(r["NP"]) > 0,
        "Owner occupied units (TEN in 1,2)": code("TEN", 1, 2),
        "Renter occupied units (TEN in 3,4)": code("TEN", 3, 4),
        "Owned with a mortgage (TEN=1)": code("TEN", 1),
        "Owned free and clear (TEN=2)": code("TEN", 2),
        "Rented for cash (TEN=3)": code("TEN", 3),
        "No cash rent (TEN=4)": code("TEN", 4),
        "Total vacant units": lambda r: r["TYPEHUGQ"] == "1" and int(r["NP"]) == 0,
        "For rent (VACS=1)": code("VACS", 1),
        "For sale only (VACS=3)": code("VACS", 3),
        "All Other Vacant (VACS in 2,4,5,6,7)": code("VACS", 2, 4, 5, 6, 7),
    },
}
WEIGHTS = {
    kind: [name, *(f"{name}{number}" for number in range(1, 81))]
    for kind, name in (("person", "PWGTP"), ("housing", "WGTP"))
}


def records(path: Path) -> Iterator[Record]:
    with zipfile.ZipFile(path) as archive:
        (name,) = (n for n in archive.namelist() if n.endswith(".csv"))
        with archive.open(name) as f:
            yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", newline=""))


def main() -> None:
    inputs, table = map(Path, sys.argv[1:])
    rows = []
    for path in inputs.glob("csv_*.zip"):
        for record in records(path):
            kind = {"P": "person", "H": "housing"}[record["RT"]]
            row = {"state": STATES[record["STATE"]], "kind": kind}
            row |= {name: int(has(record)) for name, has in CHARACTERISTICS[kind].items()}
            row |= {name: record[name] for name in WEIGHTS[kind]}
            place = (record["SERIALNO"], kind, int(record.get("SPORDER", 0)))
            rows.append((place, row))
    rows.sort(key=lambda pair: pair[0])
    columns = ["state", "kind"]
    for kind in CHARACTERISTICS:
        columns += [*CHARACTERISTICS[kind], *WEIGHTS[kind]]
    with table.open("w", newline="") as f:
        out = csv.DictWriter(f, columns, restval="", lineterminator="\n")
        out.writeheader()
        out.writerows(row for _, row in rows)


if __name__ == "__main__":
    main()
