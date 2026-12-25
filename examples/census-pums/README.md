# Survey data against the Census Bureau's own table

Every year the US Census Bureau publishes anonymised survey records, and with them a table of
[estimates and standard errors for user verification](https://www.census.gov/programs-surveys/acs/microdata/documentation/2024.html),
so that people can check their own processing. This example does that check. The records are recoded by a step of
ours, and [PyPUMS](https://github.com/chekos/pypums) 0.3.1 turns them into weighted totals and standard errors.

**Nothing was wrong.** All 64 published figures for Wyoming came out right on the first run, and so did all 64 for
Vermont, which was held out and scored afterwards.

The commits that added this part of PyPUMS name a coding agent as co-author
([pull request 299](https://github.com/chekos/pypums/pull/299)). The project's
[own test of a standard error](https://github.com/chekos/pypums/blob/v0.3.1/tests/test_to_survey.py) asks that it be
above zero, which most wrong formulas would pass. Now there is evidence from outside for the formula.

## Run it

This downloads 4 MB of data, and 50 to 80 MB of packages into uv's cache, with Python 3.14 if there is none. The
outputs are cut to the lines that matter; they come from an Apple M4 Pro with macOS 27.3.

```bash
uv run outside-truth fetch examples/census-pums/truth.toml
uv run outside-truth measure examples/census-pums/truth.toml --pipeline sound
```

```
  person estimates         0 of 20 wrong (0%), 95% interval 0% to 17%
  person standard errors   0 of 20 wrong (0%), 95% interval 0% to 17%
  housing estimates        0 of 12 wrong (0%), 95% interval 0% to 26%
  housing standard errors  0 of 12 wrong (0%), 95% interval 0% to 26%
```

With `--held-out`, for Vermont, the four lines are the same.

- **The estimates judge our [first step](pipeline/select_records.py)**: which records count as "Age 0-4" or "For rent".
  PyPUMS only adds up their weights.
- **The standard errors judge PyPUMS**: it takes the 80 replicate weights that come with each record, and applies the
  formula of the Bureau's [user guide](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/2024ACS_PUMS_User_Guide.pdf).

## A planted fault that the estimates do not show

`planted-scale` is **wrong on purpose**: it passes PyPUMS a scale of 1/80 where the Bureau says 4/80. Every
estimate stays right, and every standard error is half of what it should be.

```bash
uv run outside-truth measure examples/census-pums/truth.toml --pipeline planted-scale
```

```
  person estimates         0 of 20 wrong (0%), 95% interval 0% to 17%
  person standard errors   17 of 20 wrong (85%), 95% interval 62% to 97%
  housing estimates        0 of 12 wrong (0%), 95% interval 0% to 26%
  housing standard errors  12 of 12 wrong (100%), 95% interval 74% to 100%
```

The other three standard errors are zero, and half of zero is still right. Counted in one class, this would be "29 of
64 wrong". Kept apart, the classes show that the recoding is sound and the error calculation is not.

## Half a table

`planted-no-count-check`, also **wrong on purpose**, does not ask whether the first step's table is whole.

```bash
uv run outside-truth break examples/census-pums/truth.toml --pipeline planted-no-count-check
```

```
  select (4070863 of 8142502 bytes kept): NOT REPORTED
      exit status 0 and a full result; 116 of 128 answers changed
```

Half of the table gives Wyoming 275,100 people in place of 587,618. Somebody who does not know the state may not
notice, because the shares still look right: 51.5% are male (whole table: 51.3%), and 72.8% of the occupied homes are
owned (71.6%). The sound version compares its rows with the
[number of records](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/estimates/pums_record_count_24.csv) that
the Bureau publishes for each file, and stops:

```bash
uv run outside-truth break examples/census-pums/truth.toml --pipeline sound
```

```
  select (4070863 of 8142502 bytes kept): reported as a failure
      step estimate: exit status 1: the table has {'vermont.housing': 2073, …
```

## What this does not show

- **Only weighted totals of two small states in one year.** No means, medians, regressions or joined files. PyPUMS's
  download from the Census API is not used, because it needs a key: the files come from the Bureau's site.
- **The rows are not independent**, as the intervals assume. They come from the same records, and some follow from
  others: owners and renters add up to occupied homes.
- **What was fixed before the first run:** the states, the characteristics, the classes, the recoding and the
  tolerance of 0.5, since the table is rounded to whole numbers. We had read the table and PyPUMS's source by then.
- **The mapping is partly ours.** Most names in the table hold the variable and its codes. For ages, occupied and vacant
  homes we took the variables from the Bureau's
  [data dictionary](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/data_dict/PUMS_Data_Dictionary_2024.txt).

The check itself is not new. The guide of the R package
[tidycensus](https://github.com/walkerke/tidycensus/blob/master/vignettes/pums-data.Rmd) compares three figures with the
same table. This example compares every row for its two states, by class.

## The data

U.S. Census Bureau, 2024 American Community Survey 1-year Public Use Microdata Sample. The files are downloaded, checked
against a pinned sha256, and not copied into this repository. We found no terms beside the files. The Bureau's
[terms for its API](https://www.census.gov/data/developers/about/terms-of-service.html) forbid using such data to identify
anyone, and we keep to that: the example prints totals and numbers of records, and no single record. The Census Bureau
does not endorse this example, and neither does the maintainer of PyPUMS.
