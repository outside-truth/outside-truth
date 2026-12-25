# Contributing

Outside Truth is an early prototype, and the declaration format will change. The most useful things you can
send are reports, not code:

- **Run the example** by following the README, and tell us what happened with the
  [I ran the example](https://github.com/outside-truth/outside-truth/issues/new?template=ran-the-example.yml)
  form. Getting stuck is as useful as reaching the end.
- **Correct the [audit](docs/audit.md)** if we have misread your skill, or missed one.
- **Name a truth from your field**: a dataset or sample with answers that someone else established. Say who
  established it, where it is, its terms of use, and what it does not cover.
- **Report a wrong verdict.** A wrong count, a false "current" or a false "reported as a failure" matters
  more than anything else here. Please include the declaration and the full output.

Do not put private or personal data in an issue: issues are public.

## Changing the code

Please open an issue before a large change. Then, from the repository's folder:

```bash
uv run outside-truth fetch examples/nist-strd/truth.toml
```

```bash
uv run pytest && uv run ruff check && uv run ruff format --check
```

- Mark a planted fault as planted, in the code and in its name.
- Quote only output that a command really gave.
- Do not commit NIST's files. `fetch` downloads them.
- If a coding agent wrote the change, say so in the pull request, and say what you checked yourself.
