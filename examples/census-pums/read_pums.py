"""Split the Census Bureau's files into the expected answers and the pipeline's inputs.

The answers come from the table "PUMS Estimates for User Verification". The inputs are the public
microdata, and the published number of records of each file, which no case asks for.

Usage: read_pums.py DATA_FOLDER CASES INPUTS_FOLDER
"""

import csv
import json
import shutil
import sys
from pathlib import Path

STATES = ("Vermont", "Wyoming")
# The table lists each state's 20 characteristics of persons, then 12 of housing units. It does
# not say which is which; this is the first of the 12.
FIRST_OF_HOUSING = "Total housing units (TYPEHUGQ=1)"


def expected_answers(path: Path) -> dict[str, int]:
    """The published estimate and standard error of every characteristic of the two states."""
    answers, characteristics = {}, {state: [] for state in STATES}
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            state, name = row["STATENAME"], row["CHARACTERISTIC"]
            if state not in STATES:
                continue
            characteristics[state].append(name)
            kind = "housing" if FIRST_OF_HOUSING in characteristics[state] else "person"
            case = f"{state.lower()}.{kind}"
            answers[f"{case}.estimate.{name}"] = int(row["PUMS_EST_24"])
            answers[f"{case}.standard_error.{name}"] = int(row["PUMS_SE_24"])
    for state, names in characteristics.items():
        if len(set(names)) != 32 or names.index(FIRST_OF_HOUSING) != 20:
            raise SystemExit(f"{path.name} does not list 20 + 12 characteristics for {state}")
    return answers


def record_counts(path: Path) -> dict[str, int]:
    """How many records the Bureau says that each state's two files hold."""
    counts = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["FILE_DESCRIPTION"] in STATES:
                kind = row["FILE_TYPE"].lower()
                counts[f"{row['FILE_DESCRIPTION'].lower()}.{kind}"] = int(row["NUMBER_OF_RECORDS"])
    if len(counts) != 2 * len(STATES):
        raise SystemExit(f"{path.name} does not list two files for each state")
    return counts


def main() -> None:
    data, cases, inputs = map(Path, sys.argv[1:])
    cases.write_text(json.dumps(expected_answers(data / "pums_estimates_24.csv"), indent=1))
    counts = record_counts(data / "pums_record_count_24.csv")
    (inputs / "record_counts.json").write_text(json.dumps(counts, indent=1))
    for path in data.glob("csv_*.zip"):
        shutil.copy(path, inputs)


if __name__ == "__main__":
    main()
