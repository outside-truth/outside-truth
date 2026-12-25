"""Ask one installed package to convert 1 of each unit to SI, the way its documentation does.

This file runs once per package, each time in an environment that has only that package. If the
package has the unit but cannot convert it, its error is the answer, and that counts as wrong.

Usage: ask.py PACKAGE NAMES_CSV ANSWERS_JSON
"""

import csv
import importlib
import json
import re
import sys
from pathlib import Path


def inside(module, dotted):
    """`inside("astropy.units", "imperial.foot")` is `astropy.units.imperial.foot`."""
    *parts, name = dotted.split(".")
    return getattr(importlib.import_module(".".join([module, *parts])), name)


def unitpy(name, target):
    from unitpy import Unit

    return (1 * Unit(name)).to(target).value


def dimtensor(name, target):
    from dimtensor import DimArray

    places = {"lux": "photometry", "becquerel": "nuclear", "gray": "nuclear", "sievert": "nuclear"}
    si = inside("dimtensor.core.units", "dimensionless")
    # It has no parser, so "newton/meter**2" is built from its own newton and meter.
    for sign, word, power in re.findall(r"([*/])(\w+)(?:\*\*(\d))?", f"*{target}"):
        place = f"dimtensor.domains.{places[word]}" if word in places else "dimtensor.core.units"
        unit = inside(place, word) ** int(power or 1)
        si = si / unit if sign == "/" else si * unit
    return DimArray([1.0], inside("dimtensor", name)).to(si).data[0]


def pint(name, target):
    from pint import application_registry as ureg

    # The context lets pint turn Gaussian electric units into SI ones. It changes no other unit.
    return ureg.Quantity(1.0, name).to(target, "Gaussian").magnitude


def astropy(name, target):
    # Astropy writes the kelvin "K" or "Kelvin".
    return (1.0 * inside("astropy.units", name)).to(target.replace("kelvin", "K")).value


def main():
    package, names, answers = sys.argv[1:]
    convert = globals()[package]
    found = {}
    with open(names, newline="", encoding="utf-8") as f:
        for case, name, target in csv.reader(f):
            try:
                found[case] = float(convert(name, target))
            except Exception as error:
                found[case] = f"{type(error).__name__}: {error}"
    Path(answers).write_text(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()
