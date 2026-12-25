# A real bug: the colour terms of Optiland 0.6.1

[Optiland](https://github.com/optiland/optiland) is a Python library for designing lenses. Its release 0.6.1 got
all six colour terms of three lenses wrong, three of them with the wrong sign, and its own tests expected the
wrong values for two of these lenses. Release 0.6.3 gets all six right. **The project's maintainer and users found
and fixed this. This tool did not.**

| Lens | Colour term, mm | Reported from OpticStudio | Optiland 0.6.1 | Optiland 0.6.3 |
|---|---|---|---|---|
| Singlet | axial | -1.814127 | -1.856420 | -1.814127 |
| | lateral | -0.006577 | -0.011127 | -0.006577 |
| Cooke triplet | axial | -0.078472 | **+0.238325** | -0.078472 |
| | lateral | +0.000937 | +0.026779 | +0.000937 |
| Double Gauss | axial | -0.140017 | **+0.295706** | -0.140017 |
| | lateral | -0.012273 | **+0.018044** | -0.012273 |

*Optiland itself prints the lateral terms with the opposite sign, by its own convention. They are turned here.*

Glass bends blue light more than red, so a lens forms the blue and the red image at slightly different distances
(axial) and in slightly different sizes (lateral). A designer works to make both small. With a wrong sign, the
correction goes the wrong way. The other fifteen values we compared, S1 to S5, describe blur and distortion in a
single colour. Both releases have them right.

## Who asked, who found it, who fixed it

- **Kramer Harrison, the maintainer,** wrote on 2 August 2026 that the project's many tests
  ["only prove that Optiland agrees with *itself*"](https://github.com/optiland/optiland/issues/710), and asked
  users of commercial programs for their values.
- **RayPragma, a user,** reported the Double Gauss on 6 August, and found why its colour terms differed: the
  ray's height was taken one surface too early ([pull request 717](https://github.com/optiland/optiland/pull/717)).
  In the same work the user found a second fault, which touches other lenses: the colours were always the same two,
  whatever the lens was designed for ([pull request 715](https://github.com/optiland/optiland/pull/715)). Both fixes
  were merged on 12 August and released in 0.6.3, on 11 October.
- **DaveReed7983** reported the singlet, and **a third reporter, whose account no longer exists,** the Cooke
  triplet. Both did so after the fix, and confirm it.

Both faults were in the code since the first release, 0.1.0, of September 2024. The tests had recorded the wrong
values as the expected ones, such as
[0.2957](https://github.com/optiland/optiland/blob/v0.6.1/tests/test_aberrations.py#L92) for the Double Gauss.
Now they hold the right ones, and new tests compare the colour terms with the paths of blue and red rays. The
project's [paper](https://doi.org/10.21105/joss.11170) came out in November 2026, after the fix.

## Two ways to the truth

1. **The reports.** The [21 values](truth/reported_values.csv) are as reported, each with its link. A coding
   agent copied them by hand and compared them by script with the reports. The issue asked for such values and states no
   licence for them. We do not know what OpticStudio's licence says about publishing its output.
2. **A trace of our own**, in about [80 lines of plain Python](paraxial_trace.py), from the
   [lenses' shapes and public glass data](truth/lenses.toml). A coding agent wrote it from textbook formulas, without
   Optiland's code. It gives all 21 values to the last reported digit, signs included.

If the two differ, nothing is measured.

## Run it

```bash
uv run outside-truth measure examples/lens-aberrations/truth.toml --pipeline optiland-0-6-1
```

```
  colour terms  6 of 6 wrong (100%), 95% interval 54% to 100%
  S1 to S5      0 of 15 wrong (0%), 95% interval 0% to 22%
```

With `--pipeline optiland-0-6-3`, both lines begin with 0 wrong. The outputs are cut to these lines; they come from
an Apple M4 Pro with macOS 27.3. The first run downloads about 230 MB on such a Mac and 320 MB on Linux, by PyPI's
file sizes, and takes minutes. uv's cache then shows up to 3 GB. Later runs take under a minute.

## What this does not show

- **How often lens calculations are wrong.** These are three lenses that the project chose, and one fault, the
  ray's height, is enough to make all six terms wrong. The intervals treat the cases as independent, and they are not.
- **A blind test.** The issue prints Optiland's values from before and after the fix, so we knew what to expect. We
  fixed the cases and the tolerance before our first run. Later we dropped ten invented thin lenses, which the trace
  made unnecessary: 0.6.1 had 4 of them wrong, 0.6.3 none.
- **That 1% is the right limit for colour.** The maintainer set it for S1 to S5 before any value came in. For colour it
  is our choice. The smallest error of 0.6.1 is 2.3%; 0.6.3 is never off by more than the rounding.
