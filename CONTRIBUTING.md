# Contributing

Thanks for helping. Three ways to contribute, from easiest to hardest:

1. **Share your score.** Run `customs report --share` after a week of normal use. It adds three numbers to the [community leaderboard](https://hedayat-farahi786.github.io/customs/community.html) and nothing else.
2. **Report a wrong call.** If customs held a search that was fine, or let a guess through, [open an issue](../../issues/new) with the query and what you had asked the agent. False positives are bugs.
3. **Add models to the Smuggle Index.** The harness in [`bench/`](bench/) runs Codex CLI, Gemini CLI and any OpenRouter model. See [bench/README.md](bench/README.md).

## Code

- customs is one Python file, `customs.py`, with no dependencies. Please keep it that way.
- Run the tests before you open a pull request:

```bash
python -m unittest discover -s tests
```

```bash
python bench/eval_labels.py bench/labels/corpus-2026-12.csv
```

- Every fix for a false positive comes with a regression test.
- Keep messages to the agent short and neutral. They're read by a model in the middle of its work.

## License

By contributing, you agree that your contribution is licensed under the [Apache License 2.0](LICENSE), the same license as the project.
