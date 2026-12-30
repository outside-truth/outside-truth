# When an agent's test raises an alarm, who is right?

**Trials so far and the plan, 30 December 2026.** Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

A coding agent can be asked to test code against a published source instead of against itself. It then finds errors,
and it also raises false alarms. This page says what small trials have shown, and what is planned next. **None of
these trials used the tool in this repository**: they compared ways of asking a model for tests. The trial cases
and raw results are not in this repository yet.

This page replaces a [draft design of 25 December
2026](https://github.com/outside-truth/outside-truth/blob/46809afb9c3928f7ab0595516e4cd13e229ae796/docs/experiment-design.md),
which was not carried out as written. It planned four conditions on 24 to 40 faults, a screening first, and one main
question: does the method catch more faults? The question has changed since, after results had been seen.

## Words used here

- **Known error:** a mistake that a project later corrected, with the faulty and the corrected version.
- **Caught:** in at least two of three runs, a test fails on the faulty code and passes on the corrected code, and no
  test in the same file fails on the corrected code.
- **Alarm:** a test that fails on the code as it is.
- **Real:** judged a real defect by two model readers, not yet by the maintainers. Only the known errors are settled
  by a script. An alarm judged wrong, or left open, is *unreal*.

## What the trials showed

**A pilot of our draft skill did not show a gain.** On 39 known errors, a small model received one
of three sets of instructions: a close version of the [skill](../skills/outside-truth/SKILL.md)
without the section on the tool, ordinary testing advice, or no extra guidance. The pilot found no
clear advantage for the skill and had little power to detect a modest gain.

**Our first design lost.** The small model (Claude Haiku 5.5) wrote tests from published sources without seeing the
code, and further calls checked each source and value. On the same 39 errors, with three runs each:

| Recipe | Errors caught |
|---|---|
| First design, tests written without sight of the code | 4 |
| The same small model, simply shown the code | 16 |
| The same small model, shown the code, one sentence more | 24 |
| A larger model (Claude Opus 5.6), shown the code, the same sentence more | 26 |

The added sentence asks for a check against a published source and warns of false alarms.

**A second method was ahead, narrowly.** We asked Claude Opus 5.6 to check each item in the code
against a published source and write tests. It then reviewed the test results and revised its test
file. A cheaper model, the *sceptic*, throws out alarms where it can show that they are not real. If
the first model changed a test until the code passed, the first form of that test counts. The *plain
prompt* is a simple request for tests to the same model, in a single call: it never saw its tests
run, and its alarms did not pass through the sceptic. The method was developed on the 39 open cases,
so these prove little. The 80 closed cases were not used while it was developed.

| Counted if shown in two of three runs | method, 39 open | plain, 39 open | method, 80 closed | plain, 80 closed |
|---|---|---|---|---|
| Known errors shown | 39 | 37 | 78 | 75 |
| Distinct real defects shown, known ones included | 68 | 52 | 109 | 96 |
| Share of alarms that are real, all runs | 94.4% | 96.2% | 92.7% | 92.5% |
| Cases with the known error shown, no unreal alarm | 32 | 35 | 63 | 61 |
| Known errors caught | 15 | 21 | 47 | 53 |
| List price per real defect, US$ | 1.51 | 0.27 | 1.67 | 0.32 |

The table gives the script's original counts. Before the correction described below, the method
showed more real defects than the plain prompt in 11 closed cases and fewer in 2 (p = 0.02).

**What weakens this result:**

- One of the 11 was an artefact of the labelling: the plain prompt had shown that defect too.
  **After correction, the method showed 109 distinct real defects and the plain prompt 97. The
  method led in 10 cases and trailed in 2 (p = 0.04).**
- That is fragile. Four of the ten wins are doubtful corner cases. The first case of each project alone gives 7 to 2
  (p = 0.18). Without the six cases in which the method saw a project's own paper or documentation, it is 9 to 2
  (p = 0.065); none of these showed the error or its correction.
- The method caught 47 known errors across the 80 closed cases, compared with 53 for the plain
  prompt. At list prices, the method cost about five times as much per real defect as the plain
  prompt. We also tried adding one sentence to the plain prompt on 38 of the 80 cases. That version
  caught 28 known errors, compared with 21 for the method.
- The main question became "how many distinct real defects does each show?" after all results on the 39 open cases had
  been seen, and before any result of the closed cases was read. The rule for tests that show several defects came
  after the labels.
- No person has confirmed the further defects. One of the two model readers often could not open the cited source.
- Every case held a known error. This says little about ordinary code.

**In ordinary code, far fewer alarms may be real.** In a first trial of another recipe, since dropped, 153 of 200
functions could be compared and 24 raised an alarm. Two model readers held 10 of these to be real errors; 13 were
faults of the test, and one stayed contested.

## What is planned

Not started. The rules will be published before the first run, after an independent reviewer has approved them.

- **Ordinary code:** 200 functions from at least 50 projects, at most four from each, where a published answer can be
  expected.
- **Three recipes,** each run three times with the same model: the plain prompt, the same with the added sentence, and
  the second method.
- **People judge.** Outside readers see the promise of the function, the inputs, the two values and the sources, but
  not which recipe raised the alarm. "Cannot tell" is an allowed answer, and counts as unresolved.
- **Known errors:** the recipes also run on these, and on 48 places where an error was once claimed wrongly.

**The rule for a recommendation.** Another recipe replaces the plain prompt only if it

1. shows more true defects, function by function (sign test, 5%);
2. adds fewer than 10 false or unresolved alarms per 100 functions, even at the high end of the 95% interval;
3. misses at most one in ten of the known errors that the plain prompt shows.

If the study cannot tell, we will say so, and the plain prompt stays. All results will be published, whatever the
outcome.

## What it cannot show

- Small differences. With no function against it, a recipe must be ahead in at least six.
- Anything about code that has no published answer.
- Whether a model remembered a public correction. This can flatter every recipe on known errors.

## Prior studies

- **Pointing the other way:** agents' tests caught all five planted faults that changed a computed number
  ([arXiv 2612.04471](https://arxiv.org/abs/2612.04471)). One workflow, and the tests followed criteria that a scientist had fixed.
- Tests written after faulty code found 14% of faults, and tests written without seeing it 25%
  ([arXiv 2607.05139](https://arxiv.org/abs/2607.05139)). Programming benchmarks, not science.
- The best of eight agents turned 64.4% of 149 real scientific-software issues into working tests
  ([SciTestBench](https://scitestbench.github.io/)). It was given the issue text.
- A model's tests found 69% of 29 real bugs, and human tests 17.2%
  ([arXiv 2606.08588](https://arxiv.org/abs/2606.08588)). The model was given the bug's patch.
- Curated skills raised the pass rate from 33.9% to 50.5% on 87 tasks
  ([arXiv 2602.12670](https://arxiv.org/abs/2602.12670)). Not about tests, and with no placebo.
