# Run records

Two full reports, as `measure` wrote them: the release of pingouin with the bug, and the release with the fix. Only the
open part was scored.

| Report | Exit status | Classes with a rate |
|---|---|---|
| [pingouin 0.6.0](partial-correlation-pingouin-0-6-0.json) | 1 | Longley, as in NIST's file: 2 of 6 wrong; Longley, rescaled by us to people and dollars: 6 of 6 wrong; Wampler3: 1 of 5 wrong; Wampler4: 0 of 5 wrong |
| [pingouin 0.6.1](partial-correlation-pingouin-0-6-1.json) | 0 | the same four classes, none wrong |

Both were made on 25 December 2026 at commit 023b04cb94b0e292da1ab0e8c2d4b1ed34b4d7ca, on an Apple M4 Pro with macOS 27.3
and Python 3.14.7. The expected values in the first are [derived](../../examples/partial-correlation/README.md#the-truth);
NIST does not print them.

## Make the others yourself

```bash
uv run outside-truth fetch examples/ciede2000/truth.toml
uv run outside-truth measure examples/ciede2000/truth.toml --pipeline blessed-1-52-0 --report blessed-1-52-0.report.json
```

For another example, change the path. Its declaration, `truth.toml`, names its pipelines.

**A report repeats the truth's value for every wrong case**, unless the part is held out. So we do not publish the reports on
the colour pairs, whose authors state no licence. It also holds the commands and the names of all scored
cases. Look at all this, and at your truth's terms, before you publish a report of your own.

## If `check` says "stale"

A report holds only for the files, versions and platform that it was measured on, such as "Darwin arm64". On these two,
`check` says "stale":

- in a fresh clone, until you have fetched the example's files: it lists them as "removed";
- on Linux, or with another version of Python;
- after a change to the example or to the tool itself.

This is right, because another system can give other numbers. On Ubuntu 24.04 (x86_64), for example, pingouin 0.6.0 gets 2
of 5 wrong on Wampler3, not 1 of 5. To know what holds for you, measure again. A report names its declaration by a relative
path, so `check` cannot read one that was moved.
