# Survey data against the Census Bureau's own table

Every year the US Census Bureau publishes anonymised survey records, and with them a
[table of estimates and standard errors](https://www.census.gov/programs-surveys/acs/microdata/documentation/2024.html),
so that people can check their own processing. Here two pieces of code meet that table:

- **The estimates judge our own [first step](pipeline/select_records.py)**, which decides who counts as "Age 0-4" and which home
  as "For rent". The package only adds up the weights.
- **The standard errors judge [PyPUMS](https://github.com/chekos/pypums) 0.3.1**, a public package, which computes them from the
  80 replicate weights of each record.

**Nothing was wrong:** 64 of 64 estimates and 64 of 64 standard errors, for Wyoming and Vermont together. Vermont was held out.

The commits that added this part of PyPUMS name a coding agent as co-author
([pull request 299](https://github.com/chekos/pypums/pull/299)). The project's
[guide](https://github.com/chekos/pypums/blob/v0.3.1/docs/guides/survey-design.md) states the formula of the Bureau's
[user guide](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/2024ACS_PUMS_User_Guide.pdf), and here the code gave
the Bureau's numbers.

## Run it

This downloads 4 MB of data, and 50 to 80 MB of packages into uv's cache, with Python 3.14 if there is none. Outputs are cut
to the lines that matter, and come from an Apple M4 Pro with macOS 27.3.

```bash
uv run outside-truth fetch examples/census-pums/truth.toml
uv run outside-truth measure examples/census-pums/truth.toml --pipeline sound
```

```
  person estimates         0 of 20 wrong (0%), 95% interval 0% to 17%; 20 more held out
  person standard errors   0 of 20 wrong (0%), 95% interval 0% to 17%; 20 more held out
  housing estimates        0 of 12 wrong (0%), 95% interval 0% to 26%; 12 more held out
  housing standard errors  0 of 12 wrong (0%), 95% interval 0% to 26%; 12 more held out
```

That is Wyoming. With `--held-out`, for Vermont, the counts are the same.

## A planted fault that the estimates do not show

`planted-scale` is **wrong on purpose**: it multiplies by 1/80 where the Bureau says 4/80, which halves every standard error.

```bash
uv run outside-truth measure examples/census-pums/truth.toml --pipeline planted-scale
```

```
  person estimates         0 of 20 wrong (0%), 95% interval 0% to 17%; 20 more held out
  person standard errors   17 of 20 wrong (85%), 95% interval 62% to 97%; 20 more held out
  housing estimates        0 of 12 wrong (0%), 95% interval 0% to 26%; 12 more held out
  housing standard errors  12 of 12 wrong (100%), 95% interval 74% to 100%; 12 more held out
```

The other three standard errors are zero, and half of zero is still right.

## Half a table

`planted-no-count-check`, also **wrong on purpose**, does not ask whether the first step's table is whole.

```bash
uv run outside-truth break examples/census-pums/truth.toml --pipeline planted-no-count-check
```

```
  select (4070863 of 8142502 bytes kept): NOT REPORTED
      exit status 0 and a full result; 116 of 128 answers changed
```

Wyoming now has 275,100 people instead of 587,618. Many shares hardly move: 51.5% are male, against 51.3%. But the share living
in group quarters, such as nursing homes and student halls, doubles from 2.3% to 5.0%. The table is sorted by serial number,
which puts them first, so the cut removes none of them. Neither figure looks impossible.

The sound version compares its rows with the
[number of records](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/estimates/pums_record_count_24.csv) that the
Bureau publishes, and stops.

## What this does not show

- **Only weighted totals, for two small states and one year.** No means, medians or regressions, and not PyPUMS's own download.
- **The rows are not independent**, as the intervals assume: owners and renters add up to occupied homes.
- **Half of the mapping is ours.** 16 of the table's 32 names hold the variable and its codes. For the rest, such as ages and
  vacant homes, we used the Bureau's
  [data dictionary](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/data_dict/PUMS_Data_Dictionary_2024.txt).
- **Not blind.** The recoding, the classes and the tolerance (0.5, as the table is rounded) were fixed before the first run, but
  we had read the table and PyPUMS's source.

The check is not new: the guide of the R package
[tidycensus](https://github.com/walkerke/tidycensus/blob/master/vignettes/pums-data.Rmd) compares three estimates and their
standard errors with the same table.

## The data

U.S. Census Bureau, 2024 American Community Survey 1-year Public Use Microdata Sample. It is downloaded, checked against a pinned
sha256, and not copied here. We found no terms beside the files. The Bureau's
[terms for its API](https://www.census.gov/data/developers/about/terms-of-service.html), which we do not use, forbid identifying
anybody. We keep to that rule too, and print no single record. Neither the Bureau nor PyPUMS's maintainer endorses this example.
