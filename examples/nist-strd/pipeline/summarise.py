"""Step 2: compute each dataset's statistics from the table.

Usage: summarise.py TABLE RESULTS [--planted-variance] [--planted-no-end-check]
"""

import argparse
import json
from pathlib import Path

import planted_faults
import statistics_sound as sound


def whole_rows(lines: list[str]) -> list[str]:
    """The table's rows, or a failure when it does not end with the count it should have."""
    if not lines or lines[-1] != f"#end,{len(lines) - 1}":
        raise SystemExit("the table is cut short: its closing count is missing or wrong")
    return lines[:-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("table", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--planted-variance", action="store_true")
    parser.add_argument("--planted-no-end-check", action="store_true")
    args = parser.parse_args()
    read = planted_faults.rows_without_end_check if args.planted_no_end_check else whole_rows
    deviation = (planted_faults if args.planted_variance else sound).standard_deviation

    data: dict[str, dict[str, list[float]]] = {}
    for line in read(args.table.read_text().splitlines()):
        dataset, _, variable, value = line.split(",")
        data.setdefault(dataset, {}).setdefault(variable, []).append(float(value))

    results = {}
    for name, columns in data.items():
        y = columns.pop("y")
        if columns:
            fit = sound.regression([list(row) for row in zip(*columns.values(), strict=True)], y)
            for i, value in enumerate(fit["coefficients"]):
                results[f"{name}.coefficient.b{i}"] = value
            for i, value in enumerate(fit["standard_errors"]):
                results[f"{name}.standard_error.b{i}"] = value
            results[f"{name}.residual_sd"] = fit["residual_sd"]
            results[f"{name}.r_squared"] = fit["r_squared"]
        else:
            results[f"{name}.mean"] = sound.mean(y)
            results[f"{name}.sd"] = deviation(y)
            results[f"{name}.autocorrelation"] = sound.autocorrelation(y)
    args.results.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
