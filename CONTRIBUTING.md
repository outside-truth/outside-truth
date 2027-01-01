# Contributing

Outside Truth is an early prototype, and the declaration format will change. The most useful things you can
send are reports, not code:

- **Run an example** by following the README, and tell us what happened with the
  [I ran the example](https://github.com/outside-truth/outside-truth/issues/new?template=ran-the-example.yml)
  form. Any of the seven examples helps. Getting stuck is as useful as reaching the end.
- **Correct the [audit](docs/audit.md)** if it misreads your skill, or misses one.
- **Name a truth from your field**: a dataset or sample with answers that someone else established. Say who
  established it, where it is, its terms of use, and what it does not cover.
- **Report a wrong verdict.** A wrong count, a false "current" or a false "reported as a failure" matters
  more than anything else here. Please include the declaration and the full output.

Do not put private or personal data in an issue: issues are public.

## Changing the code

Please open an issue before a large change. Tests that need downloaded files or packages are skipped until these
commands have run, from the repository's folder. The five examples before Quade download about 150 MB on a Mac with
Apple silicon and 210 MB on Linux, by PyPI's file sizes. Quade installs its own pinned packages. uv also installs Python
3.12 and 3.14 if they are missing. The `measure` commands for `blessed-1-52-0` and
`pingouin-0-6-0` end with exit status 1, because those releases have the bug. So does the
one on unit conversions, because it finds errors:

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml
uv run outside-truth fetch examples/ciede2000/truth.toml
uv run outside-truth fetch examples/partial-correlation/truth.toml
uv run outside-truth fetch examples/census-pums/truth.toml
uv run outside-truth fetch examples/unit-conversions/truth.toml
uv run outside-truth fetch examples/quade/truth.toml
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-53-0
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-0
uv run outside-truth measure examples/partial-correlation/truth.toml --pipeline pingouin-0-6-1
uv run outside-truth measure examples/census-pums/truth.toml --pipeline sound
uv run outside-truth measure examples/unit-conversions/truth.toml
uv run outside-truth measure examples/quade/truth.toml --pipeline scikit-posthocs-0-20-0
```

Two tests of the lens example stay skipped, because its packages take another 230 MB on such a Mac and 320 MB on Linux, and
up to 3 GB in uv's cache. To run them too, first run this, which also ends with exit status 1:

```bash
uv run outside-truth measure examples/lens-aberrations/truth.toml --pipeline optiland-0-6-1
```

If `measure` says that a file "is no usable report", an older version of the tool made it: move it away.

The two independent R checks of the Quade example also need base R (`Rscript`); see its
[README](examples/quade/README.md).

Then run the checks:

```bash
uv run pytest && uv run ruff check && uv run ruff format --check
```

- Mark a planted fault as planted, in the code and in its name.
- Quote only output that a command really gave.
- Do not commit the downloaded reference files, or a report on the colour pairs: it repeats their values.
- If a coding agent wrote the change, say so in the pull request, and say what you checked yourself.
