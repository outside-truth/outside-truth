"""Ask Optiland for the third-order aberrations of three of its own lenses and of thin lenses.

It is run with one released version of Optiland or another, and is the same file for both.

Usage: aberrations.py THIN_LENSES_JSON RESULTS
"""

import json
import sys
from pathlib import Path

from optiland.materials import BaseMaterial
from optiland.optic import Optic
from optiland.samples.objectives import CookeTriplet, DoubleGauss
from optiland.samples.simple import SingletStopSurf2

BLUE, YELLOW, RED = 0.4861, 0.5876, 0.6563  # micrometres


class ThreeLineGlass(BaseMaterial):
    """A glass that is known at three wavelengths only, and refuses any other."""

    def __init__(self, blue: float, yellow: float, red: float):
        super().__init__()
        self.lines = {BLUE: blue, YELLOW: yellow, RED: red}

    def _calculate_n(self, wavelength, **kwargs):
        return self.lines[float(wavelength)]

    def _calculate_k(self, wavelength, **kwargs):
        return 0.0


def thin_lens(radii, n, n_blue, n_red, object_distance) -> Optic:
    first, second = (r if r is not None else float("inf") for r in radii)
    far = object_distance is None
    lens = Optic()
    lens.surfaces.add(index=0, thickness=float("inf") if far else object_distance)
    glass = ThreeLineGlass(n_blue, n, n_red)
    lens.surfaces.add(index=1, radius=first, thickness=0.0, material=glass, is_stop=True)
    # Where the image surface stands does not enter these aberrations.
    lens.surfaces.add(index=2, radius=second, thickness=100.0)
    lens.surfaces.add(index=3)
    lens.set_aperture(aperture_type="EPD", value=10.0)
    lens.fields.set_type(field_type="angle" if far else "object_height")
    lens.fields.add(y=0)
    lens.fields.add(y=1)
    for wavelength in (BLUE, YELLOW, RED):
        lens.wavelengths.add(value=wavelength, is_primary=wavelength == YELLOW)
    return lens


def main() -> None:
    thin_lenses, results = map(Path, sys.argv[1:])
    answers = {}
    for name, sample in (
        ("singlet", SingletStopSurf2),
        ("cooke", CookeTriplet),
        ("gauss", DoubleGauss),
    ):
        found = sample().aberrations
        for number, value in enumerate(found.seidels(), 1):
            answers[f"{name}.S{number}"] = float(value)
        answers[f"{name}.axial"] = float(sum(found.LchC()))
        answers[f"{name}.lateral"] = float(sum(found.TchC()))
    for lens in json.loads(thin_lenses.read_text()):
        case = lens.pop("case")
        answers[case] = float(sum(thin_lens(**lens).aberrations.LchC()))
    results.write_text(json.dumps(answers, indent=1))


if __name__ == "__main__":
    main()
