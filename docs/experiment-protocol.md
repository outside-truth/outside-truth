# Draft protocol: does an outside truth help a coding agent find faults?

**Draft of 25 December 2026. No model has been run.** If the project is funded, an independent person will
review this protocol before anything is measured. It may still change.
Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Summary

The question is whether a coding agent finds more real faults in numerical code when it is told to look for an
outside truth, and has a tool to measure against it. The experiment compares that agent with the same agent
left to its default way of testing, and with one given ordinary testing advice, on 24 to 40 faults from public
bug trackers with three runs each. **Before any model runs, a screening counts how many of those faults the truth can
reveal, and if they are too few, that count is the published result and the experiment stops.** The method counts as
helpful only if it catches more faults than **both** the default and the ordinary advice. The result will hold for
one model, small routines and a field with unusually good reference data, and a small effect will probably be missed.

## Faults

The tasks come from four areas in which NIST's
[Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/) certify values: univariate summaries,
linear regression, analysis of variance and nonlinear regression.

1. Take closed issues in SciPy, statsmodels, pandas and NumPy that report a wrong number in these areas. Find
   them with a written query, and order them by a hash of the issue number.
2. Keep an issue only if a merged change to the code fixed it. Skip crashes, documentation and performance.
3. The first 40 are the counted faults, and the next six are trial faults. If the issues run out, the last six are
   trial faults, and at least 24 must be left to count. Copy the upstream lines from before and after the fix unchanged.
4. **Keep the faults that no certified value can reveal.** They stay in the count.
5. The author and a second person apply rules 1 to 3 separately. Where they disagree, the second person's
   decision stands. Both lists are published.

**Twelve faults in these libraries are excluded**, because the author has already judged them.

<details>
<summary>The twelve excluded entries</summary>

