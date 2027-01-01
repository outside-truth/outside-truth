"""Read the R Handbook's Conover example, separating its p-values from the sales counts.

Usage: read_quade.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER
"""

import csv
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BRANDS = "ABCDE"


class Text(HTMLParser):
    """Keep the handbook's paragraph and line breaks, without its HTML formatting."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"br", "p", "h3"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"p", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def lines(self):
        return [" ".join(line.split()) for line in "".join(self.parts).splitlines() if line.strip()]


def between(lines: list[str], start: str, end: str) -> list[str]:
    if lines.count(start) != 1:
        raise ValueError(f"expected one {start!r}")
    first = lines.index(start) + 1
    return lines[first : lines.index(end, first)]


def read(path: Path) -> tuple[dict[str, float], list[list[str]]]:
    parser = Text()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    section = between(parser.lines(), "Example from Conover", "References")
    rows = [line.split() for line in between(section, "Store A B C D E", '")')]
    if (
        len(rows) != 7
        or any(len(row) != 6 for row in rows)
        or [row[0] for row in rows] != [str(i) for i in range(1, 8)]
        or any(not count.isdecimal() for row in rows for count in row[1:])
    ):
        raise ValueError("expected seven stores with five sales counts each")

    table = between(
        section,
        "Pairwise comparisons using Quade's test with TDist approximation",
        "P value adjustment method: fdr",
    )
    if len(table) != 5 or table[0].split() != list(BRANDS[:-1]):
        raise ValueError("expected the lower triangle of the five-brand table")
    answers = {}
    for j, line in enumerate(table[1:], 1):
        row = line.split()
        if len(row) != 5 or row[0] != BRANDS[j] or row[j + 1 :] != ["-"] * (4 - j):
            raise ValueError(f"unexpected row of the p-value table: {line}")
        for i, value in enumerate(row[1 : j + 1]):
            if not re.fullmatch(r"(?:0\.[0-9]{3}|1\.000)", value):
                raise ValueError(f"expected a p-value printed to three decimals: {value}")
            answers[f"{BRANDS[i]}-{BRANDS[j]}"] = float(value)
    return dict(sorted(answers.items())), [list(BRANDS), *(row[1:] for row in rows)]


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:])
    answers, rows = read(truth / "F_11.html")
    cases.write_text(json.dumps(answers, indent=2) + "\n", encoding="utf-8")
    with (inputs / "sales.csv").open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    main()
