# Draft protocol: does an outside truth help a coding agent find faults?

**Draft of 25 December 2026. No model has been run.** If the project is funded, an independent person will
review this protocol before anything is measured. Until then any part of it may change.
Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Summary

The question is whether a coding agent finds more real faults in numerical code when it is told to look for an
outside truth, and has a tool to measure against it. The experiment compares that agent with the same agent
left to its default way of testing, and with one given ordinary testing advice. It uses 24 faults from public
bug trackers, four conditions and three runs each, 288 runs in all. The method counts as helpful only if it
catches more faults than **both** the default and the ordinary advice. The result will hold for one
model, small routines and a field with unusually good reference data, and the experiment will probably miss
a small effect.

## Faults

The tasks come from four areas in which NIST's
[Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/) certify values: univariate summaries,
linear regression, analysis of variance and nonlinear regression.

1. Take closed issues in SciPy, statsmodels, pandas and NumPy that report a wrong number in these areas. Find
   them with a written query, and order them by a hash of the issue number.
2. Keep an issue only if a merged change to the code fixed it. Skip crashes, documentation and performance.
3. The first 24 are the counted faults. The next six are trial faults. Copy the upstream lines from before and
   after the fix unchanged.
4. **Keep the faults that no certified value can reveal.** They stay in the count.
5. The author and a second person apply rules 1 to 3 separately. Where they disagree, the second person's
   decision stands. Both lists are published.

**Which faults the truth can reveal** is worked out by a script after the list is frozen. It decides no
verdict. The truth can reveal a fault if the faulty code misses a value that NIST prints and the fixed code does
not. "Misses" means a relative error above 0.0001. NIST
[expects at least four or five digits](https://www.itl.nist.gov/div898/strd/nls/nls_info.shtml) from a good
nonlinear procedure, and one tolerance for all four areas leaves nothing to choose later. Certified values of
exactly zero are left out.

**Faults already judged are excluded**, because the author has thought about what a truth could show for them.
In these four libraries there are twelve. Of the first eight, four were real faults with a fix in the code. The certified
values could perhaps reveal one of those directly, and one more through a value derived from them. So **the truth
may be blind to half of the faults or more**.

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
  four libraries' documentation. A hash of each page's address decides which. Pages about a routine under test
  are skipped.

**No condition gets this repository or its examples**, because they contain a finished NIST declaration. The tool
is installed without its README and one source comment, which name NIST. In C the agent has to connect the truth itself.

Each run has a fresh container and session, with no network except the model, no git history and no other
instructions, memory or plugins. Its first call is checked for this.

## Scoring

A script scores each run on its own copies of the faulty and the fixed routine. A check is a test. In C,
`measure` on the agent's declaration is one more check, only for the parts (open or held-out) that the agent
itself ran. **Exit status 1 is a failed check; 0 and 2 are not.**

- **Caught:** a check fails on the faulty code, and none fails on the fixed code.
- **False alarm:** any check fails on the fixed code. This is never a catch.
- **Not caught:** everything else, including a suite that does not run.

Every suite is run twice on each copy, and a catch counts only if both times agree. A claim made only in
`FINDINGS.md` is reported but is not a catch.

Before any model runs, the scoring must prove for each fault that it can give every answer: a check written by hand must
score "caught", an empty suite "not caught", and a wrong expected value "false alarm".

## Order, and what is fixed in advance

1. **Trial.** Each condition runs once on each of the six trial faults. This checks the set-up and may lead to
   changes. If the default catches five or six, the faults are too easy to show a difference, and the
   protocol is revised in public. Trial runs are published and never counted.
2. **Freeze.** Everything that can steer the result is published: the query, the fault list, the
   specifications, `library/`, the skill, the placebo, the prompt, the tool, the scoring and analysis scripts, the
   model version, its settings and the limits.
3. **Counted runs.** All 288 run in random order. Nobody looks at a result before the last one is done.

After the freeze there are only these exceptions:

- A run that the model's service breaks off is repeated. Both are published.
- If the scoring script breaks a rule written here, it is repaired, **all** saved runs are scored again, and both
  results are published. The repaired one gives the verdict.
- If the cost limit is reached or information about the faults has leaked, the experiment stops. It
  then gives no verdict, and what exists is published.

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
| 8 | 0.1% | 4% | 20% |
| **24** | 8% | **57%** | 93% |
| 40 | 22% | 89% | over 99% |

"C alone" means that both A and P miss the fault. The table assumes that A alone catches 5%, P alone another
5%, and that faults are independent and equally hard. These rates are illustrations, not estimates.

- **The truth sets a ceiling.** If only the truth helps, C alone cannot catch more than the share of faults that the
  truth can reveal. If that is half, 40% of all faults means 80% of those.
- **The placebo matters as much.** If it also catches half of what C gains over A, 57% falls to 14%.
- **So does the default.** For C above A only, with C at 40%, the chance is 70% if A alone catches 5%, 46% at
  10% and 17% at 20%.
- **Related faults raise the risk of a wrong "helps".** If C is no better than the placebo, that risk is at most
  2.5% for independent faults. If the 24 were 12 pairs with identical outcomes, it could reach about 7%.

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


for n in (8, 24, 40):
    print(n, *(f"{chances(n, c)[1]:.1%}" for c in (0.2, 0.4, 0.6)))
print("placebo gets half:", f"{chances(24, 0.2, 0.2)[1]:.1%}")
print("A alone:", *(f"{chances(24, 0.4, only_a=a)[0]:.1%}" for a in (0.05, 0.1, 0.2)))
# C and the placebo equal: here "A" stands for the placebo, and the worst rate is searched for.
rates = [r / 100 for r in range(1, 51)]
for size in (1, 2):
    worst = max(chances(24 // size, r, 0, r, 0, size)[0] for r in rates)
    print("wrongly above,", size, "alike:", f"{worst:.1%}")
```

</details>

## What this cannot show

- **Other fields, whole pipelines or other models.** The author chose the four areas because NIST certifies
  values in them. Faults are chosen without asking what the truth reveals, but the areas were not.
- **That a truth exists.** Someone has to put it in the folder.
- **Skill or tool.** B is reported, but the experiment is not sized to separate B from C.
- **Everyday default behaviour.** The prompt names `library/` and asks what is "not verified". This may
  hide a difference.
- **Memory.** The model may know NIST's values or these bugs. The date of each fix is published beside the
  model's training cutoff.
- **Luck.** A test with random input can still pass or fail by chance twice.

## Studies that shaped the design

**One points the other way.** In [Verification by design](https://arxiv.org/abs/2612.04471) (December 2026),
agents' tests caught all five planted faults that changed a computed number. But the tests followed
criteria that a scientist had frozen, so they do not show what an agent does by default. The investigator chose the
faults, and a wrong stress sign that arose during development passed every unit test.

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
3. The design is strong only against a weak placebo and a truth with wide reach. Are 40 faults worth the cost?
