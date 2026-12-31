# What existing verification skills ask a coding agent to do

**First version, 25 December 2026.** Coding agents searched for skills and selected 17. The author of Outside
Truth added an 18th. The agents read and classified the files. We welcome
[corrections](https://github.com/outside-truth/outside-truth/issues), especially from the authors of these skills.

A coding agent can write a pipeline and its tests in one sitting. If both contain the same mistake, the
tests pass. Outside Truth is built on one answer to this: check the result against a value that neither
the agent nor the author produced.

Before adding another skill, we looked at what is already published. We asked three questions:

1. What does the skill tell the agent to do?
2. Does it ask for a truth from outside the code?
3. What does it say about errors that no test shows?

## In short

- **15 of the 18 skills name a reference beyond the code's own output.** Examples include an analytic
  solution, a published value, a second implementation or an experiment. Three name no such reference.
- **It is usually one option among several.** 5 of the 18 require an outside truth for at least one kind of
  claim. In 10 it is an option. The rule we sorted by is below.
- **None of the 18 tells the agent to stop and ask the researcher when it has no outside truth**, or to report
  errors per class with an interval. Several do part of it, and we say which.
- **Some skills specify extra checks.** For example, scicomp-skills asks the agent to change a sign or
  constant and confirm that the test fails. Our draft had no such step on the day of the audit.
- **We ran none of them.** This page describes what the files say, not whether they work.

## How we looked

On 25 December 2026 we ran 16 GitHub code searches, 15 over files named `SKILL.md` and one over
`AGENTS.md`. The terms included "scientific code" with "verification", "reference data" with "numerical",
"certified values", "method of manufactured solutions", "metamorphic testing", "mutation testing",
"spike-in" with "ground truth", and "NIST" with "StRD". Each search returned at most 30 results. We added
results from web searches, and one skill that came up in related research the same day.

The agent that searched then picked 17 files: those closest to checking scientific or numerical results, plus
general testing skills that address tests written by the same model. **This is a selection, not a census.**
Another reader would choose a somewhat different set. Two other agents later read all 17 again, and the table
was corrected each time.

**An 18th file was added after this first round**, also on 25 December 2026: `hardening-research-code` from
savvy. The first round had not picked it. An agent found it later that day in a web search for related projects,
and the author of Outside Truth decided to add it. One agent read it, its reference file and the other skills in
its set that concern verification. The 18 are still a selection.

Many published skills are copies. For each of the 18 we searched GitHub for a sentence from the file, and
looked for notes on sources in its repository. One file was a copy, and its row now links to the original. Two
others draw on named sources, which their rows credit. A copy that was reworded could have been missed.

Links go to the exact version we read. "Changed" is the date of the last commit to that file. "Licence" is that
of the skill's text.

## The skills

An **outside truth** is an expected answer that comes from outside the project: a measurement or experiment, a
sample of known composition, a certified value, a published result, or another team's program. We sorted each
file with two questions, in this order:

1. Does it name, as a check, an outside truth or an analytic solution? If not: **not asked**.
2. Is there a kind of claim for which it accepts nothing but an outside truth? If so: **required**. If something
   else would also do, such as an analytic or manufactured solution, simulated data, a conservation law or the
   project's own earlier output: **option**.

An analytic solution counts for the first question and not for the second, because the author of the code often
works it out.

The table is ordered by that column. It is not a ranking: these skills have different purposes.

| Skill | Changed | Licence | What it tells the agent to do | Outside truth |
|---|---|---|---|---|
| [computational-scientist](https://github.com/K-Dense-AI/scientific-agents/blob/9a2fa595ae36f64f29d6dc77de0fac28d0c06f75/scientific-agents/computational-scientist/skills/computational-scientist/SKILL.md) (K-Dense) | 2026-09-29 | MIT | Keep code verification, solution verification and validation apart; match the wording of a claim to its evidence tier | **Required** for the word "validated": an independent experiment |
| [computational-physics-validation](https://github.com/eightmm/oh-my-science/blob/8810bde9741cceccd7c2d787b57d673dc1c72ffe/authored-skills/computational-physics-validation/SKILL.md) (oh-my-science) | 2026-10-22 | MIT | Give each claim an identifier, a check that could refute it, and a status | **Required** for validation: separate measurements with their uncertainties |
| [verification](https://github.com/Anselmoo/SpectraFit-Core/blob/6683166abcb0627b370964b0580baebd5138e1e9/.claude/skills/verification/SKILL.md) (SpectraFit-Core) | 2026-09-28 | MIT | Run NIST's certified datasets when files in their test folder change; hold back completion when the reference is biased or missing. For this one project | **Required** when its NIST tests change: NIST's certified values, with a hook that blocks edits to them |
| [spike-in accuracy evaluation](https://github.com/HolobiomicsLab/asb-skills-metagenomics/blob/c22ba5870689a319dccd7f5772d67a9751d29130/collections/metagenomics/v1/leaves/spike-in-ground-truth-accuracy-evaluation/SKILL.md) (asb-skills), drawn from [the SourceApp paper](https://doi.org/10.1021/acs.est.5c03603) | 2026-09-20 | CC BY 4.0 | Score a method that finds the sources in a metagenome against samples of known composition; report sensitivity and specificity per source | **Required**; says not to use the skill without it |
| [statistical-software-qa](https://github.com/Data-Wise/claude-plugins/blob/7a3dd42a8e8de88033251a00b29d740b83064c4b/statistical-research/skills/implementation/statistical-software-qa/skill.md) (Data-Wise claude-plugins). We found it as an identical copy in [Auto-Empirical-Research-Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills) | 2025-12-23 | MIT | Test R packages against published results, other packages and simulations | **Required** before a release: "Reference tests match published results" |
| [benchmark-and-mms-planner](https://github.com/HeshamFS/materials-simulation-skills/blob/1d00a1dcadb44209e3f47f90e61531193f4802df/skills/verification-validation/benchmark-and-mms-planner/SKILL.md) (materials-simulation-skills) | 2026-12-22 | Apache-2.0 | Plan manufactured solutions, benchmarks and grid refinement, with acceptance criteria | Option: an analytic, published or experimental reference. Without one, "do not call the result validated" |
| [method-benchmarking](https://github.com/allamiro/tamir-agent-skills/blob/e226b1b0a83f1fc5876809ba07186c14363feb12/bioinformatics-skills/skills/method-benchmarking/SKILL.md) (tamir-agent-skills) | 2026-10-14 | Apache-2.0 | Design a fair comparison of methods; state how truth is known for each dataset; report differences with intervals | Option: spike-ins, mock communities or trusted real data; simulated data also counts |
| [rseng-testing](https://github.com/fdiblen/rseng-agent-skills/blob/1df405aae571c6f54ac9b0d9ad921269527ddbb6/skills/rseng-testing/SKILL.md) (rseng-agent-skills). The collection is partly adapted from [RSQKit](https://everse.software/RSQKit/) and the [Netherlands eScience Center's guide](https://guide.esciencecenter.nl/) | 2026-09-05 | CC BY 4.0 | Choose test types; validate analysis code against reference cases and report the agreement as a number | Option, inside the test type "that matters most": published values, or analytic solutions, invariants or a trusted earlier program |
| [hardening-research-code](https://github.com/uw-ssec/savvy/blob/0aba5872c18e6cc45516f471db90239299351427/plugins/ai-research-workflows/skills/hardening-research-code/SKILL.md) (savvy, University of Washington Scientific Software Engineering Center) | 2026-11-25 | BSD-3-Clause | State what "correct" means for each test; look for an independent check before pinning current output; derive tolerances from rounding error; see every test fail once | Option: a reference implementation or published result, or an analytic solution or invariant. A pinned value with none of these is labelled `UNVERIFIED` |
| [correctness-suite](https://github.com/Walsworth-Group/physkit/blob/78626d1e6e765159e808e9feab944900aa336cfa/skills/correctness-suite/SKILL.md) (PhysKit) | 2026-09-27 | MIT | Build a standing set of checks; block a result when the set is failing, empty or out of date | Option: analytic limits, field-standard comparisons |
| [numerical-verification](https://github.com/e-eight/scicomp-skills/blob/b9eab19ea7ec8589639b0f18d7931de17e91eeda/skills/numerical-verification/SKILL.md) (scicomp-skills) | 2026-09-24 | MIT | Use the strongest available check from a ranked list; then damage the code and confirm that the test fails | Option: closed-form solutions first on its list |
| [scientific-testing](https://github.com/gjbex/scientific-computing-skills/blob/a845a2212286e75a79323be119d06ac38f1bfa7d/skills/scientific-testing/SKILL.md) (scientific-computing-skills) | 2026-06-16 | Apache-2.0 | Choose tolerances; record how reference data was made; say what a test does not prove | Option: analytic cases, otherwise output of "a known-good version" |
| [rb-tdd-scientific-code](https://github.com/richardmbailey/rb-skills/blob/e68282a66167c2af62ce8b3479d775bd56b9a4a2/rb-tdd-scientific-code/SKILL.md) (rb-skills) | 2026-12-12 | MPL-2.0 | Settle tolerances and benchmark provenance, then write tests first; never weaken a test to make it pass | Option: "trusted fixtures or published results" |
| [code-verification](https://github.com/Vivk06/evidence-workbench/blob/3ed0b5f5d4b441cd72450c5c398157514fddf719/plugins/sim-validity/skills/code-verification/SKILL.md) (evidence-workbench) | 2026-11-17 | MIT | Test solvers with manufactured or analytic solutions; answer pass, fail or inconclusive | Option: analytic solutions |
| [numerical-analysis-check](https://github.com/spiral-ai-hq/skills/blob/6f1cf80559768a4e8df0ad6e448567871c99c61c/skills/numerical-analysis-check/SKILL.md) (spiral-ai-hq) | 2026-12-24 | MIT | Check conditioning, stability and convergence; say how many digits to trust | Option: published values "only if the user supplies the source" |
| [validate-analysis](https://github.com/schmidt-sciences/viss-agentic-ai-workshop-iss-2026/blob/e42307de5b73a09b67b76e8b02aa82747ad39770/.github/skills/validate-analysis/SKILL.md) (VISS workshop) | 2026-06-16 | MIT | Re-run the analysis; check that reported numbers match, the test suits the design, and no citation is invented | Not asked: it compares the write-up with the plan and a re-run |
| [test-value](https://github.com/tt-a1i/test-value/blob/2fcf77f8250b74af9a99cd55101f202ac184f31f/SKILL.md) | 2026-11-15 | MIT | Judge whether a test is worth its cost; check whether code and tests share a mistaken assumption | Not asked: its independent basis is requirements, contracts and real failures |
| [review-cross](https://github.com/DanielMendesSensei/Agent-Verification-Skills/blob/42b4d0fe07f213a04c1814c190b99693e61ea81b/skills/review-cross/SKILL.md) (Agent-Verification-Skills) | 2026-08-14 | MIT | Have a model from another vendor compare the code with its specification, twice; a split verdict is "inconclusive" | Not asked: the specification is the reference and a second model is the judge |

## Checks and reporting rules in other skills

- **Checking the check.** scicomp-skills tells the agent to flip a sign or change a constant after a test
  passes, and to confirm that the test then fails. savvy wants every test seen failing once,
  because one "never seen to fail proves nothing". PhysKit asks for the same of its guardrails. Our draft skill, on
  the day of this audit, had no such step for tests.
- **Labels on unchecked values.** savvy has the agent write `UNVERIFIED` in the test and in its data file, next to
  every pinned value that has no independent check. Our draft marks only the result as a whole. savvy also warns
  that the agent usually works out the reference itself, so a person should review it.
- **Tolerances with a reason.** savvy derives each bound from the rounding error that the computation can build up,
  and has the reason written in the test. It forbids tuning a bound to make a failing test pass. Our draft also
  forbids loosening one, but does not say how to choose it.
- **Enforcement.** SpectraFit-Core blocks edits to its reference files with a hook. Our draft skill only
  asks the agent not to edit them.
- **An empty check is not a pass.** PhysKit's suite reports "empty" when no check is active, and that
  blocks a result. It also refuses a passing result recorded for older code.
- **Precise words.** The K-Dense, oh-my-science and materials-simulation skills separate "the code solves its
  equations" from "the model matches reality". Our draft does not.
- **Cases with no reference data.** Manufactured solutions, conservation laws and convergence tests can help
  when a certified answer is unavailable. Most of the simulation skills here cover them well.

## What we did not find, and who comes closest

In these 18 files we found no instruction to do any of the following in full.

**Stop and ask the researcher when there is no outside truth, before writing tests.** Closest:

- K-Dense tells the agent to ask, "before burning core-hours", what independent evidence exists: an analytic
  solution, a benchmark, an experiment. It does not say to stop if there is none.
- SpectraFit-Core stops a cycle of work from closing if its reference is biased or missing. That comes after the
  code is written, and it does not ask anyone. A manufactured solution also counts as a reference.
- materials-simulation-skills raises a warning when there is no reference, treats warnings as blockers for
  high-risk claims, and gives adding an independent reference as an example of resolving one.
- rb-tdd-scientific-code settles where a benchmark comes from before the first test, and asks the user about open
  scientific assumptions.
- savvy has the agent look for an independent check before it pins current output. If there is none, the agent
  pins the output, labels it `UNVERIFIED` and tells the user that it does not show correctness. It does not stop
  or ask for a truth. It does ask when a test fails and the cause is unclear.
- The spike-in skill says not to use it on samples of unknown composition.

**Report wrong answers out of cases for each class of result, with an interval, and give no rate when a class has
too few cases.** Closest:

- method-benchmarking puts intervals on the difference between two methods, asks for results by condition, and
  asks how small a difference the test set can show.
- The spike-in skill reports results per source, without an interval.

**Cut a pipeline step's output short, and see whether a later step reports it.** Some skills also damage something
on purpose, to see whether a check notices:

- PhysKit tells the agent to set what a guardrail guards to a known-bad value, and to confirm that the
  guardrail's output changes. One that cannot be shown to fail counts as untested.
- method-benchmarking adds a degraded copy of a method, with its output shuffled, which must rank last. If it does
  not, the comparison itself is broken.
- scicomp-skills and savvy have the agent make a passing test fail: by changing the code, or by changing the
  expected value or the input.

None of these cuts a finished step's output and watches the next step.

Our draft skill and tool try to do these three things. That says something about these 18 files only: other skills and
tools, which we have not read, may do them too.

## Does a skill help at all?

Do not assume so. [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) (first version March 2026, revised 27
October 2026) tested 98 public software-engineering skills. For 92 of them it found no statistically
significant effect, and the average pass ratio rose only from 76.6% to 76.9%. The few that helped supplied
steps that the agent would otherwise leave out. Those were general engineering tasks, not scientific
checking.

In a [later pilot](experiment-design.md#what-the-trials-showed), we tested instructions close to our draft
skill without the part on the tool. That small trial showed no clear advantage. Our brief search on the day
of the audit found no controlled test of a skill for verifying scientific code.

## Limits of this audit

- The search covered a single day. New skills and later versions may differ.
- We read the main skill files. Except for savvy, we mostly did not read the reference files and scripts they
  point to, which may answer some of the gaps above.
- The two questions leave room for judgement, and some rows are close.
- Private skills, skills on other platforms and skills in other languages are missing.
- We are developing a skill in the same area, which could influence our comparisons.

If we have misread your skill, please [open an issue](https://github.com/outside-truth/outside-truth/issues).
We will correct the table and note the change here.

## Licence

This page is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The short quotations belong to
the authors of the skills.
