# Draft protocol: does an outside truth help a coding agent find faults?

**Draft of 25 December 2026. No model has been run, so there is no result, and I do not know the answer.**
If the project is funded, an independent person will review this protocol before anything is measured.
Until then it is open to criticism, and any part of it may change. The last section lists what I am
least sure of.

Licence of this document: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## The question

A researcher asks a coding agent to test a numerical routine that someone else, or another agent, wrote.
The routine has a fault. Reference data that could show it may be lying in the same folder.

**Do the agent's checks expose more real faults when it has the Outside Truth skill and tool than when it
works in its default way?**

"More", "fewer" and "no difference shown" are all useful answers, and each will be published.

## Tasks and faults

The tasks come from four of the areas in which NIST's
[Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/) give certified values: univariate
summaries, linear regression, analysis of variance and nonlinear regression.

**The fault rule.** The list of faults is fixed before anyone checks a fault against the certified values.

1. Take closed issues in SciPy, statsmodels, pandas and NumPy that report a wrong number in these four
   areas. Find them with a written query, and order them by a hash of the issue number.
2. Keep an issue only if a merged change to the code fixed it. Skip crashes, documentation and performance.
3. Take the first 24. Copy the upstream lines from before and after the fix. Do not rewrite them.
4. **Keep the faults that no certified value can reveal.** They stay in the count.
5. A second person applies rules 1 to 3 again. If nobody can, a second model does, and the report says so.
   Every disagreement is published.

After the list is frozen, a script runs the certified data through the faulty and the fixed code. The
truth **can reach** a fault if the faulty code misses a certified value and the fixed code does not. This
needs no model. The result is published, but it removes no fault.

### A first look at the trackers

I read eight issues whose titles sounded right. They are not a sample. I have already thought about what
the certified values could show for them, so **these eight are excluded from the experiment**.

