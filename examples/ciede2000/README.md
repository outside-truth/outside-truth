# A real bug: the colour difference in blessed, up to 1.52.0

[blessed](https://github.com/jquast/blessed) is a Python library for terminal programs, not research
software. To show a colour on a terminal that has few colours, it picks a close one, by default with
CIEDE2000, a standard formula for how different two colours look.

Up to release 1.52.0, blessed computed that formula wrongly. It used hue angles in radians as if they were
degrees, and several other terms also differed from the published formula.

- **Since when.** The function has been in the package since 1.17.0, of January 2020, and was the default from
  the start. Its code was tidied over the years, but each version in the
  [file's history](https://github.com/jquast/blessed/commits/1.52/blessed/color.py) up to 1.52.0 gives the same
  wrong answers on the pairs below.
- **Report and fix.** [Issue 321](https://github.com/jquast/blessed/issues/321) described a symptom in November
  2025: swapping the two colours changed the distance. The formula was reported in
  [issue 424](https://github.com/jquast/blessed/issues/424) and fixed in
  [pull request 425](https://github.com/jquast/blessed/pull/425), released in 1.53.0 on 20 November 2026.
- **An outside truth, adopted by the project.** The fix first came with three of the published pairs as a test.
  A reviewer [asked for published values](https://github.com/jquast/blessed/pull/425#discussion_r4570049158) in
  place of another test, which repeated the formula it was testing. All 34 pairs followed.
- **How much it mattered.** Little, in the maintainer's view: the changelog speaks of "small mathematics errors",
  and he called the corrected result
  ["imperceptibly different"](https://github.com/jquast/blessed/pull/425#issuecomment-6880015510).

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
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0 | head -n 17
```

```
Truth:     CIEDE2000 test pairs of Sharma, Wu and Dalal (2005), version file dated 2006-01-22
           established by Gaurav Sharma (University of Rochester), Wencheng Wu and Edul N. Dalal (Xerox)
Pipeline:  blessed-1-52-0: squared differences > differences
Part:      open (every case that is not held out)
Right if:  within 5e-05 of the truth

  signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
  hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
  large colour differences           4 of 4 wrong; no rate, the minimum is 5 cases
  pairs 21-24, purpose not stated    4 of 4 wrong; no rate, the minimum is 5 cases
  examples published in 2001         no cases; no rate, the minimum is 5 cases; 10 more held out
The intervals hold only under the binomial model, which takes the cases as independent.
Cases that share a formula or a dataset may not be.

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
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-53-0 | head -n 13
```

```
Truth:     CIEDE2000 test pairs of Sharma, Wu and Dalal (2005), version file dated 2006-01-22
           established by Gaurav Sharma (University of Rochester), Wencheng Wu and Edul N. Dalal (Xerox)
Pipeline:  blessed-1-53-0: squared differences > differences
Part:      open (every case that is not held out)
Right if:  within 5e-05 of the truth

  signed chroma and hue differences  0 of 6 wrong (0%), 95% interval 0% to 46%
  hue angle and mean hue             0 of 10 wrong (0%), 95% interval 0% to 31%
  large colour differences           0 of 4 wrong; no rate, the minimum is 5 cases
  pairs 21-24, purpose not stated    0 of 4 wrong; no rate, the minimum is 5 cases
  examples published in 2001         no cases; no rate, the minimum is 5 cases; 10 more held out
The intervals hold only under the binomial model, which takes the cases as independent.
Cases that share a formula or a dataset may not be.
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
that equal colours have distance 0 and that different colours have a distance above 0. Where they compute
distances and ask for one exact terminal colour, the colour they start from is itself in the palette, so its
distance is 0. Elsewhere they accept a range. All of that also holds for a wrong formula. What was missing was a
number from outside.

## What this does not show

- **Not an error rate for ordinary colours.** Most of the pairs were chosen to expose mistakes. Some are
  nearly the same pair, so the intervals, which assume independent cases, should be wider.
- **The conversion from RGB is not checked.** `dist_cie2000` takes RGB, and the pairs are in Lab. The
  [first step](pipeline/squared_differences.py) replaces the package's `rgb_to_lab` with a function that
  hands the values through. The project's own new test does the same.
- **Nothing about the colours that a user saw.** This example does not measure whether blessed picked a
  different terminal colour.
- **The held-out part was not blind.** The results on all 34 pairs were known before the classes and the
  tolerance were written down. The tolerance decides one case: pair 34 is off by 0.00006 in 1.52.0. With the
  tolerance of 0.0001 in the package's new test, 33 of 34 would be wrong instead of 34.
- **Two pairs lie on a jump of the formula.** In pairs 10 and 14 the hues are 180 degrees apart, so a last-digit
  difference between two systems could change their answers. No such difference was seen.
- **The truth is the authors' own computation.** They believe that it is correct, and they say that it is not
  an official implementation by the CIE, the body that published the formula.

`break` works here as in the [NIST example](../../README.md#a-step-cut-short), and shows nothing new.

## The data

G. Sharma, W. Wu, E. N. Dalal, "The CIEDE2000 Color-Difference Formula: Implementation Notes, Supplementary
Test Data, and Mathematical Observations", *Color Research and Application*, vol. 30, no. 1, pp. 21-30,
February 2005, [doi:10.1002/col.20070](https://doi.org/10.1002/col.20070).

The file comes from [the authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/), which
provides it "as is" and states no licence for it. So it is downloaded and checked against a pinned sha256, and
not copied into this repository. The authors do not endorse this example, and neither do the maintainers of
blessed.
