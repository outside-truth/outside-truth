"""Collect the expected answers, and write what the pipeline is to compute without them.

Two kinds of answer come out of here.

1. Three real lenses. The values that users of OpticStudio reported are in
   truth/reported_values.csv, as the program printed them. OpticStudio gives S1 to S5 and the
   lateral colour the opposite sign to Optiland, and the axial colour the same sign. So the first
   six are negated here. The CODE V column, which nobody had to negate, has the resulting signs.

2. Thin lenses in air, from a formula that can be checked by hand. With f the focal length, V the
   Abbe number and v the distance of the image from the lens,

       axial colour = v for blue light - v for red light = -v * v / (f * V)

   Proof. 1/v = 1/u + (n - 1) * c, with u the distance of the object (negative, on the left) and
   c the difference of the two curvatures. Differentiate: -dv / (v * v) = dn * c. For
   dn = n(blue) - n(red), V = (n - 1) / dn and 1/f = (n - 1) * c, that is dv = -v * v / (f * V).

   The lenses and the glasses are invented by this example, with round numbers.

Usage: read_reported_values.py TRUTH_FOLDER CASES_JSON INPUTS_FOLDER
"""

import csv
import json
import sys
from pathlib import Path

OPPOSITE_SIGN = {"S1", "S2", "S3", "S4", "S5", "lateral"}

# name: radii of the two surfaces in mm (None is flat), n, n(blue), n(red), object distance in mm.
CROWN = (1.5, 1.505, 1.495)  # V = 50
FLINT = (1.6, 1.61, 1.59)  # V = 30
THIN_LENSES = {
    "crown-equiconvex": (100.0, -100.0, *CROWN, 200.0),
    "crown-planoconvex": (None, -25.0, *CROWN, 150.0),
    "crown-meniscus": (40.0, 80.0, *CROWN, 480.0),
    "flint-equiconvex": (60.0, -60.0, *FLINT, 100.0),
    "crown-equiconcave": (-100.0, 100.0, *CROWN, 100.0),
}


def reported(path: Path) -> dict[str, float]:
    """OpticStudio's values, with the signs that Optiland and CODE V use."""
    answers = {}
    with path.open(encoding="ascii", newline="") as f:
        for row in csv.DictReader(f):
            sign = -1 if row["quantity"] in OPPOSITE_SIGN else 1
            answers[f"{row['lens']}.{row['quantity']}"] = sign * float(row["opticstudio"])
    return answers


def thin_lens_colour(r1, r2, n, blue, red, distance: float | None) -> float:
    """The formula above. `distance` is from the object to the lens; None is an infinite one."""
    curvature = (1 / r1 if r1 else 0.0) - (1 / r2 if r2 else 0.0)
    power = (n - 1) * curvature
    abbe = (n - 1) / (blue - red)
    image = 1 / (power - (1 / distance if distance else 0.0))
    return -image * image * power / abbe


def main() -> None:
    truth, cases, inputs = map(Path, sys.argv[1:])
    answers = reported(truth / "reported_values.csv")
    lenses = []
    for name, (r1, r2, n, blue, red, near) in THIN_LENSES.items():
        for place, distance in ("far", None), ("near", near):
            case = f"thin-{place}.{name}"
            answers[case] = thin_lens_colour(r1, r2, n, blue, red, distance)
            lenses.append(
                {"case": case, "radii": [r1, r2], "n": n, "n_blue": blue, "n_red": red}
                | {"object_distance": distance}
            )
    cases.write_text(json.dumps(answers, indent=1))
    (inputs / "thin_lenses.json").write_text(json.dumps(lenses, indent=1))


if __name__ == "__main__":
    main()
