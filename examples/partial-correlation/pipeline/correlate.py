"""Step 2: ask pingouin for the partial correlation of y and each predictor, given the others.

It is run with one released version of pingouin or another, and is the same file for both.

Usage: correlate.py TABLE RESULTS
"""

import json
import sys
from pathlib import Path

import pandas as pd
import pingouin as pg


def main() -> None:
    table, results = map(Path, sys.argv[1:])
    lines = table.read_text().splitlines()
    if not lines or lines[-1] != f"#end,{len(lines) - 1}":
        raise SystemExit("the table is cut short: its closing count is missing or wrong")

    datasets: dict[str, dict[str, list[float]]] = {}
    for line in lines[:-1]:
        dataset, _, variable, value = line.split(",")
        datasets.setdefault(dataset, {}).setdefault(variable, []).append(float(value))

    answers = {}
    for name, columns in datasets.items():
        frame = pd.DataFrame(columns)
        predictors = [column for column in frame if column != "y"]
        for x in predictors:
            others = [column for column in predictors if column != x]
            found = pg.partial_corr(data=frame, x=x, y="y", covar=others)
            answers[f"{name}.{x}"] = float(found["r"].iloc[0])
    results.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
