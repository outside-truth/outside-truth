# Quade's post-hoc comparisons on a published example

[scikit-posthocs](https://github.com/maximtrp/scikit-posthocs) 0.20.0 agrees with all ten published
BH-adjusted p-values for Quade's all-pairs test on one dataset, with the t approximation. The design
has seven stores (blocks) and five brands (treatments), one sales count per store and brand. Five of
its blocks contain ties.

## The truth

W. J. Conover gives the sales counts in *Practical Nonparametric Statistics*, 3rd ed. (Wiley, 1999),
pp. 375–376. The example also appears in the [R documentation for `quade.test`](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/quade.test.html).
The expected answers come from Salvatore S. Mangiafico, *Summary and Analysis of Extension Program
Evaluation in R* (2016, version 1.25.0, revised 2026), [Quade Test, Example from Conover](https://rcompanion.org/handbook/F_11.html).
The author printed the lower triangle of `PMCMRplus::quadeAllPairsTest` with the t approximation and
`p.adjust.method = "fdr"` (the R name for Benjamini–Hochberg). The page gives no PMCMRplus version.

The p-values are printed to three decimal places. The absolute tolerance from [issue #2](https://github.com/outside-truth/outside-truth/issues/2)
is 0.0005000001, half of the last decimal plus 1e-10 for floating-point rounding. Each unordered brand
pair is a case. The reader splits the published answers from the sales counts passed to the pipeline.

The handbook permits non-commercial reproduction with attribution. For-profit reproduction requires permission.
Keep the downloaded page under the ignored `data/` folder and reports local if they quote its answers.
The declaration fixes the SHA-256 of the HTML retrieved on 31 December 2026. If the original page changes,
`fetch` refuses different bytes. Review its contents and provenance before proposing an updated SHA-256.
Conover is credited as the source of the underlying data.

## Run it

From the repository's folder, with uv. The first run installs Python 3.12 if needed and the pinned
packages in [requirements.txt](requirements.txt). Use a container or VM without your keys when running
external packages.

```bash
uv run outside-truth fetch examples/quade/truth.toml
uv run outside-truth measure examples/quade/truth.toml --pipeline scikit-posthocs-0-20-0
uv run outside-truth check scikit-posthocs-0-20-0.report.json
```

On Ubuntu 24.04 (WSL2, x86-64), with Python 3.12.3 and uv 0.13.14, `measure` printed:

```
  Quade pairwise BH-adjusted p-values  0 of 10 wrong (0%), 95% interval 0% to 31%
```

The JSON report is saved in the folder you run from. **The ten comparisons share one dataset and one
multiple-testing adjustment.** The interval is conditional on Outside Truth's independent binomial
model. Its 31% upper end has no established coverage for these dependent comparisons. Zero observed
errors gives a check of this design; accuracy on other datasets, the normal approximation, other
adjustments, missing data and equal block ranges remain outside the published check.

## A second calculation

[Quade's 1979 paper](https://doi.org/10.1080/01621459.1979.10481670) and the
[NIST Dataplot manual](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/quade.htm)
describe the weighted within-block ranks and the t comparisons. [quade_independent.R](quade_independent.R)
uses base R to rank within each block, rank the block ranges (average ranks for ties), fit an additive
ANOVA to the weighted centred ranks, and compute the two-sided t probabilities with 24 residual degrees
of freedom. It adjusts the ten probabilities together with `p.adjust(method = "BH")`, as described by
[Benjamini and Hochberg (1995)](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x).

Run the independent calculation from the same bare inputs, using base R if installed:

```bash
work=$(mktemp -d)
mkdir "$work/inputs"
uv run python examples/quade/read_quade.py examples/quade/data "$work/cases.json" "$work/inputs"
Rscript --vanilla examples/quade/quade_independent.R "$work/inputs/sales.csv" "$work/r.csv"
uv run pytest examples/quade/test_quade.py
```

In the run above the largest difference from the published values was 0.000336164482 (C-E). All ten
R and scikit-posthocs answers agreed to twelve printed decimals, with a largest absolute difference
of 2.22e-16.

The tests check the reader with invented tables and a planted wrong answer, use uv's cache only for
the real run, and compare the R and Python results with absolute tolerance 1e-12 at full precision.
The separate published tolerance stays as declared. The R tests are skipped when `Rscript` is absent.
