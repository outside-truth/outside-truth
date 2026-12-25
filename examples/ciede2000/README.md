# A real bug: the colour difference in blessed 1.52.0

[blessed](https://github.com/jquast/blessed) is a Python library for terminal programs, not research
software. To show a colour on a terminal that has few colours, it picks a close one, by default with
CIEDE2000, a standard formula for how different two colours look.

Release 1.52.0 computed that formula wrongly. It took hue angles in radians and used them as degrees, and
two other terms differed from the published formula. A user reported it in
[issue 424](https://github.com/jquast/blessed/issues/424) and wrote the fix,
[pull request 425](https://github.com/jquast/blessed/pull/425). The maintainer merged it and released it in
1.53.0 on the same day, 20 November 2026. The package now tests all 34 published pairs.

**This tool did not find the bug.** Run on the release before the fix, it reports it.

## The truth

Sharma, Wu and Dalal published 34 pairs of colours, each with its CIEDE2000 difference to four decimals, so
that people can check their implementations. A pair counts as wrong when the answer is more than 0.00005
away, which is half of the last printed decimal.

The outputs below come from the commands above them, on an Apple M4 Pro with macOS 27.3 and Python 3.14.7.
The first `measure` downloads both releases of blessed and their two dependencies into uv's cache.

```bash
uv run outside-truth fetch examples/ciede2000/truth.toml
```

```
ciede2000testdata.txt: downloaded, sha256 as declared
```

## The release before the fix

```bash
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0 | head -n 14
```

```
Truth:     CIEDE2000 test pairs of Sharma, Wu and Dalal (2005), version file dated 2006-01-22
           established by Gaurav Sharma (University of Rochester), Wencheng Wu and Edul N. Dalal (Xerox)
Pipeline:  blessed-1-52-0
Part:      open

  signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
  hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
  large colour differences           not measured: 4 cases, the minimum is 5; 4 of them wrong
  pairs 21-24, purpose not stated    not measured: 4 cases, the minimum is 5; 4 of them wrong
  examples published in 2001         not measured: 0 cases in this part and 10 in the other, the minimum is 5

Wrong: pair-01: the truth is 2.0425, the pipeline gave 1.1946403528216414
Wrong: pair-02: the truth is 2.8615, the pipeline gave 1.6995400644369525
Wrong: pair-03: the truth is 3.4412, the pipeline gave 2.2302779812378453
```

```bash
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0 --held-out | grep 95%
```

```
  examples published in 2001         10 of 10 wrong (100%), 95% interval 69% to 100%
```

## The release with the fix

```bash
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-53-0 | head -n 11
```

```
Truth:     CIEDE2000 test pairs of Sharma, Wu and Dalal (2005), version file dated 2006-01-22
           established by Gaurav Sharma (University of Rochester), Wencheng Wu and Edul N. Dalal (Xerox)
Pipeline:  blessed-1-53-0
Part:      open

  signed chroma and hue differences  0 of 6 wrong (0%), 95% interval 0% to 46%
  hue angle and mean hue             0 of 10 wrong (0%), 95% interval 0% to 31%
  large colour differences           not measured: 4 cases, the minimum is 5
  pairs 21-24, purpose not stated    not measured: 4 cases, the minimum is 5
  examples published in 2001         not measured: 0 cases in this part and 10 in the other, the minimum is 5
```

```bash
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-53-0 --held-out | grep 95%
```

```
  examples published in 2001         0 of 10 wrong (0%), 95% interval 0% to 31%
```

The classes follow the paper's own remarks on what its pairs test. Two classes have four cases, under the
declared minimum of five, so they get no rate.

## Why the package's tests missed it

The [colour tests of 1.52](https://github.com/jquast/blessed/blob/1.52/tests/test_color.py) passed. They ask
that equal colours have distance 0 and that different colours have a distance above 0. Where they ask for one
exact terminal colour, the colour they start from is itself in the palette, so its distance is 0. Elsewhere
they accept a range. All of that also holds for a wrong formula. A slightly wrong choice of terminal colour can
be hard to see, too. What was missing was a number from outside.

## What this does not show

- **Not an error rate for ordinary colours.** Most of the pairs were chosen to expose mistakes. Some are
  nearly the same pair, so the intervals, which assume independent cases, should be wider.
- **The conversion from RGB is not checked.** `dist_cie2000` takes RGB, and the pairs are in Lab. The
  [first step](pipeline/squared_differences.py) replaces the package's `rgb_to_lab` with a function that
  hands the values through. The project's own new test does the same.
- **Nothing about the colours that a user saw.** Whether blessed picked a different terminal colour was not
  measured.
- **The held-out part was not blind.** The results on all 34 pairs were known before the classes and the
  tolerance were written down. The tolerance decides one case: pair 34 is off by 0.00006 in 1.52.0. With the
  tolerance of 0.0001 in the package's new test, 33 of 34 would be wrong instead of 34.
- **The truth is the authors' own computation.** They believe that it is correct, and they say that it is not
  an official implementation by the CIE, the body that published the formula.

## A step cut short

The first step asks blessed for squared differences, and the second takes the square roots.

```bash
uv run outside-truth break examples/ciede2000/truth.toml --pipeline blessed-1-53-0
```

```
Pipeline:  blessed-1-53-0, each step's output but the last cut to half in turn

  squared differences (447 of 907 bytes kept): reported as a failure
      step differences: exit status 1: the table is cut short: its closing count is missing or wrong
  differences: not cut, because no step reads its output afterwards
```

## The data

G. Sharma, W. Wu, E. N. Dalal, "The CIEDE2000 Color-Difference Formula: Implementation Notes, Supplementary
Test Data, and Mathematical Observations", *Color Research and Application*, vol. 30, no. 1, pp. 21-30,
February 2005, [doi:10.1002/col.20070](https://doi.org/10.1002/col.20070).

The file comes from [the authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/), which
provides it "as is" and states no licence for it. So it is downloaded and checked against a pinned sha256, and
not copied into this repository. The authors do not endorse this example, and neither do the maintainers of
blessed.
