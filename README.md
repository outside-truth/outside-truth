# Outside Truth: check a pipeline against answers it did not write

Outside Truth measures how often a data or analysis pipeline is wrong, using reference data that
neither its author nor a coding agent wrote. When the same person or agent writes a pipeline and its
tests, passing tests show that the two agree, not that the result is right.

<!-- Lead example: start. Everything up to "end" can be replaced on its own. -->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lead-dark.svg">
  <img src="docs/images/lead-light.svg" width="460" alt="blessed 1.52.0 passed its own colour tests. Against published pairs of colours it is wrong on 6 of 6 and 10 of 10, in the two classes measured.">
</picture>

**A real bug.** [blessed](https://github.com/jquast/blessed), a Python library for terminal programs,
computed the difference between two colours wrongly in release 1.52.0. Its own tests passed. Part of the
output against [pairs of colours with published differences](https://doi.org/10.1002/col.20070):

```
…
signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
large colour differences           not measured: 4 cases, the minimum is 5; 4 of them wrong
…
Wrong: pair-01: the truth is 2.0425, the pipeline gave 1.1946403528216414
…
```

On 1.53.0, the release with the fix, the first two classes read "0 of 6 wrong" and "0 of 10 wrong".
**This tool did not find the bug.** A user [reported it](https://github.com/jquast/blessed/issues/424) and
wrote the fix; the check reports it on the release before. Most of the pairs were chosen to expose mistakes,
so this is not an error rate for ordinary colours. [More about this example](examples/ciede2000/README.md).

Run it yourself, with Git, [uv](https://docs.astral.sh/uv/) and a network connection. It ends with exit
status 1, because it finds the errors:

```bash
git clone https://github.com/outside-truth/outside-truth && cd outside-truth &&
  uv run outside-truth fetch examples/ciede2000/truth.toml &&
  uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0
```

<!-- Lead example: end. -->

**Early prototype (0.0.1).** It has only been tried on small examples, and the declaration format will
change. Whether this catches more than the tests a coding agent writes is an open question, not a result.
What already exists: [a dated audit of 17 published skills](docs/audit.md) and
[related tools](#related-tools).

**Who wrote the code.** Coding agents wrote it under the author's direction. A separate agent session
reviewed the first version and found 12 blocking defects, all fixed before publication. No independent person has
reviewed it yet.

## Try it

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer, which uv can install. The tool has no
runtime dependencies. The examples:

- **A real bug**, shown above: two releases of blessed against 34 published pairs of colours, in
  [examples/ciede2000](examples/ciede2000/README.md). Its first run downloads both releases and their two
  dependencies into uv's cache.
- **Planted faults**, wrong on purpose: a small statistics pipeline against three of NIST's
  [Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/), whose answers NIST certified, in
  [examples/nist-strd](examples/nist-strd/truth.toml). The rest of this page uses this one.
<!-- A third example gets its line here. -->

The outputs on this page come from the commands beside them, on an Apple M4 Pro with macOS 27.3 and
Python 3.14.7. A line with only `…` marks lines left out. The commands take less than TIME seconds in total
there, once everything is downloaded.

Download NIST's files first, from the repository's folder. If they are there already, the command says so:

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml
```

```
PiDigits.dat: downloaded, sha256 as declared
NumAcc4.dat: downloaded, sha256 as declared
Longley.dat: downloaded, sha256 as declared
```

## What each function does

### Measure: errors out of cases, with an interval

This is the second demonstration, and its fault is **planted**: `planted-variance` is wrong on purpose. It
computes the standard deviation with the one-pass textbook formula, which loses its precision when the mean
is much larger than the spread. This is a full report:

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline planted-variance
```

```
Truth:     NIST Statistical Reference Datasets (StRD), version SRD 140, data last updated 2003
           established by NIST's Statistical Engineering Division and Mathematical and Computational Sciences Division
Pipeline:  planted-variance
Part:      open

  mean, deviation, autocorrelation  1 of 6 wrong (17%), 95% interval 0.42% to 64%
  regression coefficients           not measured: 0 cases in this part and 7 in the other, the minimum is 5
  regression standard errors        not measured: 0 cases in this part and 7 in the other, the minimum is 5
  regression fit                    not measured: 0 cases in this part and 2 in the other, the minimum is 5

Wrong: numacc4.sd: the truth is 0.1, the pipeline gave 0.0
16 held-out cases were not scored in this run.
Held out because: The regression is not to be tuned on the one dataset that can judge it.
Bound files: data/Longley.dat, data/NumAcc4.dat, data/PiDigits.dat, pipeline/planted_faults.py, pipeline/statistics_sound.py, pipeline/summarise.py, pipeline/tidy.py, read_strd.py, truth.toml
Bound tools: python
The intervals treat the cases as independent draws. This truth does not cover:
  - missing values, weights, or input that is not a clean column of numbers
  - any dataset but these three: NIST itself says that passing its datasets does not imply the same for yours
  - NIST's analysis of variance table for Longley, which this example does not read

Report: planted-variance.report.json
```

The command exits with status 1. Two things to know about this demonstration:

- The plain formula does not fail quietly on NumAcc4: it gives a negative variance, and the square root
  stops the program. The planted version adds `max(…, 0)`, which looks like a sensible guard and turns
  that loud failure into a standard deviation of 0. See
  [planted_faults.py](examples/nist-strd/pipeline/planted_faults.py).
- [Tests on easy numbers](examples/nist-strd/test_easy_numbers.py) pass for the sound version and for this
  one. They were written by hand to be easy, and say nothing about the tests a coding agent writes.

The sound pipeline gets all six right:

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline sound
```

```
…
  mean, deviation, autocorrelation  0 of 6 wrong (0%), 95% interval 0% to 46%
…
```

Six right answers out of six are weak evidence: the interval still allows an error rate of up to 46%.
One of the six, NumAcc4's mean, is a weak case besides: with a relative tolerance of 1e-6, a mean of
10000000.2 may be off by about 10.

### "Not measured": no rate from too few cases

A class with fewer cases than the declared minimum gets no rate. The regression is also held out, so
nothing is said about it until you ask for that part:

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline sound --held-out
```

```
…
Part:      held-out

  mean, deviation, autocorrelation  not measured: 0 cases in this part and 6 in the other, the minimum is 5
  regression coefficients           0 of 7 wrong (0%), 95% interval 0% to 41%
  regression standard errors        0 of 7 wrong (0%), 95% interval 0% to 41%
  regression fit                    not measured: 2 cases, the minimum is 5
…
```

"Regression fit" has two cases, under the declared minimum of five.

### Check: a report goes stale

A report is bound to the versions and hashes it was measured on.

```bash
uv run outside-truth check sound.report.json
```

```
current: nothing the report is bound to has changed
```

Change any bound file, for example with `echo "# edited" >> examples/nist-strd/pipeline/tidy.py`, and
the same command exits with status 1:

```
stale: this report does not hold for what is here now
  files pipeline/tidy.py: changed
```

### Break: a step cut short

`break` runs the pipeline unbroken first. Then, for each step but the last, it runs the pipeline again,
cuts that step's output to its first half, as a full disk might, and lets the following steps go on.
There are two verdicts:

- **reported as a failure**: a later step exited with a status other than 0. Nothing else earns this
  verdict. The tool does not know why the step failed, so read the message that it shows.
- **NOT REPORTED**: no later step did, whatever came out: a step that wrote no output, results that
  cannot be read, missing answers, or a full result.

If the output was never cut, because a step failed before that, the output was empty, a linked folder
puts it outside the run's work folder or there is only one step, there is no verdict: `break` stops and
exits with status 2. The sound pipeline reports the cut:

```bash
uv run outside-truth break examples/nist-strd/truth.toml --pipeline sound
```

```
Pipeline:  sound, each step's output but the last cut to half in turn

  tidy (57959 of 115947 bytes kept): reported as a failure
      step summarise: exit status 1: the table is cut short: its closing count is missing or wrong
  summarise: not cut, because no step reads its output afterwards
```

`planted-no-end-check` is also **wrong on purpose**: its second step does not check that the table is
whole. After the cut it gives a full set of answers, some of them wrong, and `break` exits with status 1:

```bash
uv run outside-truth break examples/nist-strd/truth.toml --pipeline planted-no-end-check
```

```
Pipeline:  planted-no-end-check, each step's output but the last cut to half in turn

  tidy (57959 of 115947 bytes kept): NOT REPORTED
      exit status 0 and a full result; 3 of 22 answers changed
  summarise: not cut, because no step reads its output afterwards
```

## Your own pipeline

Start from [examples/nist-strd/truth.toml](examples/nist-strd/truth.toml), which is commented. You need:

1. the truth's files, each with its URL and sha256;
2. a small reader that splits them into expected answers (a JSON object, case name to value) and the
   bare inputs;
3. the pipeline as a list of steps, each a command and the file it writes under `{work}/`, a folder that
   is new for each run. The last one writes `{results}`, a JSON object with an answer per case. Two steps
   with the same `output` are refused, so a step that updates a file in place needs a new output name;
4. under `[bind]`, whatever else the result depends on.

A word of a command (the reader's or a step's) that is exactly the path of a file inside the
declaration's folder, written relative to that folder, is bound. Everything else must be listed under
`[bind]`: imported files, the files of a folder that a command names, a file named inside
`sh -c "…"` or `--option=file`, and the versions of libraries and programs. `measure` prints what the
report is bound to.

Two traps. A file name in the wrong case works on a Mac, and stops with exit status 2 on Linux. And what a
version command prints to stderr is bound too, so a command that prints times or notices there makes a
report read "stale".

**Treat a declaration like a Makefile.** `measure` and `break` run the commands it names, and `check`
runs its version commands under `[bind.tools]`. Read one you did not write before you use it. `fetch`
runs none of them and never replaces a file that is there. It writes only inside the declaration's
folder, where every folder and file name on the way must be plain: ASCII letters, digits, `_`, `.`, `-`,
`+` and spaces, starting with a letter, a digit or `_`, and not ending in a dot or a space. The truth's
files must have such names for every command, not only for `fetch`.

Exit status: 0, nothing wrong was found; 1, an error, a stale report or a cut that no step reported was
found; 2, the tool could not tell, which includes a pipeline that failed and a run that measured no class.

### With a coding agent

[skills/outside-truth/SKILL.md](skills/outside-truth/SKILL.md) is a draft skill that steers a coding
agent to look for an outside truth before it writes tests. Its core needs no tool; a second part,
[references/with-the-tool.md](skills/outside-truth/references/with-the-tool.md), is for agents that have
this one. It has not been evaluated.

## Related tools

For DNA variants use [hap.py](https://github.com/Illumina/hap.py), and for proteomics see
[ProteoBench](https://github.com/Proteobench/ProteoBench): they know their fields.
[SciUnit](https://github.com/scidash/sciunit) tests scientific models against data.
[cosmic-ray](https://github.com/sixty-north/cosmic-ray) and [mutmut](https://github.com/boxed/mutmut)
check whether your tests notice damaged code.
[vaibify](https://github.com/RoryBarnes/vaibify/blob/main/docs/testing.md) and
[Omnibenchmark](https://docs.omnibenchmark.org/latest/howto/) notice when a passed check has gone out of
date. Outside Truth joins small versions of these ideas around one declared truth. It replaces none of
them.

Published skills also tell coding agents how to verify scientific code. The [audit](docs/audit.md)
describes 17 of them, as they were on 25 December 2026.

## Questions

**How do I check scientific code that an AI wrote?** Look for answers that neither you nor the agent
produced. Fix the tolerance and the classes of result before the first run, then count the errors. Say
which classes stay unmeasured. This checks only the kinds of case that the truth covers.

**What counts as an outside truth?** An answer that someone else established. The strongest kind is a
certified or measured value: a certified dataset, a reference sample, a spike-in of known amount. Next comes a
published worked example or closed-form solution. Another tool's output is weaker, because two tools can be
wrong together. The pipeline's own output does not count, nor do numbers that you or the agent worked out.

**Does it catch more than an agent's own tests?** Not known. A
[draft protocol](docs/experiment-protocol.md) describes how to find out.

## What does not work yet

- **Small examples only.** Nothing but the ones in `examples/` has been connected, and nobody but its author
  has used the tool.
- **The reader is trusted.** The code that takes the certified answers out of the truth's files is
  yours. If it misreads them, the measurement is wrong. Check a few answers by eye.
- **Nothing is enforced.** The held-out part is left out of the default run, and its report names no
  case. A pipeline or an agent with access to the folder can still read the truth's files.
- **The interval assumes too much.** It treats cases as independent draws. In the NIST example seven
  coefficients come from one dataset, and the datasets are not a random sample: of the three, NIST marks
  PiDigits as lower difficulty, and NumAcc4 and Longley as higher. Some of the colour pairs are nearly the
  same pair.
- **"Current" covers only what is bound.** An imported file or a library that is not listed under
  `[bind]` can change without the report going stale.
- **A report is bound to its platform**, so one made on a Mac reads "stale" on Linux.
- **`break` only cuts a finished output in half.** It does not kill a running step, delete an output, or
  corrupt one. The last step's output is not cut, because no step reads it afterwards. An earlier output
  that no later step reads, such as a log, comes out as "NOT REPORTED".
- **Comparison is simple.** Numbers within a tolerance, or exact equality. No sets, sequences, matching
  of events, or "no call" answers: a missing answer counts as wrong, and a truth with a null value
  is refused.
- **No timeout.** A step that hangs, hangs the run.
- **Tested on macOS (Apple silicon) and on Ubuntu 24.04 (x86_64, under WSL2), with Python 3.11 and 3.14.**
  Windows has not been tried.

## Development

```bash
uv run pytest
```

```bash
uv run ruff check
```

```bash
uv run ruff format --check
```

Tests that need an example's downloaded files or packages are skipped, with that reason, until its `fetch` and
`measure` have run. [docs/check_readme.py](docs/check_readme.py) runs the commands on this page and compares
their output with what is quoted, and [docs/images/make_picture.py](docs/images/make_picture.py) draws the
picture from a real run. [CONTRIBUTING.md](CONTRIBUTING.md) says what helps most.

## Data and licence

The examples' reference files are downloaded, checked against a pinned sha256, and not copied into this
repository.

**NIST's files** belong to a NIST Standard Reference Database (SRD 140,
[doi:10.18434/T43G6C](https://doi.org/10.18434/T43G6C)), and NIST's
[terms](https://www.nist.gov/open/license) allow for copyright in such databases, unlike in most of
its other data. NIST does not endorse this tool.

**The colour pairs** come from [their authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/),
which provides them "as is" and states no licence for them. Neither the authors nor the maintainers of blessed
endorse this tool.

**Licences.** The code and the skill are under the MIT licence: see [LICENSE](LICENSE). The
[audit](docs/audit.md) and the [draft protocol](docs/experiment-protocol.md) are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
