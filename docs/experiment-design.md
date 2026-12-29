# Does an outside truth help a coding agent find faults?

**A draft design of 25 December 2026, open for criticism.** Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

An *outside truth* is an answer that neither the agent nor the author of the code produced, such as a value certified
by a standards institute; the question is whether a coding agent finds more real faults in numerical code when it is
told to look for one and has a tool to measure against it. The experiment compares that agent with the same agent left
to its default way of testing, and with one given ordinary testing advice. It is planned for 40 faults from public bug
trackers, and for no fewer than 24, with three runs of each fault in each condition; a screening comes first, and may end
the experiment before any model runs. "The method helps" will be said only
if it catches more faults than **both** the default and the ordinary advice. No model has been run for this experiment, so it has no result.

## What is fixed

**Four conditions**, with the same model, prompt, files and limits:

- **Default:** nothing added.
- **Skill:** the part of the [draft skill](../skills/outside-truth/SKILL.md) that needs no tool.
- **Skill and tool:** the whole skill, with the tool installed. This is "the method".
- **Placebo:** ordinary testing advice of similar length that never mentions reference data.

Every agent gets the faulty code, its specification and one folder of reference material. That folder holds the
[Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/) of NIST, the US standards institute, among
unrelated documents. No condition gets this repository or its examples, which contain a finished NIST check.

**Faults** are real and already fixed. They are to be picked from public trackers by a written rule, published before
anyone applies it, that does not ask whether the truth reveals them. It is not written yet.

**Scoring** runs the agent's checks on both versions of the code.

- **Caught:** a check fails on the faulty code, **and** all checks pass on the fixed code.
- **False alarm:** a check fails on the fixed code.

The fault is the unit, not the run: it counts as caught if at least two of three runs catch it.

**The answer** can be "the method helps", but also "worse than the default", "worse than the placebo" or "no
difference shown". If the method beats only one of the two, both comparisons are stated. Nobody looks at results before the last
run is done. Every run is published, whatever the outcome.

## First, a screening without any model

How many of the selected faults can the reference data reveal, through a certified value or one derived from it
exactly? If the share is too small for "helps" to be shown, no model is run. The screening is then the result: "the
reference data used here reveal X of N". The threshold is computed and published before the screening.

This outcome is quite possible. In a first look, made with coding agents, four real faults were read; by that reading,
and not by a run, the data could perhaps reveal two. One shows only through a derived value, as a small error.

## How large

For each comparison, take the faults that exactly one of the two conditions caught. The method is ahead if the exact
95% interval for its share of them lies wholly above half. The chance of showing "helps":

| Faults | Method alone catches 20% | Method alone catches 40% | Method alone catches 60% |
|---|---|---|---|
| 24 | 8% | 57% | 93% |
| 40 | 22% | 89% | over 99% |

Every catch rate here is an assumption, not a measurement, including the 5% that the default alone and the placebo
alone each catch besides. Faults are assumed independent. If the placebo also
catches half of the method's gain over the default, 57% falls to 14%, and 89% to 36%.

## Still open

To be settled with an independent reviewer before anything is frozen:

- Which libraries and areas, and the query. Areas so far were chosen because NIST certifies values in them.
- Whether faults already read are excluded.
- Who chooses the faults and writes the specifications, so that the author, who knows some faults, cannot steer them.
- When the skill and tool are frozen, relative to that choice.
- Who writes the placebo and screening script, and decides which derived values count.
- The tolerance and the screening threshold.
- How the tool's exit status, its held-out part and checks with random input are scored.
- What follows a disagreement about a fault, a scoring defect or an early cost limit.
- Whether faults in compiled code can be copied unchanged.
- Whether naming the reference folder lifts the default and hides a difference.
- The installed tool must not carry this repository's README, which presents NIST as the truth.

## What it cannot show

- Anything about other models, other fields or whole pipelines. The routines are small.
- That a truth exists for a given problem. Here it is in the folder.
- Whether the skill or the tool made the difference. The experiment is not sized to separate them, and no
  chance was computed for that.
- Whether the model remembered NIST's values or the bugs. Both are public.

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
