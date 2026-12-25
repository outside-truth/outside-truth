# With the outside-truth tool

The tool does steps 3 to 5 of the skill from a declaration file. The rules of the skill still hold.

## Declare the truth

Write the declaration before the first run. Start from `examples/nist-strd/truth.toml` in the
outside-truth repository, which is commented. Put in it the tolerance, the classes, the minimum number
of cases, the held-out part and what the truth does not cover.

Read a declaration you did not write before you use it: `measure`, `break` and `check` run commands that it names.

A file is bound without being listed only if a word of a command is exactly its path, it is inside the
declaration's folder, and the path is written relative to that folder. List everything else that the
result depends on under `[bind]`: imported files, the files of a folder that a command names, a file
named inside `sh -c "..."` or `--option=file`, and the versions of libraries and programs. A file outside
the folder, or one named by an absolute path, is not bound.

## Run it

If the declaration names several pipelines, add `--pipeline NAME` to `measure` and `break`.

Download the truth's files and check their sha256:

    outside-truth fetch truth.toml

Measure errors out of cases for each class, with an interval:

    outside-truth measure truth.toml

Cut each step's output short in turn, and see whether a later step reports a failure:

    outside-truth break truth.toml

Score the held-out part once, at the end, when the researcher says so. When nobody can answer, run it
after your last change, and say that you did:

    outside-truth measure truth.toml --held-out

Never edit the checksums in the declaration to make a changed file pass.

## Report

- Quote the interval that `measure` prints, and its upper bound when no case is wrong.
- List every class that reads "not measured", with its reason.
- Run `outside-truth check REPORT` after any change. If it says "stale", measure again or say that the
  numbers are out of date. "Current" covers only what the report is bound to, which `measure` prints.
  If something else changed, measure again.
- Read the exit status: 0, nothing wrong was found; 1, something was; 2, the tool could not tell. Never
  report 2 as a pass.