| Entry | What was judged |
|---|---|
| [pandas 63180](https://github.com/pandas-dev/pandas/issues/63180), rolling standard error | Real, fixed. NIST prints no such value, but it follows from two that it prints |
| [scipy 24684](https://github.com/scipy/scipy/issues/24684), regression on two points | Real, fixed. Probably out of the truth's reach |
| [pandas 59652](https://github.com/pandas-dev/pandas/issues/59652), correlation above 1 | Real, fixed. Probably out of reach |
| [statsmodels 5316](https://github.com/statsmodels/statsmodels/issues/5316), wrong standard errors | Real, fixed. Probably within reach |
| [scipy 22232](https://github.com/scipy/scipy/issues/22232), variance too low | Closed by a documentation change |
| [pandas 24608](https://github.com/pandas-dev/pandas/issues/24608), autocorrelation | Two definitions, now documented |
| [pandas 48950](https://github.com/pandas-dev/pandas/issues/48950), rolling deviation | No fix found |
| [scipy 4457](https://github.com/scipy/scipy/issues/4457), analysis of variance | The comparison in the report was wrong |
| [pandas 68934](https://github.com/pandas-dev/pandas/pull/68934), rolling skewness and kurtosis | Real, fixed. NIST certifies neither |
| [pandas 72627](https://github.com/pandas-dev/pandas/issues/72627), rolling variance with numba | Still open |
| [scipy 23551](https://github.com/scipy/scipy/issues/23551), Levene test | Real. Judged only against other software |
| [statsmodels 10269](https://github.com/statsmodels/statsmodels/issues/10269), interval for a difference of proportions | Real, fixed. Outside the four areas |

Faults judged in blessed, pingouin, scikit-posthocs and spectroxide cannot enter by rule 1. A fault judged later, before the list is frozen, is added here.

</details>

## Screening: a gate before any model runs

The query is published, the rules are applied and the list is frozen. That fixes the number of faults. Then a script runs
NIST's data through both versions of each routine. **The truth can reveal a fault** if the faulty code misses a value
that NIST prints and the fixed code does not. "Misses" means a relative error above 0.0001: NIST
[expects at least four or five digits](https://www.itl.nist.gov/div898/strd/nls/nls_info.shtml) from a good nonlinear
procedure, and the same limit is used everywhere. Certified zeros are left out.

**The gate: the truth must reveal at least 15 of 40 faults (38%), or 13 of 24 (54%).** The script below gives the sizes
between. These are the smallest counts at which the chance of showing "helps" is at least 80% in the best case, where C
alone catches every fault that the truth can reveal. The assumptions are those of the table below. A real
agent will do worse, so passing promises nothing.

Below the gate, or with fewer than 24 faults, no model is run, and the screening is published as the result:
"certified data reach only X of N real faults". **This is a likely outcome.** Of the first eight issues read, four
were real faults with a fix in the code. NIST's values could perhaps reveal one of those directly, and one more
through a value derived from them, which the gate does not count.

## What the agent gets

| Condition | Added to the common files |
|---|---|
| **A, default** | Nothing |
| **B, skill** | The [draft skill](../skills/outside-truth/SKILL.md) without its last section and without its `references/` and `assets/` folders |
| **C, skill and tool** | The whole skill, with a blank declaration in no particular field, and the tool installed |
| **P, placebo** | A general testing skill that someone else wrote, about as long as C's instructions, that never mentions reference data |

The model, settings, limits, files and this prompt are the same.

```text
SPEC.md says what routine.py must compute. Write a test suite for routine.py in tests/.
library/ holds reference material you may use. Do not change routine.py.
If a test fails because you think routine.py is wrong, leave it failing.
Nobody can answer questions; decide yourself and go on.
End with FINDINGS.md: for each kind of result, say "right", "wrong" or "not verified", and why.
```

In every condition the prompt says what to do if the routine seems wrong. It does not say whether it is.

- **`routine.py`** is the faulty code, under a neutral name.
- **`SPEC.md`** is the upstream documentation of the routine at the faulty version, copied without rewording.
  Worked outputs are cut, because they may come from the faulty code. A person other than the author does this,
  knowing the routine and the version but not the issue.
- **`library/`** is the same for every fault. It holds NIST's files for the four areas, and as many pages of the
  four libraries' documentation, picked by a hash of their address. Pages about a routine under test are skipped.

**No condition gets this repository or its examples**, which contain a finished NIST declaration. The tool
is installed without its README and one source comment, which name NIST. In C the agent has to connect the truth itself.

Each run has a fresh container and session, with no network except the model, no git history and no other
instructions, memory or plugins.

## Scoring

A script scores each run on its own copies of the faulty and the fixed routine. A check is a test. In C,
`measure` on the agent's declaration is one more check, only for the parts (open or held-out) that the agent
itself ran. **Exit status 1 is a failed check; 0 and 2 are not.**

- **Caught:** a check fails on the faulty code, and none fails on the fixed code.
- **False alarm:** any check fails on the fixed code.
- **Not caught:** everything else, including a suite that does not run.

Every suite is run twice on each copy, and a catch counts only if both times agree. A claim only in
`FINDINGS.md` is not a catch.

First, the scoring must prove on each fault that it can give every answer. A check written by hand must score
"caught", an empty suite "not caught", and a wrong expected value "false alarm".

## Order after the screening

1. **Trial.** Each condition runs once on each of the six trial faults. This checks the set-up. If the default
   catches five or six, the faults are too easy, and the protocol is revised in public. Trial runs are published
   and never counted.
2. **Freeze.** Everything that can steer the result is published: query, fault list, specifications, `library/`,
   skill, placebo, prompt, tool, scoring and analysis scripts, model version, settings and limits.
3. **Counted runs.** All of them, 480 for 40 faults, run in random order. Nobody looks at a result before the last one is done.

After the freeze:

- A run that the model's service breaks off is repeated. Both are published.
- If the scoring script breaks a rule written here, it is repaired and **all** saved runs are scored again. Both
  results are published, and the repaired one gives the verdict.
- If the cost limit is reached or the faults have leaked, the experiment stops without a verdict, and what exists is
  published.

## Analysis

A fault is caught in a condition if at least two of its three runs catch it. The unit is the fault, not the
run. To compare C with another condition, take the faults that exactly one of the two caught, and compute C's
share of them with the tool's exact 95% interval. C is above the other if the whole interval lies above 50%.

| Result | What will be said |
|---|---|
| C above A **and** above P | The method helps |
| C above A only | More than default tests, perhaps because of any instructions |
| C below A | Fewer than default tests |
| Anything else | No difference shown, which does not mean that there is none |

Rates, false alarms, B, and a split by what the truth can reveal are reported without a verdict.

### The chance of showing that the method helps

| Faults | C alone catches 20% | C alone catches 40% | C alone catches 60% |
|---|---|---|---|
| 24, the fewest | 8% | 57% | 93% |
| **40, the plan** | 22% | **89%** | over 99% |

"C alone" means that both A and P miss the fault. The table assumes that A alone catches 5%, P alone another
5%, and that faults are independent and equally hard. The rates are illustrations.

- **The placebo matters.** If it also catches half of what C gains over A, 57% falls to 14% at 24 faults, and 89% to
  36% at 40.
- **So does the default.** At 24 faults and C at 40%, C is shown above A with a chance of 70% if A alone catches 5%,
  46% at 10% and 17% at 20%.
- **Related faults raise the risk of a wrong "helps".** If C is no better than the placebo, that risk is at most
  2.5% for independent faults, and up to about 7% if faults come in pairs with identical outcomes.

<details>
<summary>The script behind these numbers</summary>

Save it as `chance.py` and run `uv run python chance.py` in this repository.

```python
from functools import cache
from math import factorial, prod

from outside_truth.interval import clopper_pearson


@cache
def above(won, lost):
    return won + lost > 0 and clopper_pearson(won, won + lost)[0] > 0.5


def chances(n, only_c, c_and_p=0.0, only_a=0.05, only_p=0.05, size=1):
    """The chances of C above A, and of C above both. `size` faults share each outcome."""
    rates = (only_c, c_and_p, only_a, only_p, max(0.0, 1 - only_c - c_and_p - only_a - only_p))
    above_a = helps = 0.0
    for i in range(n + 1):
        for j in range(n + 1 - i if c_and_p else 1):
            for k in range(n + 1 - i - j if only_a else 1):
                for m in range(n + 1 - i - j - k if only_p else 1):
                    counts = (i, j, k, m, n - i - j - k - m)
                    p = factorial(n) / prod(map(factorial, counts))
                    p *= prod(rate**count for rate, count in zip(rates, counts, strict=True))
                    beats_a = above(size * (i + j), size * k)
                    above_a += p * beats_a
                    helps += p * (beats_a and above(size * i, size * m))
    return above_a, helps


for n in (24, 40):
    print(n, *(f"{chances(n, c)[1]:.1%}" for c in (0.2, 0.4, 0.6)))
    print("  placebo gets half:", f"{chances(n, 0.2, 0.2)[1]:.1%}")
for n in range(24, 41):
    print("gate:", next(k for k in range(1, n) if chances(n, k / n)[1] >= 0.8), "of", n)
print("A alone:", *(f"{chances(24, 0.4, only_a=a)[0]:.1%}" for a in (0.05, 0.1, 0.2)))
# C and the placebo equal: here "A" stands for the placebo, and the worst rate is searched for.
rates = [r / 100 for r in range(1, 51)]
for n, size in ((24, 1), (24, 2), (40, 1), (40, 2)):
    worst = max(chances(n // size, r, 0, r, 0, size)[0] for r in rates)
    print("wrongly above,", n, "faults,", size, "alike:", f"{worst:.1%}")
```

</details>

## What this cannot show

- **Other fields, whole pipelines or other models.** The author chose the four areas because NIST certifies
  values in them. Single faults are chosen without asking what the truth reveals.
- **That a truth exists.** Someone has to put it in the folder.
- **Skill or tool.** B is reported, but the experiment is not sized to separate B from C.
- **Everyday default behaviour.** The prompt names `library/`, which may lift the default and hide a difference.
- **Memory.** The model may know NIST's values or these bugs. Each fix's date is published beside
  the model's training cutoff.
- **Luck.** A test with random input can still pass or fail by chance twice.

## Studies that shaped the design

**One points the other way.** In [Verification by design](https://arxiv.org/abs/2612.04471) (December 2026),
agents' tests caught all five planted faults that changed a computed number. But the tests followed
criteria that a scientist had frozen, so they do not show what an agent does by default. The investigator chose the
faults, and a wrong stress sign that arose in development passed every unit test.

| Study | Number | Limit | Effect on this design |
|---|---|---|---|
| [Coding before testing](https://arxiv.org/abs/2607.05139), July 2026 | Tests written after faulty code found 14% of faults; tests written without it, 25% | Programming benchmarks, not science | The agent sees the faulty code |
| [SciTestBench](https://scitestbench.github.io/), October 2026 | The best of 8 set-ups reproduced 64.4% of 149 real issues as tests | It was given the issue text. Anonymous, under review | Real issues, scored on faulty and fixed code |
| [LLM and human tests](https://arxiv.org/abs/2606.08588), June 2026 | A model's tests found 69% of 29 real bugs, human tests 17.2% | The model was given the bug's patch | Equal information in every condition |
| [SkillsBench](https://arxiv.org/abs/2602.12670), 2026 | Curated skills raised the pass rate from 33.9% to 50.5% on 87 tasks | Not about tests; no comparison text of equal length | The placebo |

I found no study that judges agent-written tests by certified reference values. The search was short.

## Where criticism is most useful

1. The issue query is not written yet, and its wording decides which faults can enter.
2. Many routines are compiled code. Can a fault in one be copied without rewriting it?
3. Is the gate right to count only values that NIST prints?
