"""Run scikit-posthocs on the bare sales counts, one adjusted p-value per unordered pair."""

import csv
import json
import math
import sys
from itertools import combinations
from pathlib import Path

BRANDS = "ABCDE"


def read_sales(path: Path) -> list[list[int]]:
    with path.open(newline="", encoding="utf-8") as f:
        header, *rows = csv.reader(f)
    if (
        header != list(BRANDS)
        or len(rows) != 7
        or any(len(row) != len(BRANDS) for row in rows)
        or any(not count.isdecimal() for row in rows for count in row)
    ):
        raise ValueError("expected seven complete blocks in brand order A to E")
    return [[int(count) for count in row] for row in rows]


def pairwise_values(index, columns, values) -> dict[str, float]:
    # For matrix input scikit-posthocs 0.20.0 names each treatment by its zero-based column.
    labels = list(range(len(BRANDS)))
    if list(index) != labels or list(columns) != labels:
        raise ValueError("unexpected or duplicate treatment labels")
    if len(values) != len(labels) or any(len(row) != len(labels) for row in values):
        raise ValueError("incomplete p-value matrix")
    answers = {}
    for i, j in combinations(labels, 2):
        pair = f"{BRANDS[i]}-{BRANDS[j]}"
        p = float(values[i][j])
        if not math.isfinite(p) or not 0 <= p <= 1 or p != float(values[j][i]):
            raise ValueError(f"invalid or asymmetric p-value for {pair}")
        answers[pair] = p
    return answers


def main() -> None:
    from scikit_posthocs import posthoc_quade

    sales, results = map(Path, sys.argv[1:])
    matrix = posthoc_quade(read_sales(sales), dist="t", p_adjust="fdr_bh")
    answers = pairwise_values(matrix.index, matrix.columns, matrix.to_numpy())
    results.write_text(json.dumps(answers, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
