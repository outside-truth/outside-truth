# A real bug: partial correlation in pingouin 0.6.0

[Pingouin](https://pingouin-stats.org) is a statistics package for researchers. We gave its version 0.6.0 a
well-known economic dataset, which we wrote out in people and dollars. We asked how employment correlates with
each of six other variables, given the other five. All six answers were wrong, three of them with the wrong
sign, and there was no warning. Version 0.6.1 gets all six right.

| | x1 | x2 | x3 | x4 | x5 | x6 |
|---|---|---|---|---|---|---|
| Truth, derived from NIST's values | 0.059 | -0.336 | -0.810 | -0.849 | -0.075 | 0.801 |
| pingouin 0.6.0 | -0.186 | 0.761 | -0.474 | -0.566 | -0.376 | -0.713 |
| pingouin 0.6.1 | 0.059 | -0.336 | -0.810 | -0.849 | -0.075 | 0.801 |

**Other people found and fixed this bug. This tool did not.** The example shows that a check against an
outside truth reports it when it is run on the version before the fix.

## What happened

`partial_corr` inverted the covariance matrix in the data's own units, with NumPy's `pinv`. When the
variables differ by many orders of magnitude, digits are lost, and `pinv` drops what is smaller than 1e-15 of
the largest part. The code worked this way from version 0.4.0 (August 2021) to 0.6.0. A user reported the
instability in March 2024 ([issue 411](https://github.com/raphaelvallat/pingouin/issues/411)). Another reported it
in March 2026, with an example, and proposed the line that fixes it
([issue 509](https://github.com/raphaelvallat/pingouin/issues/509)). The maintainer released a fix the next day:
0.6.1 standardises the variables first ([pull request 510](https://github.com/raphaelvallat/pingouin/pull/510)).

The package's own test of `partial_corr` passes at 0.6.0. It compares with an R package, to seven decimals,
which is a good test. But where the tests of 0.6.0 check a partial correlation's value, the columns have similar spreads,
within a factor of about four. The fix added a test that changes a variable's scale.

**The input is hard, and not only for pingouin.** On the same numbers the default regression of statsmodels
0.14.6 also gets all six wrong, two with the wrong sign, when we compute the correlations from its t-values.
Its summary does warn that the condition number is large, and its other method, `fit(method="qr")`, gets all six right.

## The truth

NIST certifies the estimate and the standard error of each coefficient in Longley's regression. It does not print
partial correlations; they follow exactly, as t / sqrt(t² + residual degrees of freedom), where
t = estimate / error. [The reader](read_partial_correlations.py) has the proof, and
[a test](test_partial_correlation.py) gets the same values from the data with exact fractions.

NIST's file has numbers such as 60323 and 234289: in thousands and in millions, by the size of the numbers.
**We wrote them out in full; NIST did not.** A partial correlation does not depend on units, so the answers
stay the same, which a test checks exactly.

## Run it

The first run downloads about 70 MB of packages into uv's cache, and Python 3.14 if there is none. Both versions
run with the same libraries, those of March 2026 ([requirements.txt](requirements.txt)). The outputs are
cut to the lines per class; they come from an Apple M4 Pro with macOS 27.3.

```bash
uv run outside-truth fetch examples/partial-correlation/truth.toml
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-0
```

```
  Longley, as in NIST's file                     2 of 6 wrong (33%), 95% interval 4.3% to 78%
  Longley, rescaled by us to people and dollars  6 of 6 wrong (100%), 95% interval 54% to 100%
  Wampler3                                       1 of 5 wrong (20%), 95% interval 0.51% to 72%
  Wampler4                                       0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler5                                       no cases; no rate, the minimum is 5 cases; 5 more held out
```

```bash
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-1 \
  --against pingouin-0-6-0.report.json
```

```
  Longley, as in NIST's file                     0 of 6 wrong (0%), 95% interval 0% to 46%
  Longley, rescaled by us to people and dollars  0 of 6 wrong (0%), 95% interval 0% to 46%
  Wampler3                                       0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler4                                       0 of 5 wrong (0%), 95% interval 0% to 52%
  Wampler5                                       no cases; no rate, the minimum is 5 cases; 5 more held out
…
Against the earlier pingouin-0-6-0.report.json, of pipeline pingouin-0-6-0: 9 became right (longley.x1, longley.x6, longley_base_units.x1, longley_base_units.x2, longley_base_units.x3 and 4 more), 0 became wrong, 0 stayed wrong
  Also changed: steps correlate: was pingouin==0.6.0, now pingouin==0.6.1
```

- Wampler3, 4 and 5 are NIST's generated sets, powers of one variable. In absolute terms the errors of 0.6.0 there
  are small, at most 0.00016. Relative to Wampler5's tiny values they are large: that largest error is on a true
  value of 0.00023, and x1 is off by 11 times its value.
- With `--held-out`, Wampler5 has 5 of 5 wrong for 0.6.0 and 0 of 5 wrong for 0.6.1.
- `largest_errors.py` prints the size of the errors in every class.
- `outside-truth break` reports a cut table, by a check in our own step.

## What this does not show

- **How often real analyses are affected.** We chose the datasets, and the answers for one dataset come from one
  matrix, so they are not independent, as the intervals assume.
- **That a famous dataset is enough.** In NIST's own units Longley is off by 0.000014 at most, and passes if
  four digits are asked for.
- **Exact counts for every machine.** An answer is right if it is off by at most 0.00000005, the seven decimals of
  the package's own tests. We chose this, the classes and the held-out part after seeing the results. Some errors
  of 0.6.0 are close to that limit; the six in the table are not. On Ubuntu 24.04 (x86_64) the Wampler3 line for 0.6.0
  reads 2 of 5 wrong, because x2 is off by 0.000000095 there. The other lines are the same.
- Anything but r: no p-values, no intervals, no other function.
