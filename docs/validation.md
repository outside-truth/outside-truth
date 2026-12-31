# Who checks the checker?

A tool that reports errors can be wrong itself. This page describes who made it, what its tests cover and where
those tests have limits.

## Who decided, and who checked

- **The author** proposed the idea, set up the environment and chose the name and examples. He decides what to publish.
- **Coding agents** wrote the prototype code, tests, examples, project documentation and workflow files under his direction.
- **Automated checks** run the tests and the examples listed in the [workflow](../.github/workflows/checks.yml).
- **Other agents reviewed** the work. The reviews of the tool found 12 blocking defects: ten in its code, one false
  sentence in the README and one wrong rule in the draft skill. All are fixed; smaller findings remain open. The examples
  and project documentation were reviewed the same way. The agents that wrote and first reviewed the code came from
  the same model family, so they may miss the same things. A security scan by agents found one more hole in `fetch`. A
  declaration could plant a git repository. It was fixed on 26 December 2026.
- **Two outside users** reported running the colour example on Linux.

## The last run

See the [current workflow runs](https://github.com/outside-truth/outside-truth/actions/workflows/checks.yml)
for the latest results. On [31 December 2026](https://github.com/outside-truth/outside-truth/actions/runs/52897882143)
all four jobs passed at commit `85168d6`. Both Ubuntu 24.04 and macOS 26 ran with Python 3.11 and 3.14.
Each job ran five examples and 265 selected tests, with none skipped. This completed the check of the same
commit after the macOS job with Python 3.14 received no runner on 30 December.

The main workflow excludes two lens tests by name because they need several hundred megabytes of packages.
The [optics workflow](../.github/workflows/optics.yml) runs them separately on Ubuntu. They passed there on
25 December 2026 at commit `84e4dcc`. On macOS, agents ran both Optiland releases outside that workflow.

## The tool

Most tests use [the toy](../tests/toy.py), an invented project that doubles eight numbers, so every right answer is known.
We also damaged the code on purpose, one line at a time, to see which tests notice.

| Part | The tests rule out | Limits of these tests |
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

| Reader | Limits of the automated checks |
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
