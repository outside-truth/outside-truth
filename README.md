# Outside Truth: check a pipeline against answers it did not write

Outside Truth measures how often a data or analysis pipeline is wrong, using reference data that
neither its author nor a coding agent wrote. When the same person or agent writes a pipeline and its
tests, passing tests show that the two agree, not that the result is right.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lead-dark.svg">
  <img src="docs/images/lead-light.svg" width="420" alt="blessed 1.52.0 passed its own colour tests. Against published pairs of colours it was wrong on 6 of 6 and 10 of 10, in two kinds of pair. Others found the bug, and it is fixed.">
</picture>

**A real bug, found by others and now fixed.** [blessed](https://github.com/jquast/blessed) is a Python library
for terminal programs, not research software. It computed the difference between two colours by a wrong formula,
and its own tests passed. Against
[pairs of colours with published differences](https://doi.org/10.1002/col.20070), this tool prints for release 1.52.0,
in part:

```
signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
large colour differences           not measured: 4 cases, the minimum is 5; 4 of them wrong
…
Wrong: pair-01: the truth is 2.0425, the pipeline gave 1.1946403528216414
```

Each row is something that the pairs were chosen to test, so this is not an error rate for ordinary colours. The bug was reported in [issue 424](https://github.com/jquast/blessed/issues/424) and fixed in
[pull request 425](https://github.com/jquast/blessed/pull/425). The formula was wrong in blessed from release
1.17.0 (January 2020), where it first appeared, up to 1.52.0 (October 2026), and was fixed in 1.53.0 (November
2026). On 1.53.0 the first two rows read "0 of 6 wrong" and "0 of 10 wrong".
[More about this example](examples/ciede2000/README.md).

Run it yourself, with Git, [uv](https://docs.astral.sh/uv/) and a network connection. It ends with exit
status 1, because it finds the errors:

```bash
git clone https://github.com/outside-truth/outside-truth && cd outside-truth &&
  uv run outside-truth fetch examples/ciede2000/truth.toml &&
  uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0
```

**Early prototype (0.0.1).** It has only been tried on small examples, and the declaration format will
change. Whether it catches more than the tests a coding agent writes is an open question, not a result: see the
[draft design](docs/experiment-design.md) of an experiment. What already exists:
[a dated audit of 17 published skills](docs/audit.md) and [related tools](#related-tools).

**Who made it.** Coding agents wrote the code, the examples, the texts and the workflow file, under the author's
direction. Other agents reviewed them. The first review of the tool found 10 blocking defects, and a second, of
the corrected version, found 2 more; all are fixed. The rest was reviewed the same way. Smaller findings remain
open. No independent person has reviewed any of it.

## Try it

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer, which uv can install. The tool has no runtime
dependencies. The examples:

- **The bug shown above**: two releases of blessed against 34 published pairs, in
  [examples/ciede2000](examples/ciede2000/README.md). The releases and their dependencies go into uv's cache.
- **A second real bug**, also found by others and already fixed, in
  [examples/partial-correlation](examples/partial-correlation/README.md).
  [pingouin](https://pingouin-stats.org) is a statistics package for researchers. On NIST's Longley data, which we
  rewrote in people and dollars, version 0.6.0 gets 6 of 6 partial correlations wrong, 3 of them with the wrong
  sign. Version 0.6.1 gets all 6 right. The expected values are derived from NIST's certified ones; NIST does not
  print them. The input is numerically hard, and we chose it after seeing results. It says nothing about how often
  real analyses are affected. The first run downloads about 70 MB.
- **Planted faults**, wrong on purpose: a small statistics pipeline against three of NIST's
  [Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/), whose answers NIST certified, in
  [examples/nist-strd](examples/nist-strd/truth.toml). The rest of this page uses it.

All outputs here are real, from an Apple M4 Pro with macOS 27.3 and Python 3.14.7. A line with only `…` marks
lines left out. Download the planted example's files first, from the repository's folder:

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml
```

## What it does

### Errors out of cases, with an interval

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline planted-variance
```

```
…
  mean, deviation, autocorrelation  1 of 6 wrong (17%), 95% interval 0.42% to 64%
…
Wrong: numacc4.sd: the truth is 0.1, the pipeline gave 0.0
…
```

This fault is **planted**. `planted-variance` computes the standard deviation with the one-pass textbook formula,
which loses its precision when the mean is much larger than the spread. On its own that formula fails loudly here:
a negative variance stops the program. The planted version adds `max(…, 0)`, which
looks sensible and turns the failure into a [quiet 0](examples/nist-strd/pipeline/planted_faults.py).
[Easy tests](examples/nist-strd/test_easy_numbers.py), written by hand to be easy, pass all the same. They say
nothing about the tests a coding agent writes.

The sound version, `--pipeline sound`, gets 0 of 6 wrong. That is weak evidence: the interval still allows an error
rate of up to 46%. One of the six is a weak case: NumAcc4's mean of 10000000.2 may be off by about 10.

### "Not measured", when there are too few cases

A class with fewer cases than the declared minimum, here five, gets no rate. The regression is also held out, so it
is scored only when you ask:

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline sound --held-out
```

```
…
  regression coefficients           0 of 7 wrong (0%), 95% interval 0% to 41%
  regression standard errors        0 of 7 wrong (0%), 95% interval 0% to 41%
  regression fit                    not measured: 2 cases, the minimum is 5
…
```

### A report goes stale

A report is bound to the files and versions it was measured on. After an edit to one step,
`uv run outside-truth check sound.held-out.report.json` exits with status 1:

```
stale: this report does not hold for what is here now
  files pipeline/tidy.py: changed
```

### A step cut short

`break` runs the pipeline whole, then cuts each step's output but the last to its first half, as a full disk might,
and lets the later steps go on. `planted-no-end-check` is **wrong on purpose** too: its second step does not check
that the table is whole.

```bash
uv run outside-truth break examples/nist-strd/truth.toml --pipeline planted-no-end-check
```

```
Pipeline:  planted-no-end-check, each step's output but the last cut to half in turn

  tidy (57959 of 115947 bytes kept): NOT REPORTED
      exit status 0 and a full result; 3 of 22 answers changed
  summarise: not cut, because no step reads its output afterwards
```

The sound version is "reported as a failure". Only a later step that exits with a nonzero status earns that; the
tool shows its message, and does not know why it failed. If nothing could be cut, there is no verdict.

## Your own pipeline

Start from the commented [examples/nist-strd/truth.toml](examples/nist-strd/truth.toml). You need:

1. the truth's files, each with its URL and sha256;
2. a small reader that splits them into expected answers (a JSON object, case name to value) and bare inputs;
3. the pipeline as a list of steps, each a command and the file it writes under `{work}/`, a new folder for each
   run. No two steps may write the same file. The last one writes `{results}`, a JSON object with an answer per case;
4. under `[bind]`, whatever else the result depends on: imported files, scripts named inside `sh -c "…"` or
   `--option=file`, and the versions of libraries and programs. Only a word of a command that is exactly the
   relative path of a file in the declaration's folder is bound by itself. `measure` prints what is bound.

**Treat a declaration like a Makefile.** `measure` and `break` run the commands it names, and `check` runs its
version commands. Read one you did not write before you use it. `fetch` runs none of them, writes only inside the
declaration's folder, and never replaces a file. File names must be plain: ASCII letters, digits, spaces and
`_ . - +`, with no dot in front.

Exit status: 0, nothing wrong was found; 1, an error, a stale report or an unreported cut was found; 2, the tool could
not tell, for example because the pipeline failed or no class was measured.

A [draft skill](skills/outside-truth/SKILL.md) steers a coding agent to look for an outside truth before it writes
tests. Its core needs no tool; [a second part](skills/outside-truth/references/with-the-tool.md) is for this one. It has not been evaluated.

## Related tools

For DNA variants use [hap.py](https://github.com/Illumina/hap.py), and for proteomics see
[ProteoBench](https://github.com/Proteobench/ProteoBench): they know their fields.
[SciUnit](https://github.com/scidash/sciunit) tests scientific models against data.
[cosmic-ray](https://github.com/sixty-north/cosmic-ray) and [mutmut](https://github.com/boxed/mutmut)
check whether your tests notice damaged code.
[vaibify](https://github.com/RoryBarnes/vaibify/blob/main/docs/testing.md) and
[Omnibenchmark](https://docs.omnibenchmark.org/latest/howto/) notice when a passed check has gone out of
date. Outside Truth joins small versions of these ideas around one declared truth. It replaces none of them.

## What does not work yet

- **Small examples only.** Nothing but the ones in `examples/` has been connected, and nobody but its author
  has used the tool.
- **The reader is trusted.** If your code misreads the certified answers, the measurement is wrong. Check a few by
  eye.
- **Nothing is enforced.** A pipeline or an agent with access to the folder can read the truth's files, the held-out
  part included.
- **The interval assumes too much.** It treats cases as independent draws. But seven coefficients of the planted
  example come from one dataset, its three datasets are not a random sample, some of the colour pairs are nearly the
  same, and the partial correlations of one dataset come from one matrix.
- **"Current" covers only what is bound.** An unlisted import or library can change without the report going stale.
- **A report is bound to its platform**, so one made on a Mac reads "stale" on Linux.
- **`break` only cuts a finished output in half.** It does not kill a step, or delete or corrupt an output. An output
  that no later step reads, such as a log, comes out as "NOT REPORTED".
- **Comparison is simple**: numbers within a tolerance, or exact equality. No sets, sequences, matching of events, or
  "no call" answers. A missing answer counts as wrong, and a truth with a null value is refused.
- **No timeout.** A step that hangs, hangs the run.
- **Tested on macOS (Apple silicon) and on Ubuntu 24.04 (x86_64, under WSL2), with Python 3.11 and 3.14:** the tool
  and the planted example. The two examples on real bugs have run on macOS only so far. Windows has not been tried.

## Development

[CONTRIBUTING.md](CONTRIBUTING.md) has the test commands, and says what helps most.

## Data and licence

The reference files are downloaded, checked against a pinned sha256, and not copied into this repository. NIST's
belong to a Standard Reference Database (SRD 140, [doi:10.18434/T43G6C](https://doi.org/10.18434/T43G6C)), for which
NIST's [terms](https://www.nist.gov/open/license) allow copyright. The colour pairs come "as is", with no licence
stated, from [their authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/). Neither NIST, nor
those authors, nor the maintainers of blessed and pingouin endorse this tool.

The code and the skill are under the [MIT licence](LICENSE). The [audit](docs/audit.md) and the
[draft design](docs/experiment-design.md) are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
