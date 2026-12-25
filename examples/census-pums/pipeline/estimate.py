"""Step 2: ask PyPUMS for each characteristic's weighted total and its standard error.

Usage: estimate.py TABLE RECORD_COUNTS RESULTS [--planted-scale] [--planted-no-count-check]
"""

import argparse
import json
from pathlib import Path

import pandas as pd
from pypums.survey import SurveyDesign, to_survey

WEIGHT = {"person": "PWGTP", "housing": "WGTP"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("table", type=Path)
    parser.add_argument("record_counts", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--planted-scale", action="store_true")
    parser.add_argument("--planted-no-count-check", action="store_true")
    args = parser.parse_args()

    groups = {
        ".".join(key): rows for key, rows in pd.read_csv(args.table).groupby(["state", "kind"])
    }
    # PLANTED FAULT, with the option: the table may be cut short, and nobody asks.
    if not args.planted_no_count_check:
        published = json.loads(args.record_counts.read_text())
        found = {group: len(rows) for group, rows in groups.items()}
        if found != published:
            raise SystemExit(f"the table has {found} records, the Bureau published {published}")

    answers = {}
    for group, rows in groups.items():
        kind = group.split(".")[1]
        # A person's row is blank in the columns for housing units, and the other way round.
        rows = rows.drop(columns=["state", "kind"]).dropna(axis="columns", how="all")
        names = [column for column in rows if not column.startswith(WEIGHT[kind])]
        design = to_survey(rows, weight_type=kind)
        if args.planted_scale:
            # PLANTED FAULT: 1/80 averages the 80 squared differences. That is right for some
            # other kinds of replicate weights; the Bureau's need 4/80.
            design = SurveyDesign(design.df, design.weight, design.rep_weights, scale=1 / 80)
        for name in names:
            answers[f"{group}.estimate.{name}"] = float(design.weighted_estimate(name))
            answers[f"{group}.standard_error.{name}"] = design.standard_error(name)
    args.results.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
