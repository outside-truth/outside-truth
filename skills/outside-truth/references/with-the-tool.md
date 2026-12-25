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

Read a declaration you did not write before you use it: `measure`, `break` and `check` run commands that it
names. A report names its declaration, so do not check a stranger's report before you have read that declaration.

A file inside the declaration's folder is bound without being listed if a word of a command is exactly
its path, written relative to that folder, or if a step or the reader imports it in Python. List everything
else that the result depends on under `[bind]`: data files, the files of other languages, a file named inside
`sh -c "..."` or `--option=file`, and the versions of libraries and programs. A file outside the folder is bound
only if you list it there, by a relative path such as `../shared/table.csv`. If `measure` prints "Imported but not
bound", give each library that it names a version command under `[bind.tools]`.

Do not start Python with `-E`, `-I` or `-B` in a command. With `-E` and `-I` it can run an old compiled copy of
an edited file, and with any of the three the tool cannot see what was imported.

## Run it

If the declaration names several pipelines, add `--pipeline NAME` to `measure` and `break`.

Download the truth's files and check their sha256:

    outside-truth fetch truth.toml

Measure errors out of cases for each class, with an interval:

    outside-truth measure truth.toml

If a report of the same name is there, `measure` compares with it before it replaces it: which cases became right,
became wrong or stayed wrong, which rules changed (tolerance, classes, minimum, held-out part, truth, reader), and
what else did. After an update of a library, measure again and read these lines. To compare two versions that are two
pipelines, name the other one's report:

    outside-truth measure truth.toml --pipeline NEW --against OLD.report.json

Never delete or edit a report to get rid of such a line. Commit the reports, unless the truth's terms forbid it: a
report of the open part repeats the true value of every wrong case. In an automatic check, these lines compare with
the main branch's report, and exit with status 1 if the rules differ or a case is wrong:

    git show origin/main:main.report.json > base.json
    outside-truth measure truth.toml --against base.json

Cut each step's output short in turn, and see whether a later step reports a failure. This needs a pipeline
of at least two steps; with one, `break` exits with status 2:

    outside-truth break truth.toml

Score the held-out part once, at the end, when the researcher says so. When nobody can answer, run it
after your last change, and say that you did:

    outside-truth measure truth.toml --held-out

Never edit the checksums in the declaration to make a changed file pass.

## Report

- Quote the interval that `measure` prints, and its upper bound when no case is wrong.
- List every class that reads "no rate", with its count and the reason.
- Say so if `measure` prints "RULES CHANGED", with the rule and why it was changed.
- Run `outside-truth check REPORT` after any change. If it says "stale", measure again or say that the
  numbers are out of date. "Current" covers only what the report is bound to, which `measure` prints,
  and not the numbers in it. If something else changed, measure again.
- Read the exit status: 0, nothing wrong was found; 1, something was; 2, the tool could not tell. Never
  report 2 as a pass.
