# Outside Truth: check a pipeline against answers it did not write

Outside Truth measures how often a data or analysis pipeline is wrong, using reference data that
neither its author nor a coding agent wrote. When the same person or agent writes a pipeline and its
tests, passing tests show that the two agree, not that the result is right.

**A real bug in research software.** [Optiland](https://github.com/optiland/optiland) is a Python library for designing
lenses. In August 2026 its maintainer wrote that the project's tests
["only prove that Optiland agrees with *itself*"](https://github.com/optiland/optiland/issues/710), and asked users for
values from commercial programs. Against 21 such values for three lenses, this tool prints for release
0.6.1, in part:

```
…
colour terms  6 of 6 wrong (100%), 95% interval 54% to 100%
S1 to S5      0 of 15 wrong (0%), 95% interval 0% to 22%
```

**This is not an error rate for lens calculations:** one fault alone makes all six wrong, and the project chose the
lenses. The colour terms say how differently a lens forms its blue and its red image. With a wrong sign, as three of the
six had, a correction goes the wrong way. S1 to S5 describe blur and distortion in one colour.

**The project's maintainer and users found and [fixed](https://github.com/optiland/optiland/pull/717) this. This tool did
not.** Optiland's own tests expected wrong values. Release 0.6.3 gets all 21 right.
[More about this example](examples/lens-aberrations/README.md).

## A small one to run first

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lead-dark.svg">
  <img src="docs/images/lead-light.svg" width="420" alt="blessed 1.52.0 passed its own colour tests. Against published pairs of colours it was wrong on 6 of 6 and 10 of 10, in two kinds of pair. Others found the bug, and it is fixed.">
</picture>

[blessed](https://github.com/jquast/blessed), a Python library for terminal programs, computed the difference between two
colours by a wrong formula, and its own tests passed. Others found the bug
([issue 424](https://github.com/jquast/blessed/issues/424)) and fixed it
([pull request 425](https://github.com/jquast/blessed/pull/425)). Against
[pairs of colours with published differences](https://doi.org/10.1002/col.20070), this tool prints for release 1.52.0, in
part:

```
signed chroma and hue differences  6 of 6 wrong (100%), 95% interval 54% to 100%
hue angle and mean hue             10 of 10 wrong (100%), 95% interval 69% to 100%
large colour differences           4 of 4 wrong; no rate, the minimum is 5 cases
…
Wrong: pair-01: the truth is 2.0425, the pipeline gave 1.1946403528216414
```

Most pairs were chosen to expose mistakes, so this is not an error rate for ordinary colours. On 1.53.0 the first two
rows read "0 of 6 wrong" and "0 of 10 wrong". Even so, for 0 of 6, the interval still allows an error rate of up to 46%.
[More about this example](examples/ciede2000/README.md).

Run it yourself, with Git, [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer, which uv can install. **These
commands install outside-truth from the clone, and from PyPI its build and development tools, blessed and whatever those
need. That code can run with your rights.** If you do not trust it, work in a container or a virtual machine without your
keys.

The first `measure` may take a while, because it installs blessed without showing progress. It saves its full
report as `blessed-1-52-0.report.json` in the folder you run it from; git ignores that file here. It ends with exit
status 1, because it finds the errors:

```bash
git clone https://github.com/outside-truth/outside-truth && cd outside-truth &&
  uv run outside-truth fetch examples/ciede2000/truth.toml &&
  uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0
```

## Where it stands

**Early prototype (0.0.1).** Today you supply the calculation and the reference answers. Outside Truth runs the
calculation and reports where the results differ. The declaration format will change.

**Proposed next step.** We plan to let a maintainer start with a Python pull request. An agent would find the
calculation to check and look for an independent answer. Each finding would include a test to run offline.
We will compare one agent using a reusable skill with a sequence of roles for finding, testing and challenging
possible errors. An ordinary review will show what the skill adds. All three will have the same budget.
We will publish the tool, skill and results whichever approach works best. Our earlier trials compared ways of
asking agents for tests without using this tool.

Read [the trials and the plan](docs/experiment-design.md), [a dated audit of 18 published skills](docs/audit.md)
and [related tools](#related-tools).

A published answer may exist for a function, but not for the case that matters. The tool then says "no rate" where
cases are too few, and names what the truth does not cover.

**Who made it.** The author proposed the idea, set up the environment and chose the examples. He decides what
to publish. Under his direction, coding agents wrote the prototype code, tests, examples, documentation and
workflow files. Other agents from the same model family did the first reviews. They found 12 blocking defects,
ten in the code. All 12 are fixed. Smaller findings remain open.
[Who checks the checker?](docs/validation.md)

## The other examples

- **A bug in a statistics package**, also found by others and already fixed, in
  [examples/partial-correlation](examples/partial-correlation/README.md). On NIST's Longley data, which we rewrote in
  people and dollars, [pingouin](https://pingouin-stats.org) 0.6.0 gets 6 of 6 partial correlations wrong, 3 of them with
  the wrong sign. In the units of NIST's own file it gets 2 of the 6 slightly wrong. Version 0.6.1 gets all 6 right. We
  chose this hard input after seeing results.
- **Errors that we reported ourselves**: four packages against NIST's table of unit conversions, in
  [examples/unit-conversions](examples/unit-conversions/README.md). unitpy 0.0.19 fails on 10 of 117 units. A coding agent
  first saw most of these by reading the source beside the table; the tool then counted all. Two were known
  before. Our [corrections](https://github.com/dylanwal/unitpy/pull/20) had no answer by 29 December 2026.
- **Nothing wrong**: survey data of two states against the US Census Bureau's own table, in
  [examples/census-pums](examples/census-pums/README.md). The public package PyPUMS gives all 64 published standard
  errors. The 64 estimates, which judge our own code, agree too.
- **Quade's post-hoc comparisons** on Conover's seven-store example, against published adjusted p-values, in
  [examples/quade](examples/quade/README.md).
- **Planted faults**, wrong on purpose, against NIST's
  [Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/), in
  [examples/nist-strd](examples/nist-strd/truth.toml).

The first three download 30 to 105 MB of packages each, the lens example 230 to 320 MB. All outputs here are real, from
an Apple M4 Pro with macOS 27.3 and Python 3.14.7. `…` marks lines left out. See [two full
reports](docs/run-records/README.md).

## What it does

`measure` counts errors in each class of cases, with a 95% interval. A class with fewer cases than the declared minimum gets
no rate. Held-out cases are scored only with `--held-out`.

If it finds an earlier report, `measure` says which cases became right or wrong since, and which rules changed. Deleting
the report loses this, so keep one under version control and
[compare with `--against`](skills/outside-truth/references/with-the-tool.md).

### A report goes stale

A report is bound to the files and versions it was measured on. After an edit to one step,
`uv run outside-truth check blessed-1-52-0.report.json` exits with status 1:

```
stale: this report does not hold for what is here now
  files pipeline/differences.py: changed
Declaration: examples/ciede2000/truth.toml
```

### A step cut short

`break` cuts each step's output but the last in half and lets the later steps go on. `planted-no-end-check` is
**wrong on purpose**: its second step does not check for a whole table.

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml &&
  uv run outside-truth break examples/nist-strd/truth.toml --pipeline planted-no-end-check
```

```
…
  tidy (57959 of 115947 bytes kept): NOT REPORTED
      exit status 0 and a full result; 3 of 22 answers changed
…
```

With `--pipeline sound`, the cut is "reported as a failure".

### What to do with a result

| Result | What it means | What to do next |
|---|---|---|
| **0 wrong** | No error was seen | The rate can still be the interval's upper end |
| **wrong** | An answer is outside the declared tolerance | Look at the named case (a held-out run names none). Suspect the pipeline, then your reader, not the tolerance |
| **no rate** | Too few cases. Any errors are still counted | If some are wrong, look at them. If none is, call the class unknown |
| **RULES CHANGED** | The tolerance, a class, the minimum, the held-out part, the truth or its reader has changed | Ask why, before you compare the numbers |
| **stale** | Something the report is bound to has changed | Measure again |
| **NOT REPORTED** | An output was cut and no later step failed | Make the next step check that its input is whole |

Exit status: 1 for stale, NOT REPORTED, any wrong case, or other rules than in the report named with `--against`; 2 if the
tool could not tell, or no class has a rate and no error was seen; else 0. **0 does not mean that every class has a rate.**

## Your own pipeline

Start from [examples/nist-strd/truth.toml](examples/nist-strd/truth.toml). You need:

1. the truth's files, each with its sha256, and a URL if there is one;
2. a small reader that splits them into expected answers (JSON, case name to value) and bare inputs;
3. the pipeline's steps, each a command and the file it writes under `{work}/`, a new folder for each run. The last one
   writes `{results}`, JSON with an answer per case;
4. under `[bind]`, whatever else the result depends on, such as data files and the versions of libraries. A file in the
   declaration's folder is bound by itself if a word of a command is its exact relative path, or if the run imports it as
   a Python file. `measure` prints what is bound.

**Treat a declaration like a Makefile.** `measure`, `break` and `check` run commands that it names, so first read one that
you did not write, or that a stranger's report names. `fetch` runs none, writes only inside the declaration's folder, and
never replaces a file; it does write under the names the declaration gives, so read those too. Look at a report before
you publish it: it holds your commands and the names of the scored cases.

**Measuring a package installs and runs it, with your rights.** For a package or a repository that you do not already
trust, work in a virtual machine or a container without your keys, and take a release that is at least a few days old.

A [draft skill](skills/outside-truth/SKILL.md) tells a coding agent to look for such a truth first.
A [pilot](docs/experiment-design.md#what-the-trials-showed) using nearly the same instructions
without the tool found no clear advantage.

## Related tools

Some of them: [hap.py](https://github.com/Illumina/hap.py) for DNA variants,
[ProteoBench](https://github.com/Proteobench/ProteoBench) for proteomics, and
[SciUnit](https://github.com/scidash/sciunit) for scientific models.
[cosmic-ray](https://github.com/sixty-north/cosmic-ray) and [mutmut](https://github.com/boxed/mutmut) check whether
tests notice damaged code. [Omnibenchmark](https://docs.omnibenchmark.org/latest/howto/) notices outdated checks.
Outside Truth replaces none of them.

## What does not work yet

To help, see [CONTRIBUTING.md](CONTRIBUTING.md).

- **Experience with the examples.** Two outside users reported that the colour example ran as described on Linux.
  We welcome [reports](CONTRIBUTING.md) from people who try the tool on their own pipelines.
- **The reader is trusted.** Check a few of the answers that it reads yourself.
- **Nothing is enforced.** A pipeline or an agent can read the truth's files, the held-out part included.
- **The interval assumes too much**: that cases are independent draws. Here many share a dataset.
- **"Current" covers only what is bound.** A library that no version command names, a data file or a setting can
  change unseen. The tool names such Python libraries. The platform is bound, so a Mac's report reads "stale" on Linux.
- **`break` only cuts a finished output in half.** An output that no later step reads comes out as "NOT REPORTED".
- **Comparison is simple**: numbers within one tolerance, or exact equality.
- **No timeout.**
- **Tested on macOS (Apple silicon) and Ubuntu 24.04 (x86_64) only.** GitHub's machines ran it on Ubuntu and macOS 26 with
  Python 3.11 and 3.14, but Optiland on Ubuntu only; coding agents ran all on macOS 27.3. Four examples run their packages
  on one fixed Python, 3.12 or 3.14. [Details](docs/validation.md#the-last-run).

## Data and licence

The reference files are downloaded and not copied into this repository, except for the lens example. Its 21 values are
single numbers from a public issue that asked for them. The issue states no licence for them, and we do not know what the
licence of OpticStudio, which computed them, says about publishing output.
NIST's datasets belong to [Standard Reference Database 140](https://doi.org/10.18434/T43G6C), for which NIST's
[terms](https://www.nist.gov/open/license) allow copyright. The colour pairs come "as is", with no licence stated, from
[their authors' page](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/). None of
these sources, and no package's maintainer, endorses this tool.

Code and skill: [MIT licence](LICENSE). [Audit](docs/audit.md) and [trials and plan](docs/experiment-design.md):
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
