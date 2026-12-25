# A real bug: partial correlation in pingouin 0.6.0

[Pingouin](https://pingouin-stats.org) is a statistics package for researchers. In March 2026 a user
reported, with a clear example, that `partial_corr` gives wrong results when the variables differ by
many orders of magnitude: 0.83 instead of -0.06
([issue 509](https://github.com/raphaelvallat/pingouin/issues/509)). The maintainer released a fix the
next day ([pull request 510](https://github.com/raphaelvallat/pingouin/pull/510), version 0.6.1).

**Other people found and fixed this bug. This tool did not.** The example shows one thing: run on the
version before the fix, a check against an outside truth reports it.

**The cause.** Version 0.6.0 inverts the covariance matrix in the data's own units, with NumPy's `pinv`.
That function discards every direction smaller than 1e-15 of the largest, and before that point digits
are already lost. Version 0.6.1 standardises the variables first.

**Why the package's tests missed it.** At 0.6.0 they compare `partial_corr` with an R package, to seven
decimal places. That is a good test, and it passes. But the columns it uses all have a standard
deviation near 1, and the other partial correlation tests use columns within a factor of about four
of each other. No test changes a variable's unit. The fix added one that does.

## The truth

NIST does not print partial correlations. It certifies the estimate and the standard error of each
regression coefficient. The partial correlation follows exactly: t = estimate / error, and
r = t / sqrt(t² + residual degrees of freedom).
[The reader](read_partial_correlations.py) has the proof. [A test](test_partial_correlation.py)
computes the same values from NIST's data with exact fractions, without a regression. The two agree
to 14 significant digits, in the smallest values too.

There are five classes: four NIST datasets, and Longley once more in other units. NIST's file for Longley
has 60323 and 234289 where we read thousands of people and millions of dollars. The second version writes
these numbers out in full. **That rescaling is ours, not NIST's.** A partial correlation does not depend
on units, so the answers are the same; a test checks that exactly.

An answer is right if it is off by at most 0.00000005: the seven decimals that the package's own tests ask for.
**We had seen the results** before we chose this tolerance, the classes and the held-out part.

## What it reports

From the repository's root. The first run downloads about 70 MB of packages into uv's cache, and a Python 3.14
if there is none. Both versions run with the same libraries, those of March 2026
([requirements.txt](requirements.txt)). The outputs are from an Apple M4 Pro with macOS 27.3; the
first two are cut to the lines about the results.

```bash
uv run outside-truth fetch examples/partial-correlation/truth.toml
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-0
```

```
Pipeline:  pingouin-0-6-0
Part:      open

  Longley, as in NIST's file      2 of 6 wrong (33%), 95% interval 4.3% to 78%
  Longley, in people and dollars  6 of 6 wrong (100%), 95% interval 54% to 100%
  Wampler3                        1 of 5 wrong (20%), 95% interval 0.51% to 72%
  Wampler4                        0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler5                        not measured: 0 cases in this part and 5 in the other, the minimum is 5

Wrong: longley.x1: the truth is 0.05902226754440335, the pipeline gave 0.059022368869408044
Wrong: longley.x6: the truth is 0.8011397162372049, the pipeline gave 0.8011540615311903
Wrong: wampler3.x1: the truth is 0.00010924190252160318, the pipeline gave 0.00010912373044536812
Wrong: longley_base_units.x1: the truth is 0.05902226754440335, the pipeline gave -0.1857859938690654
Wrong: longley_base_units.x2: the truth is -0.3358038578524734, the pipeline gave 0.7608196249839599
Wrong: longley_base_units.x3: the truth is -0.8095090449588814, the pipeline gave -0.47355514453541314
Wrong: longley_base_units.x4: the truth is -0.8490839641874625, the pipeline gave -0.5660229316193881
Wrong: longley_base_units.x5: the truth is -0.07513738046364069, the pipeline gave -0.37618532139200456
Wrong: longley_base_units.x6: the truth is 0.8011397162372049, the pipeline gave -0.7132722313179384
5 held-out cases were not scored in this run.
```

```bash
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-1
```

```
Pipeline:  pingouin-0-6-1
Part:      open

  Longley, as in NIST's file      0 of 6 wrong (0%), 95% interval 0% to 46%
  Longley, in people and dollars  0 of 6 wrong (0%), 95% interval 0% to 46%
  Wampler3                        0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler4                        0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler5                        not measured: 0 cases in this part and 5 in the other, the minimum is 5

5 held-out cases were not scored in this run.
```

With `--held-out`, Wampler5 has 5 of 5 wrong for 0.6.0 and 0 of 5 wrong for 0.6.1. The size of the errors:

```bash
uv run python examples/partial-correlation/largest_errors.py
```

```
                              largest    largest    wrong at     wrong at
                              absolute   relative   7 decimals   4 digits
version  dataset              error      error      (declared)   (relative 1e-4)
0.6.0    longley              1.4e-05    1.8e-05    2 of 6       0 of 6
0.6.0    wampler3             1.2e-07    1.1e-03    1 of 5       1 of 5
0.6.0    wampler4             1.1e-08    4.8e-03    0 of 5       2 of 5
0.6.0    wampler5             1.6e-04    1.1e+01    5 of 5       5 of 5
0.6.0    longley_base_units   1.5e+00    4.1e+00    6 of 6       6 of 6
0.6.1    longley              2.6e-13    3.4e-12    0 of 6       0 of 6
0.6.1    wampler3             1.9e-10    1.1e-06    0 of 5       0 of 5
0.6.1    wampler4             3.1e-12    1.2e-07    0 of 5       0 of 5
0.6.1    wampler5             4.5e-13    1.5e-06    0 of 5       0 of 5
0.6.1    longley_base_units   4.6e-13    2.4e-12    0 of 6       0 of 6
```

`outside-truth break` cuts the table between the two steps, and the second step reports it, for both
versions. The check that notices is in [our step](pipeline/correlate.py), not in pingouin.

## What this does not show

- **The famous hard dataset hardly notices.** In NIST's own units Longley is off by 0.000014 at most, and
  passes if only four digits are asked for. The same data in people and dollars gives three of the six
  correlations the wrong sign. A truth in one set of units can miss a bug that depends on units.
- **The Wampler errors are small in absolute terms**, at most 0.00016, and Wampler4 passes. These sets are
  powers of one variable: a stress test, not a typical study.
- **It is not an error rate for real analyses.** We chose the datasets, and the answers for one dataset
  come from one matrix, so they are not independent, as the intervals assume.
- **The counts for 0.6.0 can differ on another machine**, where an error is close to the tolerance. They
  even change with the order of the columns.
- It checks r only, not the p-value or the interval, and nothing else in the package.
