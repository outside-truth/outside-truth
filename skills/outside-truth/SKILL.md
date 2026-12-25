---
name: outside-truth
description: Check a data or analysis pipeline against an external truth (certified dataset, reference sample, spike-in) that neither the agent nor the author wrote. Use before writing tests for research or numerical code, when asked whether a pipeline's results are right, or when changing code whose results were measured before.
license: MIT
metadata:
  status: early draft, not evaluated
---

# Outside truth

Tests you write for code you wrote show that the two agree. They do not show that the result is
right. Look for an answer that someone else established, and measure against it.

## 1. Look for a truth before writing tests

Search for reference data in the pipeline's field: certified datasets, reference samples, spike-ins
with known amounts, published benchmark sets. For each candidate, note who established it and how,
its version, its terms of use, and where it does not apply.

Not an outside truth: output of this pipeline, numbers you computed, data you simulated, or another
tool's output. Two tools that agree can be wrong together.

**If you find none, stop and ask the researcher.** Say what you searched for. Do not invent a
substitute. If there is no truth, say so in your report; ordinary tests are still worth writing, but
call them what they are.

## 2. Declare it before measuring

Write the declaration file (see `examples/nist-strd/truth.toml` in the outside-truth repository).
Agree these with the researcher before the first run, and do not change them after seeing a result:

- the tolerance, and why it is that number;
- the result classes, so that a weak kind of result is not averaged away;
- the minimum number of cases for a class;
- the held-out part.

A file is bound without being listed only if a word of a command is exactly its path, it is inside the
declaration's folder, and the path is written relative to that folder. List everything else that the
result depends on under `[bind]`: imported files, the files of a folder that a command names, a file
named inside `sh -c "..."` or `--option=file`, and the versions of libraries and programs. A file outside
the folder, or one named by an absolute path, is not bound.

## 3. Measure, and break

    outside-truth measure truth.toml
    outside-truth break truth.toml

When a case is wrong, find the cause in the pipeline. If you come to think the truth itself is wrong,
show the researcher the evidence and let them decide.

## Never

- Never edit the truth's files, their checksums or the expected answers.
- Never loosen the tolerance, lower the minimum, or move a case to another class to get a better result.
- Never run `--held-out`, or read the held-out answers, while you are still changing the pipeline.
  It is for the end, and the researcher decides when that is.
- Never special-case an input because it is in the truth.

## 4. Report what stays unverified

- Give errors out of cases with the interval, never a bare percentage. "0 of 6 wrong" still allows a
  high error rate; quote the upper bound.
- List every class that reads "not measured", with its reason. Do not lend it a neighbour's rate.
- Say what the truth does not cover, and that a good score on it is not proof for other data.
- After any change run `outside-truth check REPORT`. If it says "stale", the old numbers no longer
  hold: measure again or say that they are out of date. "Current" covers only what the report is bound
  to, which `measure` prints. If something else changed, measure again.
