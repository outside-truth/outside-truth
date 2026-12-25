"""Third-order aberrations of a lens, from its shape and its glass. No optics package is used.

Two rays are traced in the paraxial approximation, where a surface of curvature c bends a ray of
height y and slope u by the rule n'u' = nu - y c (n' - n). The marginal ray starts on the axis and
grazes the edge of the pupil. The chief ray starts at the edge of the field and crosses the axis at
the stop. The sums over the surfaces are in textbooks, such as W. T. Welford, Aberrations of Optical
Systems (1986). They are written here with

    A = n (u + y c) for the marginal ray, B the same for the chief ray,
    H = n (u_marginal y_chief - u_chief y_marginal), the same at every surface,
    d(q) = q behind the surface - q in front of it.

S1 to S5 have that book's signs. The two colour terms are these differences, to first order:

    axial    where blue light comes to a focus, less where red light does, along the axis
    lateral  how high red light puts the edge of the image, less how high blue light does
"""

from math import radians, sqrt, tan


def index(glass: dict | None, wavelength: float) -> float:
    if glass is None:
        return 1.0
    first, *rest = glass["coefficients"]
    pairs = list(zip(rest[::2], rest[1::2], strict=True))
    w2 = wavelength**2
    if glass["formula"] == 2:
        return sqrt(1 + first + sum(b * w2 / (w2 - c) for b, c in pairs))
    if glass["formula"] == 3:
        return sqrt(first + sum(b * wavelength**power for b, power in pairs))
    raise ValueError(f"no formula {glass['formula']} here")


def trace(surfaces: list, n: list[float], y: float, u: float) -> list[tuple[float, float, float]]:
    """At each surface: the ray's height, and its slope before and after. Light comes from afar."""
    path = []
    for k, (radius, distance, _) in enumerate(surfaces):
        after = (n[k] * u - y / radius * (n[k + 1] - n[k])) / n[k + 1]
        path.append((y, u, after))
        y, u = y + after * distance, after
    return path


def marginal_and_chief(lens: dict, n: list[float]) -> tuple[list, list]:
    surfaces, stop = lens["surfaces"], lens["stop"] - 1
    parallel, tilted = trace(surfaces, n, 1.0, 0.0), trace(surfaces, n, 0.0, 1.0)
    focal_length = -1 / parallel[-1][2]
    pupil = lens.get("pupil_diameter") or focal_length / lens["f_number"]
    slope = tan(radians(lens["field"]))
    start = -slope * tilted[stop][0] / parallel[stop][0]
    return trace(surfaces, n, pupil / 2, 0.0), trace(surfaces, n, start, slope)


def indices(lens: dict, glasses: dict) -> list[list[float]]:
    """The index in front of the lens and behind each surface, for blue, the design colour, red."""
    media = [None, *(glasses.get(glass) for _, _, glass in lens["surfaces"])]
    return [[index(medium, w) for medium in media] for w in lens["wavelengths"]]


def aberrations(lens: dict, glasses: dict) -> dict[str, float]:
    blue, n, red = indices(lens, glasses)
    marginal, chief = marginal_and_chief(lens, n)
    s1 = s2 = s3 = s4 = s5 = axial = lateral = 0.0
    for k, ((y, u, after), (y_chief, u_chief, _)) in enumerate(zip(marginal, chief, strict=True)):
        c = 1 / lens["surfaces"][k][0]
        a, b = n[k] * (u + y * c), n[k] * (u_chief + y_chief * c)
        bend = y * (after / n[k + 1] - u / n[k])
        petzval = (n[k] * (u * y_chief - u_chief * y)) ** 2 * c * (1 / n[k + 1] - 1 / n[k])
        s1 -= a * a * bend
        s2 -= a * b * bend
        s3 -= b * b * bend
        s4 -= petzval
        s5 -= b / a * (b * b * bend + petzval)
        spread = (blue[k + 1] - red[k + 1]) / n[k + 1] - (blue[k] - red[k]) / n[k]
        axial += a * y * spread
        lateral += b * y * spread
    end = marginal[-1][2]
    return {"S1": s1, "S2": s2, "S3": s3, "S4": s4, "S5": s5} | {
        "axial": -axial / end**2,
        "lateral": -lateral / end,
    }
