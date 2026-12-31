# When an agent's test raises an alarm, who is right?

**Trials and proposed study, 31 December 2026** · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

A coding agent can compare a calculation with a published result. When the two differ, the agent may have found
a bug, used the wrong reference or made a mistake in the test. How often can a maintainer tell which happened,
and how much time does it take?

**The trials below compared ways of asking agents for tests.** None used the Outside Truth tool in this repository.
The cases and raw trial results are not included here. The proposed pull request study has not started.

The [draft of 25 December 2026](https://github.com/outside-truth/outside-truth/blob/46809afb9c3928f7ab0595516e4cd13e229ae796/docs/experiment-design.md)
proposed four conditions on 24 to 40 faults, with a screening step. We changed that design. On 30 December
we proposed a follow-up on 200 selected functions. We now plan to start with whole pull requests, so the agent
has to find the calculation that needs a check. The earlier, completed trial on 200 functions is described below.

## How we counted the earlier trials

- A **known error** is a mistake a project later corrected. A test exposes it if it fails twice on the faulty
  version and passes twice on the corrected one.
- A **strict catch** also requires the rest of the delivered test file to pass on the corrected version.
- An **alert** is a test function that fails twice on the original code. Several alerts can have the same cause.
  A test that also fails on the corrected code may expose a different defect.
- For **additional defects**, AI readers judged the evidence. We counted a cause once per case, however many
  tests exposed it. An unresolved alert could reflect a disagreement between readers or a choice the evidence
  did not settle.

We generated tests three times per case. A defect or strict catch counted if it appeared in at least two runs.
Alert counts cover all three runs. We count setup failures separately. Costs are the list-price equivalents
of recorded model calls under subscriptions. They exclude the cost of evaluating the results and running the tests.

## What the trials showed

### A draft skill and a first attempt without the code

On 39 known errors, a small model received one of three sets of instructions. We compared a close version of the
[skill](../skills/outside-truth/SKILL.md) without the part on the tool with ordinary testing advice and with no extra
guidance. The pilot showed no clear advantage for the skill and had little power to detect a modest gain.

Our first design had Claude Haiku 5.5 write tests from published sources without seeing the code.
Further calls checked each source and value. Showing the code worked better on the same 39 cases.

| Instructions | Strict catches out of 39 |
|---|---|
| Haiku 5.5 without the code | 4 |
| Haiku 5.5 with the code | 16 |
| Haiku 5.5 with the code and one extra sentence | 24 |
| Claude Opus 5.6 with the code and the extra sentence | 26 |

The extra sentence asked for a check against a published source and warned about false alarms.

### A second method found more defects at higher cost

Claude Opus 5.6 checked individual parts of the code against published sources and wrote tests. It saw the
failures and revised its tests. Claude Sonnet 5.6 examined the failures and removed alerts it could refute.
If a revision made a failing test pass on the original code, we also considered the original version of that test.
Plain Opus received one request for tests with the same space limits. It got no execution feedback or second review.

We developed this method on the 39 cases. After seeing those results, we changed the main measure from strict
catches to distinct defects. A strict catch can be lost when a test exposes an additional defect. We chose the
new measure before seeing results on two further sets of 38 and 42 cases.

| Measure | Method, 39 | Plain, 39 | Method, 80 | Plain, 80 |
|---|---|---|---|---|
| Known errors exposed | 39 | 37 | 78 | 75 |
| Additional defects credited | 29 | 15 | 31 | 22 |
| Distinct defects, corrected count | 68 of 81 | 52 of 81 | 109 of 114 | 97 of 114 |
| Strict catches | 15 | 21 | 47 | 53 |
| Wrong or unresolved alerts | 53 | 30 | 130 | 120 |
| Share of alerts credited to a defect | 94.4% | 96.2% | 92.7% | 92.5% |
| Cases exposing the known error without wrong or unresolved alerts | 32 | 35 | 63 | 61 |
| Total model cost, USD | 102.55 | 14.17 | 181.97 | 30.63 |
| Model cost per credited defect, USD | 1.51 | 0.27 | 1.67 | 0.32 |

The pool of 81 came from eight approaches on the development cases. The 114 came from the two approaches on
the further cases. Neither pool includes defects all approaches missed. The fractions cannot tell us what share
of all defects a method finds. The second reader checked only some labels on the development cases.

**Correction to the original count.** On the 80 cases the original count credited plain Opus with 96 defects.
It included only the first cause when both readers found several in one test. Counting every shared cause
raised the total to 97. The method had originally led in 11 cases and trailed in two (two-sided sign test,
p = 0.02). With the correction it led in 10 and trailed in two (p = 0.04). We wrote the rule for multiple
causes after seeing labels. The change did not affect the alert counts.

**Limits of this comparison**

- Four of the ten gains concern doubtful corner cases. Taking the first case per project gives seven gains and
  two losses (p = 0.18). Excluding six cases where the method saw the project's paper or documentation gives
  nine gains and two losses (p = 0.065). Those sources did not reveal the error or its fix.
- One AI reader often could not open the cited source. On the 80 cases the two readers judged one alert wrong
  and left 129 unresolved for the method. For plain Opus those counts were 15 and 105.
- The method cost about five times as much per credited defect. By the strict measure it trailed plain Opus,
  47 to 53. On the first 38 cases the extra sentence gave 28 strict catches against 21 for the method.
  We did not run that comparison on the remaining 42.
- All these cases contained a known error. In a separate trial on ordinary code, since dropped, we could compare
  153 of 200 functions. Of the 24 that raised an alert, two AI readers accepted ten as errors, judged 13 to be
  mistakes in the tests and left one disputed.

### A shortlist and a three-way check

On the same 39 development cases we asked Opus to rank possible problems. Sonnet wrote and revised tests for
the first ten leads. We then used the saved test results to compare two ways of reviewing failures. The first
kept or dropped each alert. The second marked it as an error, a question or a mistake in the test.

| On the 39 cases | Plain Opus | First check | New check, errors | New check, errors and questions |
|---|---|---|---|---|
| Known errors exposed | 37 | 38 | 39 | 39 |
| Distinct defects out of 81 | 52 | 58 | 59 | 62 |
| Strict catches | 21 | 18 | 19 | 14 |
| Wrong or unresolved alerts | 38 | 92 | 88 | 120 |
| Estimated items per case per run after grouping | 1.50 | 1.86 | 1.87 | 2.11 |
| Total model cost, USD | 14.17 | 43.12 | 49.33 | 49.33 |

This table uses a fresh reading of both approaches. That is why the plain Opus alert count differs from 30
above. After the readers saw 27 test bodies omitted from the first review sheet, the counts changed from 41 to 38
for plain Opus and from 94 to 92 for the first check. The distinct defect counts did not change.
The $49.33 total uses unrounded step costs. An earlier calculation rounded the subtotal first and gave $49.32.

The new checker marked four setup failures caused by a missing module as proved errors. We counted them
separately from the 88 wrong or unresolved alerts. One test suite failed to load and never reached the checker.

The error list fell short of two targets set in advance, at least 62 defects and at most 53 wrong or unresolved
alerts. Even a perfect filter could have reached only 62 with these tests and labels. Reading both lists left
almost the entire queue, 247 items across 117 case runs against 248 without filtering. These are estimates based
on grouping by cause. We did not measure anyone's time.

Of 110 alerts the readers left open, the new checker marked 83 as proved. The checker could take the project's
own words as proof. The readers required outside evidence. For example, a package promised ones on a table's
diagonal and returned missing values. Both readers left this open because the published method did not specify
the diagonal. A breach of documented behaviour and a contradiction of an external standard need separate labels.

### What changes when the agent has to find the code?

- When Opus saw the relevant functions, its first ten leads named 39 of 39 known errors and 73 of 81 pooled
  defects in at least two runs. Given whole files, it named 33 and 53. The files were themselves chosen using
  the correction. These counts measure mentions. No test was required.
- On 89 more development cases we compared the initial test-writing stage with plain Opus and scored known
  errors only. It exposed 87 against 86, with 21 strict catches against 58. Two of its 267 suites did not run
  properly. This comparison gives no estimate of the false alarm rate.

## What is planned

Can one agent with a reusable set of instructions do as well as a sequence of specialised roles? We will develop
an agent skill that asks the agent to identify the rule a calculation should follow, find supporting evidence and
test for a violation. We will publish the study plan after independent review and freeze the tool, skill, prompts
and model version before drawing the sample or starting the comparison.

1. Draw 20 previously unseen pull requests at random from eligible changes to calculations in Python research
   projects, one per project. Do not screen for known errors. Each review starts with a local checkout, the proposed
   change and a spending limit. The reviewer must find the relevant code and work out how to call it.
2. Run three reviews on each change. The main comparison is between one Claude agent using the skill throughout
   and a sequence of roles that find possible errors, test them and challenge the findings. A third, ordinary
   Claude review without the skill measures what the instructions add. Give all three the same model version,
   project context, tools, evidence rules and access to test results. Count all model calls, retries and execution
   against the same budget per review. Record actual costs.
3. Group repeated findings by cause within each review. The proposed method will show the input, expected and
   observed values, units and reason for the tolerance. It will cite the applicable source and edition or show the
   derivation. It will distinguish external standards, mathematical rules and documented behaviour, and list
   questions and gaps separately. A maintainer can keep one test per accepted finding and rerun it offline
   without a model.
4. Across the 60 reviews, have independent readers check up to 120 reports, one per distinct finding. Use one
   neutral format and hide method names. Readers can find evidence themselves, even if an agent gives no source.
   Judge correctness by the same rules for all three approaches and assess citations separately. Include the top
   finding from each nonempty review. Fill remaining places by random sampling within each method and type of claim.
   Weight each report by the inverse of its selection probability. Have a second reader check half. Keep
   disagreements unresolved.
5. Separately, compare all three approaches on 40 historical errors and 20 past false claims. Have independent
   readers check the reference evidence for the 40 cases. Report missed errors and repeated false claims.
   Report any cases reused from earlier trials separately.

We will compare distinct confirmed findings per change at equal budgets and count false and unresolved claims
separately. We will report uncertainty and include empty reviews and setup failures. In two proposed maintainer
pilots we will test whether a decision takes five minutes or less. We will also record total time including setup
and questions, whether another person can rerun the tests and which ones the project keeps. Neither pilot is
confirmed. Public examples can demonstrate the tool but cannot supply missing maintainer timings.

We will recommend the sequence of roles only if it finds more confirmed defects per change than one agent using
the skill without increasing cost or the combined number of false claims, unresolved reports and questions.
A question counts once. If the single agent using the skill wins, we will recommend the skill. If the results
are inconclusive, ordinary review stays the default. Whatever the outcome, we will publish the tool, the study
results and the exact instructions tested as a reusable agent skill. This comparison replaces the proposed
rule for switching defaults on individual functions.

## What this study cannot show

Twenty changes may leave small differences unresolved. A model may remember an old public fix. Some calculations
have no independent reference, and a passing test only covers its inputs. An empty review cannot certify a change.

## Prior studies

- Agents' tests caught all five planted faults that changed a computed number
  ([arXiv 2612.04471](https://arxiv.org/abs/2612.04471)). One workflow, and the tests followed criteria that a scientist had fixed.
- Tests written after faulty code found 14% of faults, and tests written without seeing it 25%
  ([arXiv 2607.05139](https://arxiv.org/abs/2607.05139)). Programming benchmarks, outside science.
- The best of eight agents turned 64.4% of 149 real scientific-software issues into working tests
  ([SciTestBench](https://scitestbench.github.io/)). It was given the issue text.
- A model's tests found 69% of 29 real bugs, and human tests 17.2%
  ([arXiv 2606.08588](https://arxiv.org/abs/2606.08588)). The model was given the bug's patch.
- Curated skills raised the pass rate from 33.9% to 50.5% on 87 tasks
  ([arXiv 2602.12670](https://arxiv.org/abs/2602.12670)). This trial had no placebo and did not concern tests.
