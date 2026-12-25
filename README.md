# Outside Truth

**An early prototype (0.0.1).** The declaration format will change.

When the same person or coding agent writes both a pipeline and its tests, passing tests show that
the two agree. They do not show that the result is right. Many fields have something better:
certified datasets, reference samples and spike-ins whose answers other people established.

This tool checks a pipeline against such a truth. It

- **measures** errors out of cases for each class of result, with an interval;
- **says "not measured"** when a class has too few cases, instead of giving a rate;
- **binds** the report to the versions and hashes it was measured on, and says "stale" when they change;
- **breaks** a step on purpose, by cutting its output short, and shows whether a later step reported a failure.

It needs Python 3.11 or newer and [uv](https://docs.astral.sh/uv/). The tool has no runtime
dependencies.

## Try it

The example runs a small statistics pipeline against three of NIST's
[Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/), whose answers NIST certified.
Every output below was produced by the command above it, on an Apple M4 Pro with macOS 27.3 and Python 3.14.7.
The commands take less than five seconds in total there, once the environment is installed.

```bash
uv sync
```

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml
```

```
PiDigits.dat: downloaded, sha256 as declared
NumAcc4.dat: downloaded, sha256 as declared
Longley.dat: downloaded, sha256 as declared
```

### A sound pipeline

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline sound
```

```
Truth:     NIST Statistical Reference Datasets (StRD), version SRD 140, data last updated 2003
           established by NIST's Statistical Engineering Division and Mathematical and Computational Sciences Division
Pipeline:  sound
Part:      open

  mean, deviation, autocorrelation  0 of 6 wrong (0%), 95% interval 0% to 46%
  regression coefficients           not measured: 0 cases in this part and 7 in the other, the minimum is 5
  regression standard errors        not measured: 0 cases in this part and 7 in the other, the minimum is 5
  regression fit                    not measured: 0 cases in this part and 2 in the other, the minimum is 5

16 held-out cases were not scored in this run.
Held out because: The regression is not to be tuned on the one dataset that can judge it.
Bound files: data/Longley.dat, data/NumAcc4.dat, data/PiDigits.dat, pipeline/planted_faults.py, pipeline/statistics_sound.py, pipeline/summarise.py, pipeline/tidy.py, read_strd.py, truth.toml
Bound tools: python
The intervals treat the cases as independent draws. This truth does not cover:
  - missing values, weights, or input that is not a clean column of numbers
  - any dataset but these three: NIST itself says that passing its datasets does not imply the same for yours
  - NIST's analysis of variance table for Longley, which this example does not read

Report: sound.report.json
```

Six right answers out of six are weak evidence: the interval still allows an error rate of up to 46%.
One of the six, NumAcc4's mean, is a weak case besides: with a relative tolerance of 1e-6, a mean of
10000000.2 may be off by about 10.
The regression is held out, so nothing is said about it until you ask for that part:

```bash
uv run outside-truth measure examples/nist-strd/truth.toml --pipeline sound --held-out
```

```
Truth:     NIST Statistical Reference Datasets (StRD), version SRD 140, data last updated 2003
           established by NIST's Statistical Engineering Division and Mathematical and Computational Sciences Division
Pipeline:  sound
Part:      held-out

  mean, deviation, autocorrelation  not measured: 0 cases in this part and 6 in the other, the minimum is 5
  regression coefficients           0 of 7 wrong (0%), 95% interval 0% to 41%
  regression standard errors        0 of 7 wrong (0%), 95% interval 0% to 41%
  regression fit                    not measured: 2 cases, the minimum is 5

6 open cases were not scored in this run.
Held out because: The regression is not to be tuned on the one dataset that can judge it.
Bound files: data/Longley.dat, data/NumAcc4.dat, data/PiDigits.dat, pipeline/planted_faults.py, pipeline/statistics_sound.py, pipeline/summarise.py, pipeline/tidy.py, read_strd.py, truth.toml
Bound tools: python
The intervals treat the cases as independent draws. This truth does not cover:
  - missing values, weights, or input that is not a clean column of numbers
  - any dataset but these three: NIST itself says that passing its datasets does not imply the same for yours
  - NIST's analysis of variance table for Longley, which this example does not read

Report: sound.held-out.report.json
```

"Regression fit" has two cases, under the declared minimum of five, so it gets no rate.

### A planted fault that easy tests miss

`planted-variance` is **wrong on purpose**. It computes the standard deviation with the one-pass
textbook formula, which loses its precision when the mean is much larger than the spread.
[Tests on easy numbers](examples/nist-strd/test_easy_numbers.py) pass for the sound version and for
this one. NIST's NumAcc4 does not:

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
- The easy tests were written by hand to be easy. They say nothing about the tests a coding agent
  writes. Whether this method catches more than those is an open question, not a result.

### A report goes stale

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

### A step cut short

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

**Treat a declaration like a Makefile.** `measure` and `break` run the commands it names, and `check`
runs its version commands under `[bind.tools]`. Read one you did not write before you use it. `fetch`
runs none of them and never replaces a file that is there. It writes only inside the declaration's
folder, where every folder and file name on the way must be plain: ASCII letters, digits, `_`, `.`, `-`,
`+` and spaces, starting with a letter, a digit or `_`, and not ending in a dot or a space. The truth's
files must have such names for every command, not only for `fetch`.

Exit status: 0, nothing wrong was found; 1, an error, a stale report or a cut that no step reported was
found; 2, the tool could not tell, which includes a pipeline that failed and a run that measured no class.

[skills/outside-truth/SKILL.md](skills/outside-truth/SKILL.md) is a draft skill that steers a coding
agent to look for an outside truth before it writes tests. It has not been evaluated.

## What does not work yet

- **One example.** Nothing but this small one has been connected, and nobody but its author has used
  the tool.
- **The reader is trusted.** The code that takes the certified answers out of the truth's files is
  yours. If it misreads them, the measurement is wrong. Check a few answers by eye.
- **Nothing is enforced.** The held-out part is left out of the default run, and its report names no
  case. A pipeline or an agent with access to the folder can still read the truth's files.
- **The interval assumes too much.** It treats cases as independent draws. Here seven
  coefficients come from one dataset, and the datasets are not a random sample: of the three, NIST marks
  PiDigits as lower difficulty, and NumAcc4 and Longley as higher.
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
- **Tested on macOS only.** There is no continuous integration yet, and Windows has not been tried.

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

Four tests of the example need NIST's files, and are skipped with that reason until `fetch` has run.

## NIST's data

The files are downloaded from NIST and checked against a pinned sha256. They are not copied into this
repository: they belong to a NIST Standard Reference Database (SRD 140,
[doi:10.18434/T43G6C](https://doi.org/10.18434/T43G6C)), and NIST's
[terms](https://www.nist.gov/open/license) allow for copyright in such databases, unlike in most of
its other data. NIST does not endorse this tool.

## Licence

MIT, for the code and the skill. See [LICENSE](LICENSE).