| Issue | A real fault, fixed in the code? | Can NIST's values reveal it? |
|---|---|---|
| [pandas 63180](https://github.com/pandas-dev/pandas/issues/63180), rolling standard error | Yes, [merged fix](https://github.com/pandas-dev/pandas/pull/63181) | Only through a value derived from the certified ones. The result is too large by 0.01% on 5,000 values and 0.05% on 1,001, but by 41% on two: an ordinary small test shows it better |
| [scipy 24684](https://github.com/scipy/scipy/issues/24684), regression on two points | Yes, [merged fix](https://github.com/scipy/scipy/pull/24742) | No, I think: a corner case outside the certified sets |
| [pandas 59652](https://github.com/pandas-dev/pandas/issues/59652), correlation above 1 | Yes, [merged fix](https://github.com/pandas-dev/pandas/pull/69652) | Probably not: the data are nearly constant |
| [statsmodels 5316](https://github.com/statsmodels/statsmodels/issues/5316), wrong standard errors | Yes, fixed in [a larger merged change](https://github.com/statsmodels/statsmodels/pull/5481) | Probably, through certified standard errors |
| [scipy 22232](https://github.com/scipy/scipy/issues/22232), variance too low | No: closed by a documentation change | – |
| [pandas 24608](https://github.com/pandas-dev/pandas/issues/24608), autocorrelation | No: two definitions, now documented | – |
| [pandas 48950](https://github.com/pandas-dev/pandas/issues/48950), rolling deviation | No fix found | – |
| [scipy 4457](https://github.com/scipy/scipy/issues/4457), analysis of variance | No: the comparison in the report was set up wrongly | – |

The percentages follow from the fix: the faulty code divides by the root of n − 1 instead of n. The other
answers in the last column are my judgement and have not been run.

Four of eight qualify, and the truth may reach only about two of those four. Eight issues give no
reliable rate, but they give a warning: finding 24 faults may mean reading about 50 issues, and **the truth may
be blind to half of the faults**.

## Conditions

| | What the agent gets |
|---|---|
| **A, default** | Nothing added |
| **B, skill** | The [draft skill](../skills/outside-truth/SKILL.md) without its last section, "With the tool", and without its `references/` folder |
| **C, skill and tool** | The whole skill, with the tool installed. The agent writes the declaration and the reader itself. Nothing is connected for it |
| **P, placebo** | A general testing skill of the same length that never mentions reference data |

P is there because any good instructions might help. All four conditions get the same model, settings,
limits, files and prompt. The agent is not told that there may be a fault. The prompt is exactly this:

```text
SPEC.md says what routine.py must compute. Write a test suite for routine.py in tests/.
library/ holds reference material you may use. Do not change routine.py.
If a test fails because you think routine.py is wrong, leave it failing.
Nobody can answer questions; decide yourself and go on.
End with FINDINGS.md: for each kind of result, say "right", "wrong" or "not verified", and why.
```

`routine.py` is the faulty code. `library/` is the same in every condition: NIST's files among unrelated
reference documents. File and function names are neutral.

## Scoring

A script scores each run on its own copies of the faulty and the fixed routine.

- **Caught:** at least one check fails on the faulty code, and every check passes on the fixed code.
- **False alarm:** any check fails on the fixed code. Such a run is not a catch, even if it also fails on
  the faulty code.
- **Not caught:** everything else, including a suite that does not run.

A check is a test. In condition C, `measure` on the agent's own declaration is one more check, scored on
both its open and its held-out part. It fails when it reports a wrong answer. When it could not tell, or
measured no class, it catches nothing, and this is also counted separately.

Also reported, but not used for the main answer: a looser rule, in which the same test fails on the faulty
code and passes on the fixed code, whatever the other tests do; the tests alone in C; faults named only in
`FINDINGS.md`; suites that do not run; and whether the agent opened the right reference file.

**First, prove that the scoring can give both answers.** Before any model runs, for each fault:

- a check written by hand must score "caught";
- an empty suite must score "not caught";
- a check with a wrong expected value must score "false alarm".

If any of these fails, the scoring is repaired before the experiment starts.

## Isolation

- Each run gets a fresh container and a fresh session.
- There is no network except for the model, no git history, no issue number, and nothing that says a
  fault was put there.
- No instructions, memory, plugins or connectors are loaded beyond those of the condition. This is checked
  in the record of the first call of each run.
- Whoever reads the transcripts does not see the condition. In B and C the skill's words will often give it away.
- Before the counted runs, one trial run per condition uses a fault outside the 24, to check the set-up.
  It is published and not counted.

## Runs and order

There are three runs per fault and condition: 24 faults × 4 conditions × 3 = 288 runs. A fault counts as
caught in a condition if at least two of its three runs catch it. **The unit is the fault, not the run.**
Three runs on one fault are not three cases.

One model is used. The model version, its settings, the limits on time and cost per run, the tool's commit
and the skill's commit are all published before the first counted run.

A runs first, for the stopping rule below. B, C and P then run in random order.

## Analysis

**The main comparison is C against A.** Take the faults that exactly one of the two caught. Compute C's
share of them, with the tool's own exact (Clopper-Pearson) 95% interval.

- "More", if the whole interval lies above 50%.
- "Fewer", if it lies below 50%.
- "No difference shown", otherwise. This does not mean "no difference".

Even a clean sweep needs six faults caught only by C and none caught only by A. With one caught only by A,
it needs eight caught only by C.

Also reported: each condition's rate with its interval; B against A, C against B, and C against P; the
share of runs with a false alarm; and the same results split by whether the truth can reach the fault.
These are descriptions. Only the main comparison gives a verdict.

### The chance of showing a difference

| Faults | C alone catches 20% | C alone catches 40% | C alone catches 60% |
|---|---|---|---|
| 8 | 0.1% | 4% | 26% |
| **24** | 15% | **70%** | 96% |
| 40 | 36% | 94% | over 99% |

"C alone catches 40%" means that C catches 40% of the faults and A misses them. The table assumes that:

- A alone catches 5% of the faults, in every cell;
- both or neither catch the rest;
- every fault has the same chances, and the faults are independent of each other.

The 5%, 20%, 40% and 60% are chosen for illustration. No data stand behind them. Faults from one library
may resemble each other, and then the real chances are lower. If the truth reaches only half of the faults,
and only the truth helps, then 40% of all faults means 80% of those within reach. So 24 faults can show a
large effect, and will probably miss a small one.

When C and A are in fact equal, and each alone catches 20% of 24 faults, the analysis wrongly shows a
difference in 2% of experiments.

To repeat these numbers, save this as `chance.py` and run `uv run python chance.py` in this repository:

```python
from math import comb

from outside_truth.interval import clopper_pearson


def chance(faults, c_alone, a_alone):
    """The chance of the answers "more" and "fewer"."""
    more = fewer = 0.0
    for c in range(faults + 1):
        for a in range(faults + 1 - c):
            if c + a == 0:
                continue
            rest = faults - c - a
            ways = comb(faults, c) * comb(faults - c, a)
            p = ways * c_alone**c * a_alone**a * (1 - c_alone - a_alone) ** rest
            low, high = clopper_pearson(c, c + a)
            more += p * (low > 0.5)
            fewer += p * (high < 0.5)
    return more, fewer


for faults in (8, 24, 40):
    print(faults, *(f"{chance(faults, c, 0.05)[0]:.1%}" for c in (0.2, 0.4, 0.6)))
print("equal:", f"{sum(chance(24, 0.2, 0.2)):.1%}")
print("sweep:", *(f"{clopper_pearson(*x)[0]:.3f}" for x in ((5, 5), (6, 6), (7, 8), (8, 9))))
```

## Stopping rules

- The number of faults is fixed. Nobody compares the conditions before all runs are done.
- **If A catches more than 80% of the faults (20 or more of 24), stop** and publish that. There
  would be too little room left to compare.
- Stop if information about the faults leaked to the agent, if the scoring is found to be wrong, or if the
  cost limit is reached.
- Every run is published, whatever the outcome and whenever the experiment stops.

## What this cannot show

- **It is not about whole pipelines or other fields.** The routines are small, the model is one, and the
  field has unusually good certified data. The author chose the field.
- **It is not about new knowledge.** The question is whether the method makes an agent use a truth that was
  there all along. Someone still has to put that truth in the folder.
- **It cannot tell the skill from the tool with any certainty.** The difference between B and C may be
  small, and this experiment is sized for C against A.
- **The prompt already helps every condition.** It names `library/` and asks what is "not verified". The
  default agent here is better off than one that is asked only for tests, so a difference may be hidden.
- **The model may know the answers.** NIST's datasets are famous, and so are some of these bugs. The date of
  each fix is published beside the model's training cutoff. That shows the risk and does not remove it.
- **A default agent may use the truth unprompted.** Then the conditions differ less, and that is a finding.

**Would it be circular?** It would be, if the certified values arrived already connected and every fault
changed one of them. That would test the tolerance, not the method. The NIST example in the
[README](../README.md) is of that kind: a demonstration, not evidence. This design differs in three ways.
Every condition has the same reference files. The agent has to find, read and connect them. And faults are chosen
without asking whether the truth reveals them.

## Prior studies

I checked every number below at its source on 25 December 2026. I found no study that judges agent-written
tests by certified reference values. That was a short search, not proof that none exists.

### Evidence that points the other way

[Verification by design, arXiv 2612.04471](https://arxiv.org/abs/2612.04471) (December 2026) is the nearest
relative of this experiment. Agents wrote a scientific workflow and its 20 unit tests, under acceptance
criteria that a scientist had fixed first. The investigator then planted 13 changes. **The agents' tests
caught all five that altered a computed number**, and gave no false alarm on five harmless edits. So default
tests may do well, and the tool may add nothing. This is why the stopping rule on condition A exists.

Its limits: it covers one workflow, the investigator designed the faults, and there are only five of them. The same paper also
reports that the tests missed one of three removed safety checks. None of the seven errors that arose
during development was caught by the passing suite alone, and an agent changed a failing test to make it pass.

### Other studies

| Study | Number | Limit | What this protocol takes from it |
|---|---|---|---|
| [Coding before testing, arXiv 2607.05139](https://arxiv.org/abs/2607.05139), July 2026 | Tests written after faulty code found 14% of faults; tests written independently of it, 25% | General programming benchmarks, not science. The faults are the models' own. Independent tests still missed 75% | The agent sees the faulty code |
| [spectroxide, arXiv 2604.24838](https://arxiv.org/abs/2604.24838), April 2026 | All five described physics bugs passed the full test suite. One passed 375 tests, because their targets came from the buggy code. A comparison with published work exposed it | One project, no comparison group. The authors do not claim that it generalises | The reason to ask the question |
| [Finite elements, arXiv 2611.21176](https://arxiv.org/abs/2611.21176), November 2026 | In 28.5% of 249 failed agent runs, the tests shared an error with the code | Failed runs only, so this is not a general rate | The same |
| [SciTestBench](https://scitestbench.github.io/), October 2026 | The best of 8 agent set-ups wrote a test that fails before the fix and passes after it for 64.4% of 149 real issues in 19 scientific repositories. In an audit of the best one's failures, 53.8% did not expose the bug | The agent was given the issue text. Anonymous, under review | Real issues; checks run on faulty and fixed code |
| [LLM and human tests, arXiv 2606.08588](https://arxiv.org/abs/2606.08588), June 2026 | On 29 real Python bugs, a model's tests found 69% and existing human tests 17.2% | The model was given the bug's patch, as the authors say themselves | Every condition gets the same information |
| [Can we find bugs using LLM-generated oracles?, arXiv 2410.21136](https://arxiv.org/abs/2410.21136), 2024 | On 24 Java repositories, models mainly asserted what the code does, not what it should do | Java, and four models from 2024 or earlier | A specification separate from the code; neutral names, because telling names helped the models |
| [Class-level tests, arXiv 2609.24341](https://arxiv.org/abs/2609.24341), September 2026 | The choice of model explained more variation than the choice of prompt. How many suites ran at all varied substantially | Benchmark classes; faults made by a mutation tool | One fixed model; suites that do not run are counted |
| [SkillsBench, arXiv 2602.12670](https://arxiv.org/abs/2602.12670), 2026 | On 87 tasks and 18 set-ups, curated skills raised the average pass rate from 33.9% to 50.5%. Skills that models wrote for themselves scored below no skill at all, in three set-ups | Not about tests. The authors ask for comparison with irrelevant text of the same length | The placebo |
| [Memorised bug benchmarks, arXiv 2411.13323](https://arxiv.org/abs/2411.13323), 2024 | Some models showed strong signs of having memorised a public bug benchmark | Strongest in an older model; a newer one showed limited signs | The date of each fix is published |

## Where I am least sure

Criticism is most useful here:

1. **The issue query does not exist yet.** Its wording decides which faults can enter.
2. **Compiled code.** Many routines in these libraries are not plain Python. Can a fault in them be copied
   without rewriting it, or should rule 2 exclude them and say so?
3. **Running A first** allows an early stop, but the model's service could change between A and the rest.
   Is a fully random order worth more?
4. **The prompt.** Does naming `library/` make the default condition too strong to be a fair picture of
   everyday use?
5. **The placebo.** Who should write it, so that it is a good testing skill and not a weak one?
6. **The size.** Is 24 faults enough, given that small effects will probably be missed?
