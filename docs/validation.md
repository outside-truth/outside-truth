# Who checks the checker?

A tool that reports errors can be wrong itself. This page says who made it, what its tests rule out, and what is still
unchecked.

## Who decided, and who checked

- **A person** proposed the idea, set up the environment (the harness) in which the agents work, and decided many of the
  forks on the way, among them the aim, the name, the examples and what is published.
- **Coding agents** wrote the code, and also the texts, the examples and the reviews.
- **Machines checked** what the tests and the [workflow](../.github/workflows/checks.yml) run, and nothing else.
- **Other agents reviewed** the work. The reviews of the tool found 12 blocking defects: ten in its code, one false
  sentence in the README and one wrong rule in the draft skill. All are fixed; smaller findings remain open. The examples
  and the texts were reviewed the same way. The agents that wrote and those that reviewed come from the same model
  family, so they may miss the same things. A security scan, also by agents, then found one more hole, in `fetch`: a
  declaration could plant a git repository. It was fixed on 26 December 2026.
- **No person has checked** the code, the tests, or the values that the tests compare with.

## The last run

See the [current workflow runs](https://github.com/outside-truth/outside-truth/actions/workflows/checks.yml)
for the latest results. The runs below predate the move to this repository. Their logs stayed in the original repository.

On 30 December 2026 the run at commit `85168d6` failed overall. GitHub never assigned a runner to the macOS 26
job with Python 3.14, so none of its steps ran. All 265 selected tests and five examples passed in each of the
other three jobs on Ubuntu 24.04 with Python 3.11 and 3.14 and on macOS 26 with Python 3.11.

On 29 December 2026 at commit `46809af`, all four jobs completed. All 264 selected tests passed in each job.

Both runs left out two lens tests by name because they need several hundred megabytes of packages. They passed
in a separate Ubuntu run on 25 December 2026 at commit `84e4dcc`. On macOS, agents have run the two Optiland
releases only outside that workflow.

## The tool

Most tests use [the toy](../tests/toy.py), an invented project that doubles eight numbers, so every right answer is known.
We also damaged the code on purpose, one line at a time, to see which tests notice.

| Part | The tests rule out | Still unchecked |
|---|---|---|
| **Interval** ([tests](../tests/test_interval.py)) | A shifted or one-sided interval, to nine decimals, at the counts tried | We compared it with its definition, not with another program |
| **Comparison** ([tests](../tests/test_scoring.py)) | A missing answer, NaN or text counted as right; a tolerance of another size than declared; an infinite, negative or NaN tolerance | Very large whole numbers are compared as rounded ones |
| **Counts and rates** ([tests](../tests/test_measure.py)) | A wrong rate, interval or printed percentage; a rate for too few cases; an error hidden in such a class; a case in no class or in two | Whether the screen names what the truth does not cover |
| **Held-out part** ([tests](../tests/test_measure.py)) | Held-out cases scored in the open run; the failing ones named | Nothing stops a person or a pipeline from reading the truth's files |
| **Binding** ([tests](../tests/test_check.py)) | "Current" after a change to a bound file, a version, the platform or the tool itself, or after a bound file was added or removed, or after a change to a Python file in the folder that the run imported | Data files, settings, other languages, imports from a zip file, and a library changed under the same version |
| **Declaration** ([tests](../tests/test_measure.py)) | An unknown key, an output outside the run's folder, or two steps with one output accepted | Its refusal of a misspelt `{name}`, a value of the wrong type, an empty list, a malformed sha256, and a last step that does not write `{results}` |
| **Running the steps** ([tests](../tests/test_measure.py)) | A report after a step failed, after a bound file changed during the run, or on a truth file that is not the declared one | The gaps at the end of this page |
| **Comparison of reports** ([tests](../tests/test_compare.py)) | A changed rule that is not named, or is forgotten after a second run; a case said to have become wrong that only one report scored; a file that is no report overwritten | Deleting, editing or renaming the report loses the history |
| **`break`** ([tests](../tests/test_break.py)) | Credit for a failure that only this tool noticed, or that came before the cut; damage to your own files | It knows one kind of damage: the second half is gone. A step that changes its own inputs can spoil the runs after it |
| **`fetch`** ([tests](../tests/test_fetch.py)) | Other bytes than declared; an existing file replaced; a file outside the folder or in `.git`, in the ways we tried; an address that is not https, or a redirect to one | The tests use no real network |
| **Draft skill** ([tests](../tests/test_skill.py)) | A header that is not in the format; a template that does not work when filled in | Whether it helps an agent |

## The readers of the examples

A reader takes the expected answers out of the truth's files. If it is wrong, so is every count. In each example but
the one on units, a pipeline that should be right agrees with all its values, so a misreading would have to match a wrong
pipeline. The tests also compare a few values that a coding agent copied from the files.

| Reader | Still unchecked |
|---|---|
| **NIST, planted faults** ([tests](../examples/nist-strd/test_nist_example.py)) | A misreading smaller than the tolerance, one part in a million: NumAcc4's mean, 10000000.2, may be off by about 10 |
| **Colour pairs** ([tests](../examples/ciede2000/test_ciede2000_example.py)) | The authors' file against the table printed in their paper |
| **Partial correlations** ([tests](../examples/partial-correlation/test_partial_correlation.py)) | Little: a test computes all 21 values a second way, from the data in exact fractions. NIST's file does not name its units, and the answers do not depend on them |
| **Census table** ([tests](../examples/census-pums/test_census_pums.py)) | A misreading that changes a value by half a unit or less, the tolerance |
| **Unit conversions** ([tests](../examples/unit-conversions/test_unit_conversions.py)) | Whether each package was asked for the unit that NIST means. A coding agent wrote the names. A test derives 12 of the factors from definitions, all ten that unitpy fails among them |
| **Lenses** ([tests](../examples/lens-aberrations/test_lens_aberrations.py)) | Whether OpticStudio printed the 21 values: they are what its users reported. A trace of ours gives the same ones, but a coding agent wrote it knowing them |

## A known limit: old code can still run

Python keeps a compiled copy of each imported file. After an edit that keeps the file's length, within the same second, it
can run the old copy. A test that failed on GitHub showed that a step could do so, while the report held the hash of the
new file, and `check` said "current".

Since [commit 9edc4e3](https://github.com/outside-truth/outside-truth/commit/9edc4e365c11fb83c5866d2befb487a6cf5d14d2) every
run, and every version command, starts with an empty folder for compiled files, and two [tests](../tests/test_measure.py)
hold that. Now each step has its own folder too, and a test holds that. Two gaps remain, and no test covers them:

- **Python started with `-E` or `-I`, or through `env -i`,** ignores the setting. The tool then cannot see what was imported
  either.
- **An imported file edited during the run** gives no report, unless the edit keeps its length within the same second.
