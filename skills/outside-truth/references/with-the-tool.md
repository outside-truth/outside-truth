# With the outside-truth tool

The tool does steps 3 to 5 of the skill from a declaration file. The rules of the skill still hold.

## Declare the truth

Copy [assets/declaration.toml](../assets/declaration.toml) into the project as `truth.toml` before the first
run, and fill in every `<...>`. The truth's files must be inside the folder that holds it. Then write two
small programs that the declaration names:

- **The reader** splits the truth's files. It writes the expected answers to `{cases}`, a JSON object from
  case name to value, and the bare inputs into the folder `{inputs}`. Never let it pass an answer to the
  pipeline. Check a few of its answers against the truth's files by eye.
- **The last step** writes the pipeline's answers to `{results}`, a JSON object with the same case names.

Read a declaration you did not write before you use it: `measure`, `break` and `check` run commands that it names.

A file inside the declaration's folder is bound without being listed if a word of a command is exactly
its path, written relative to that folder. List everything else that the result depends on under `[bind]`:
imported files, the files of a folder that a command names, a file named inside `sh -c "..."` or
`--option=file`, and the versions of libraries and programs. A file outside the folder is bound only if
you list it there, by a relative path such as `../shared/table.csv`.

Do not start Python with `-E` or `-I` in a command: it then ignores the setting that stops it from running
an old compiled copy of an edited file.

## Run it

If the declaration names several pipelines, add `--pipeline NAME` to `measure` and `break`.

Download the truth's files and check their sha256:

    outside-truth fetch truth.toml

Measure errors out of cases for each class, with an interval:

    outside-truth measure truth.toml

Cut each step's output short in turn, and see whether a later step reports a failure. This needs a pipeline
of at least two steps; with one, `break` exits with status 2:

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
