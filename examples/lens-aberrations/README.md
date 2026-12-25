# A real bug: the colour terms of Optiland 0.6.1

[Optiland](https://github.com/optiland/optiland) is a Python library for designing lenses. A colour term says how
far apart a lens puts its blue and its red image. Release 0.6.1 got all six colour terms of three lenses wrong,
three of them with the wrong sign, and its own tests expected the wrong values for two of these lenses. Release
0.6.3 gets all six right. **The project's maintainer and users found and fixed this. This tool did not.**

| Lens | Colour term, mm | Reported from OpticStudio | Optiland 0.6.1 | Optiland 0.6.3 |
|---|---|---|---|---|
| Singlet | axial | -1.814127 | -1.856420 | -1.814127 |
| | lateral | -0.006577 | -0.011127 | -0.006577 |
| Cooke triplet | axial | -0.078472 | **+0.238325** | -0.078472 |
| | lateral | +0.000937 | +0.026779 | +0.000937 |
| Double Gauss | axial | -0.140017 | **+0.295706** | -0.140017 |
| | lateral | -0.012273 | **+0.018044** | -0.012273 |

*Optiland prints the lateral terms with the opposite sign, turned here. This convention is stated in the
[issue](https://github.com/optiland/optiland/issues/710) and on the project's
[validation page](https://github.com/optiland/optiland/blob/master/docs/validation.rst).*

Glass bends blue light more than red, so the two images form at different distances (axial) and in different
sizes (lateral). A wrong sign sends a designer's correction the wrong way. S1 to S5, the errors within a single colour, are right in both releases.

## Who asked, who found it, who fixed it

- **Kramer Harrison, the maintainer,** wrote on 2 August 2026 that the project's tests
  ["only prove that Optiland agrees with *itself*"](https://github.com/optiland/optiland/issues/710), and asked
  users of commercial programs for values.
- **RayPragma, a user,** reported the Double Gauss on 6 August, and found why its colour terms differed: the
  ray's height was taken one surface too early ([pull request 717](https://github.com/optiland/optiland/pull/717)).
  The same user found a second fault, which touches other lenses: the colours were always the same two
  ([pull request 715](https://github.com/optiland/optiland/pull/715)). Release 0.6.3 of
  11 October has both fixes.
- **DaveReed7983** reported the singlet, and **a third reporter, whose account no longer exists,** the Cooke
  triplet. Both came after the fix and confirm it.

Both faults were in the code since 0.1.0, of September 2024. The tests expected wrong values, such as
[0.2957](https://github.com/optiland/optiland/blob/v0.6.1/tests/test_aberrations.py#L92) for the Double Gauss.
They are corrected now. The project's
[paper](https://doi.org/10.21105/joss.11170) came out in November 2026, after the fix.

## Two ways to the truth

1. **The reports.** The [21 values](truth/reported_values.csv) are as reported, each with its link. A coding
   agent copied them by hand and checked them by script. The issue states no licence for them, and we do not know
   what OpticStudio's licence says about publishing output.
2. **A trace of our own**, in about [80 lines of plain Python](paraxial_trace.py), from the
   [lenses' shapes and public glass data](truth/lenses.toml). It gives all 21 values to the last reported digit,
   signs included. A coding agent wrote it after our first run, knowing all 21 values and having read both faults in
   Optiland's source. It uses textbook formulas, none of Optiland's code, and has nothing to adjust.

If the two differ, nothing is measured.

## Run it

```bash
uv run outside-truth measure examples/lens-aberrations/truth.toml --pipeline optiland-0-6-1
```

```
  colour terms  6 of 6 wrong (100%), 95% interval 54% to 100%
  S1 to S5      0 of 15 wrong (0%), 95% interval 0% to 22%
```

The output, from an Apple M4 Pro with macOS 27.3, is cut to these lines. With `optiland-0-6-3`, both begin with 0
wrong. The first run downloads about 230 MB on such a Mac (320 MB on Linux) and fills uv's cache with
up to 3 GB.

## What this does not show

- **How often lens calculations are wrong.** The project chose the lenses, and the fault in the ray's
  height alone makes all six terms wrong.
- **A blind test.** We fixed cases and tolerance before our first run, but the issue had shown us Optiland's values from
  before and after the fix.
- **That 1% is the right limit for colour.** The maintainer set it for S1 to S5 before any value came in;
  for colour it is our choice. The smallest colour error of 0.6.1 is 2.3%.
