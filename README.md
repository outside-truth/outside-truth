# Outside Truth: check a pipeline against answers it did not write

Outside Truth measures how often a data or analysis pipeline is wrong, using reference data that
neither its author nor a coding agent wrote. When the same person or agent writes a pipeline and its
tests, passing tests show that the two agree, not that the result is right.

**A real bug in research software.** [Optiland](https://github.com/optiland/optiland) is a Python library for designing
lenses. In August 2026 its maintainer wrote that the project's tests
["only prove that Optiland agrees with *itself*"](https://github.com/optiland/optiland/issues/710), and asked users for
values from commercial programs. Against 21 reported values for three lenses, this tool prints for release
0.6.1, in part:

```
…
colour terms  6 of 6 wrong (100%), 95% interval 54% to 100%
S1 to S5      0 of 15 wrong (0%), 95% interval 0% to 22%
```

**The project's maintainer and users found and [fixed](https://github.com/optiland/optiland/pull/717) this. This tool did not.** Three of the six had the wrong sign, and
Optiland's own tests expected wrong values. Release 0.6.3 gets all 21 right.
[More about this example](examples/lens-aberrations/README.md).

## A small one to run first

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lead-dark.svg">
  <img src="docs/images/lead-light.svg" width="420" alt="blessed 1.52.0 passed its own colour tests. Against published pairs of colours it was wrong on 6 of 6 and 10 of 10, in two kinds of pair. Others found the bug, and it is fixed.">
</picture>

[blessed](https://github.com/jquast/blessed) is a Python library for terminal programs, not research software. It
computed the difference between two colours by a wrong formula, and its own tests passed. Others found the bug
([issue 424](https://github.com/jquast/blessed/issues/424)) and fixed it
([pull request 425](https://github.com/jquast/blessed/pull/425)). Against
[pairs of colours with published differences](https://doi.org/10.1002/col.20070), this tool prints for release 1.52.0, in
part:

```
signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
large colour differences           not measured: 4 cases, the minimum is 5; 4 of them wrong
…
Wrong: pair-01: the truth is 2.0425, the pipeline gave 1.1946403528216414
```

Most pairs were chosen to expose mistakes, so this is not an error rate for ordinary colours. On 1.53.0 the first two rows
read "0 of 6 wrong" and "0 of 10 wrong". Even that is weak evidence: for 0 of 6, the interval still allows an error rate of
up to 46%. [More about this example](examples/ciede2000/README.md).

Run it yourself, with Git, [uv](https://docs.astral.sh/uv/) and a network connection. The tool needs Python 3.11 or newer,
which uv can install. It ends with exit status 1, because it finds the errors:

```bash
git clone https://github.com/outside-truth/outside-truth && cd outside-truth &&
  uv run outside-truth fetch examples/ciede2000/truth.toml &&
  uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0
```

## Where it stands

**Early prototype (0.0.1).** The declaration format will change. Whether the tool catches more than the tests a
coding agent writes is an open question: see the [draft design](docs/experiment-design.md) of an experiment. Others
work on this too: see [a dated audit of 18 published skills](docs/audit.md) and [related tools](#related-tools).

**Who made it.** The author proposed the idea, set up the environment in which the agents work, and decided many of
the forks. Coding agents wrote the code, examples, texts and workflow file, under his direction. Other agents, of the
same model family, reviewed them. The reviews of the tool found 12 blocking defects, ten of them in its code, all
fixed; smaller findings remain open. No independent person has reviewed any of it. [Who checks the
checker?](docs/validation.md) has the details.

## The other examples

- **A bug in a statistics package**, also found by others and already fixed, in
  [examples/partial-correlation](examples/partial-correlation/README.md). On NIST's Longley data, which we rewrote in
  people and dollars, [pingouin](https://pingouin-stats.org) 0.6.0 gets 6 of 6 partial correlations wrong, 3 of them with
  the wrong sign. In the units of NIST's own file it gets 2 of the 6 slightly wrong. Version 0.6.1 gets all 6 right. The
  expected values are derived from NIST's. The input is numerically hard, and we chose it after seeing results.
- **Errors that we reported ourselves**: four packages against NIST's table of unit conversions, in
  [examples/unit-conversions](examples/unit-conversions/README.md). unitpy 0.0.19 fails on 10 of 117 units. A coding agent
  first saw most of these by reading the source beside NIST's table; the tool then counted all ten. Others had reported
  two before. Our [corrections](https://github.com/dylanwal/unitpy/pull/20) have no answer yet.
- **Nothing wrong**: survey data of two states against the US Census Bureau's own table, in
  [examples/census-pums](examples/census-pums/README.md). The public package PyPUMS gives all 64 published standard
  errors. The 64 estimates, which judge our own choice of records, agree too.
- **Planted faults**, wrong on purpose: a small statistics pipeline against three of NIST's
  [Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/), in
  [examples/nist-strd](examples/nist-strd/truth.toml).

The first runs download packages: 30 to 105 MB each for the unit, census and pingouin examples, 230 to 320 MB for the
lenses. All outputs on this page are real, from an Apple M4 Pro with macOS 27.3 and Python 3.14.7. `…` marks lines left
out. [Two full reports](docs/run-records/README.md) are kept.

## What it does

`measure` counts errors out of cases for each class of cases, with a 95% interval. A class with fewer cases than the
declared minimum gets no rate. Cases can be held out: `measure` then scores them only with `--held-out`.

### A report goes stale

A report is bound to the files and versions it was measured on. After an edit to one step,
`uv run outside-truth check blessed-1-52-0.report.json` exits with status 1:

```
stale: this report does not hold for what is here now
  files pipeline/differences.py: changed
```

### A step cut short

`break` runs the pipeline whole, then cuts each step's output but the last in half, and lets the
later steps go on. `planted-no-end-check` is **wrong on purpose**: its second step does not check that the table is whole.

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml &&
  uv run outside-truth break examples/nist-strd/truth.toml --pipeline planted-no-end-check
```

```
…
  tidy (57959 of 115947 bytes kept): NOT REPORTED
      exit status 0 and a full result; 3 of 22 answers changed
  summarise: not cut, because no step reads its output afterwards
```

With `--pipeline sound`, the cut is "reported as a failure": a later step exited with a nonzero status.

### What to do with a result

| Result | What it means | What to do next |
|---|---|---|
| **0 wrong** | No error was seen | Read the interval's upper end: the rate can still be that high |
| **wrong** | An answer is outside the declared tolerance | Look at the named case (a held-out run names none). Suspect the pipeline, then your reader. Do not widen the tolerance |
| **not measured** | Too few cases for a rate. Any errors are still counted | If some are wrong, look at them as above. If none is, call the class unknown, or find more cases |
| **stale** | Something the report is bound to has changed | Measure again before you quote a number |
| **NOT REPORTED** | An output was cut and no later step failed | Make the next step check that its input is whole |

Exit status: 1 for stale, NOT REPORTED or any wrong case, measured class or not; 2 if the tool could not tell, or
measured no class and saw no error; 0 otherwise. **0 does not mean that every class was measured.**

## Your own pipeline

Start from the commented [examples/nist-strd/truth.toml](examples/nist-strd/truth.toml). You need:

1. the truth's files, each with its URL and sha256;
2. a small reader that splits them into expected answers (a JSON object, case name to value) and bare inputs;
3. the pipeline as a list of steps, each a command and the file it writes under `{work}/`, a new folder for each
   run. The last one writes `{results}`, a JSON object with an answer per case;
4. under `[bind]`, whatever else the result depends on, such as imported files and the versions of libraries. Only a
   word of a command that is exactly the relative path of a file in the declaration's folder is bound by itself.
   `measure` prints what is bound.

**Treat a declaration like a Makefile.** `measure`, `break` and `check` run commands that it names, so read one you did
not write before you use it. `fetch` runs none, writes only inside the declaration's folder, and never replaces a file.

A [draft skill](skills/outside-truth/SKILL.md), not evaluated yet, tells a coding agent to look for an outside truth
before it writes tests.

## Related tools

Some of them: [hap.py](https://github.com/Illumina/hap.py) for DNA variants,
[ProteoBench](https://github.com/Proteobench/ProteoBench) for proteomics. [SciUnit](https://github.com/scidash/sciunit) tests
scientific models against data. [cosmic-ray](https://github.com/sixty-north/cosmic-ray) and
[mutmut](https://github.com/boxed/mutmut) check whether tests notice damaged code.
[Omnibenchmark](https://docs.omnibenchmark.org/latest/howto/) notices when a passed check has gone out of date.
Outside Truth replaces none of them.

## What does not work yet

To help, see [CONTRIBUTING.md](CONTRIBUTING.md).

- **Small examples only**, those in `examples/`. Nobody outside the project has used the tool.
- **The reader is trusted.** If it misreads the certified answers, the measurement is wrong. Check a few yourself.
- **Nothing is enforced.** A pipeline or an agent can read the truth's files, the held-out part included.
- **The interval assumes too much.** It treats cases as independent draws. Here many share one dataset, and none is a
  random sample.
- **"Current" covers only what is bound.** An unlisted import or library can change without the report going stale.
  The platform is bound, so a report made on a Mac reads "stale" on Linux.
- **`break` only cuts a finished output in half.** An output that no later step reads, such as a log, comes out as
  "NOT REPORTED".
- **Comparison is simple**: numbers within a tolerance, or exact equality. A missing answer counts as wrong.
- **No timeout.** A step that hangs, hangs the run.
- **Tested on macOS 26 (Apple silicon) and Ubuntu 24.04 (x86_64) only**, on Python 3.11 and 3.14
  ([run of 25 December 2026](https://github.com/outside-truth/outside-truth/actions/runs/51726971986)). All six examples ran on both systems, but Optiland itself ran on GitHub's
  machines on Ubuntu only ([run](https://github.com/outside-truth/outside-truth/actions/runs/51726973734)), and on macOS by hand.

## Data and licence

The reference files are downloaded, checked against a pinned sha256, and not copied into this repository, except for the
lens example. Its 21 values are here: single numbers from a public issue that asked for them. The issue states no licence
for them, and we do not know what the licence of OpticStudio, the program behind them, says about publishing its output.
NIST's datasets belong to [Standard Reference Database 140](https://doi.org/10.18434/T43G6C), for which NIST's
[terms](https://www.nist.gov/open/license) allow copyright. The colour pairs come "as is", with no licence stated, from
[their authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/). None of the sources, and none of the
packages' maintainers, endorse this tool.

The code and the skill are under the [MIT licence](LICENSE). The [audit](docs/audit.md) and the
[draft design](docs/experiment-design.md) are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
