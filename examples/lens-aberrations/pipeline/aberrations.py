"""Ask Optiland for the third-order aberrations of three lenses that come with it.

It is run with one released version of Optiland or another, and is the same file for both.
Optiland counts S1 to S5 and the lateral colour the other way round than the truth does, so their
signs are turned here.

Usage: aberrations.py RESULTS
"""

import json
import sys
from pathlib import Path

from optiland.samples.objectives import CookeTriplet, DoubleGauss
from optiland.samples.simple import SingletStopSurf2

LENSES = {"singlet": SingletStopSurf2, "cooke": CookeTriplet, "gauss": DoubleGauss}


def main() -> None:
    answers = {}
    for name, lens in LENSES.items():
        found = lens().aberrations
        for number, value in enumerate(found.seidels(), 1):
            answers[f"{name}.S{number}"] = -float(value)
        answers[f"{name}.axial"] = float(sum(found.LchC()))
        answers[f"{name}.lateral"] = -float(sum(found.TchC()))
    Path(sys.argv[1]).write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
