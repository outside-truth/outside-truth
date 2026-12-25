"""Read the conversion factors from NIST's PDF, and hand each package only names to convert.

The factors come from the PDF itself, whose bytes are pinned in truth.toml. Python's standard
library is enough: the pages are compressed text, and what they print is put in reading order. All
white space is dropped, so "foot of mercury, conventional (ftHg)" is compared as one word, and a
subscript such as the "n" of "gn" stays where it is printed.

units.csv says which rows are used, under which short name. names/PACKAGE.csv says what the package
calls each unit. A unit that a package does not offer is not a case for it.

Usage: read_sp811.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER PACKAGE...
"""

import csv
import json
import re
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).parent
PDF = "nistspecialpublication811e2008.pdf"
STRING = rb"\((?:\\.|[^\\()])*\)"
SHOWN = re.compile(
    rb"\[((?:" + STRING + rb"|[^\]()])*)\]\s*TJ|(" + STRING + rb")\s*Tj|<([0-9A-F]+)>\s*Tj"
)
MINUS = b"00ED"  # The minus sign's number in the font that this file uses for symbols.
FACTOR = re.compile(r"\.*(\d(?:\.\d+)?)E([+-])(\d\d)")
HEADING = "ToconvertfromtoMultiplyby"
ROWS = 445
# How the table's second column prints the SI unit that units.csv writes as "meter**2".
PRINTED = {
    "meter**2": "square meter",
    "meter**3": "cubic meter",
    "kilogram/meter": "kilogram per meter",
    "meter/second": "meter per second",
    "meter/second**2": "meter per second squared",
    "pascal*second": "pascal second",
    "1/pascal/second": "reciprocal pascal second",
    "meter**2/second": "meter squared per second",
    "1/meter": "reciprocal meter",
    "candela/meter**2": "candela per square meter",
    "joule/meter**2": "joule per square meter",
    "coulomb/kilogram": "coulomb per kilogram",
    "coulomb*meter": "coulomb meter",
    "ampere/meter": "ampere per meter",
}


def page_text(stream: bytes) -> str:
    """What one page prints, without white space."""
    out = []
    for shown in SHOWN.finditer(stream):
        if shown[3]:
            out.append("-" if shown[3] == MINUS else "\N{REPLACEMENT CHARACTER}")
        for text in re.findall(STRING, shown[1] or shown[2] or b""):
            text = re.sub(rb"\\(\d{3})", lambda octal: bytes([int(octal[1], 8)]), text[1:-1])
            out.append(re.sub(rb"\\(.)", rb"\1", text).decode("cp1252", "replace"))
    return re.sub(r"\s", "", "".join(out))


def pages(pdf: bytes) -> list[str]:
    out = []
    for start in re.finditer(rb"stream\r?\n", pdf):
        try:
            stream = zlib.decompressobj().decompress(pdf[start.end() :])
        except zlib.error:
            continue
        if b" Tf" in stream:
            out.append(page_text(stream))
    return out


def plain(name: str) -> str:
    """The ASCII letters and digits of a name: the PDF's other symbols come out unreliably."""
    return re.sub(r"[^A-Za-z0-9]", "", name)


def table(pdf: bytes) -> list[tuple[str, str, str]]:
    """The rows of Appendix B.8 that have a factor: from, to, and the factor as printed."""
    # The table of contents has the titles too, but no table.
    texts = [text for text in pages(pdf) if HEADING in text]
    first = [i for i, t in enumerate(texts) if "B.8Factorsforunitslistedalphabetically" in t]
    after = [i for i, t in enumerate(texts) if "B.9Factorsforunitslistedbykind" in t]
    if len(first) != 1 or len(after) != 1:
        raise SystemExit("the first page of Appendix B.8 or B.9 was not found exactly once")
    texts = texts[first[0] : after[0]]
    rows = []
    for text in texts:
        body, end = text.split(HEADING, 1)[1], 0
        for factor in FACTOR.finditer(body):
            # "foot(ft)....meter(m)....3.048E-01": the two fields before the factor.
            fields = re.split(r"\.{2,}", body[end : factor.start()])
            end = factor.end()
            if "thestandardvalue" in fields[-1] or "exactconversionfactoris" in fields[-1]:
                continue  # a footnote
            rows.append((fields[-2] if len(fields) > 1 else "", fields[-1], factor[0].lstrip(".")))
    if len(rows) != ROWS:
        raise SystemExit(f"found {len(rows)} rows with a factor, expected {ROWS}")
    return rows


def read_csv(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def factors(rows: list[tuple[str, str, str]]) -> dict[str, str]:
    """The printed factor of each unit in units.csv, from the row with its name and its SI unit."""
    printed: dict[tuple[str, str], str] = {}
    for name, to, factor in rows:
        si = plain(re.sub(r"\(.*", "", to))
        si = "squaremeter" if si == "metersquared" else si  # so printed for the darcy
        # The number of a footnote may follow the name.
        for key in {plain(name), plain(re.sub(r"\d{1,2}$", "", name))}:
            if printed.setdefault((key, si), factor) != factor:
                raise SystemExit(f"the table has two factors from {name} to {to}")
    found = {}
    for row in read_csv("units.csv"):
        name, si = row["name in SP 811"], row["converted to"]
        key = plain(name), plain(PRINTED.get(si, si))
        # Text that has no factor of its own is glued to the front of the row after it.
        names = [k for k in printed if k == key] or [
            k for k in printed if k[0].endswith(key[0]) and k[1] == key[1]
        ]
        if len(names) != 1:
            raise SystemExit(f"{name}, to {si}: in the table {len(names)} times")
        found[row["unit"]] = printed[names[0]]
    return found


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:4])
    factor = factors(table((truth / PDF).read_bytes()))
    units = {row["unit"]: row for row in read_csv("units.csv")}
    answers = {}
    for package in sys.argv[4:]:
        with (inputs / f"{package}.csv").open("w", newline="", encoding="utf-8") as f:
            out = csv.writer(f, lineterminator="\n")
            for row in read_csv(f"names/{package}.csv"):
                if not (name := row["the package's name"]):
                    continue
                unit = units[row["unit"]]
                case = f"{package}/{unit['group']}/{unit['unit']}"
                answers[case] = float(factor[unit["unit"]])
                out.writerow([case, name, unit["converted to"]])
    cases.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
