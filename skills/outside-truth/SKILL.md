---
name: outside-truth
description: Check a data or analysis pipeline against an external truth (certified dataset, reference sample, spike-in, published worked example) that neither the agent nor the author wrote. Use before writing tests for research or numerical code, when asked whether a pipeline's results are right, or when changing code whose results were measured before.
license: MIT
metadata:
  status: early draft, no gain shown in a first pilot
---

# Outside truth

Tests you write for code you wrote show that the two agree. They do not show that the result is
right. Look for an answer that someone else established, and measure against it.

## 1. Look for a truth before writing tests

Look in the project's own files first, then in its field. Take the strongest kind you can get, and
name the kind in your report:

1. **A certified or measured value**: a certified dataset, a reference sample, a spike-in of known amount.
2. **A published worked example or closed-form solution.** Cite it.
3. **An independent implementation**: another tool's output on the same input. This is weaker
   evidence, because two tools can be wrong together. Say what they share.

Never use the code's own output as the expected answer. Call data you simulated and numbers you worked
out yourself ordinary tests, not an outside truth.

Write down who established the truth and how, its version, its terms of use, and where it does not apply.

## 2. If you find none, ask

Tell the researcher what you searched for, and ask for a truth. Do not invent a substitute.

When nobody can answer, go on: write ordinary tests from the specification, not from the code, and
mark the result **"not verified against an outside truth"**.

## 3. Fix the rules before the first run

Agree these with the researcher. When nobody can answer, write them down with your reasons. Do not
change them after seeing a result.

- Set the tolerance, and say why it is that number.
- Split the results into classes, so that a weak kind of result is not averaged away.
- Set the minimum number of cases for a class, and set a part of the truth aside as held out.
- If the truth is too small for that, as with a worked example that has one answer, hold nothing out and
  give no rate. Report each answer beside the published one, and say how few there are.

## 4. Measure

Run the pipeline on the truth's inputs and compare every answer outside the held-out part. When one is
wrong, find the cause in the pipeline. If you come to think that the truth is wrong, show the evidence and
let the researcher decide.

- Measuring a package runs it. Never install or run one that you were asked to check on a machine that holds the
  researcher's keys or data, unless they agree.
- Never edit the truth or its expected answers.
- Never read or score the held-out part while you are still changing the pipeline. Score it once, at the end.
- Never loosen the tolerance, lower the minimum, or move a case to another class to get a better result.
- Never special-case an input because it is in the truth.

## 5. Say what stays unverified

- Give errors out of cases, never a bare percentage. Say how little a few cases show: 0 wrong of 6
  still allows an error rate of up to 46% (exact 95% interval).
- List every class with too few cases as "no rate", with its count of errors. Do not lend it a neighbour's rate.
- Say what the truth does not cover, and that a good score on it is not proof for other data.
- After any change to the code, its inputs or its libraries, measure again, or say that the numbers are out of date.

## With the tool

If the `outside-truth` command is installed, read [references/with-the-tool.md](references/with-the-tool.md).
Everything above holds without it.
