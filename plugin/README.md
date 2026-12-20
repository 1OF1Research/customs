# customs (Claude Code plugin)

customs catches guesses in your AI agent's web searches. When Claude puts an amount or wording into a search
that nobody gave (not you, and no page it has read), customs flags it before the search goes out, says what
to search instead, and tells Claude why. Everything runs locally in one Python file: no network calls, no model
calls, no telemetry. Python 3.9 or newer is required (and Git for Windows, on Windows).

To install it, run these two commands in a terminal:

```
claude plugin marketplace add HedayatFarahi/customs
claude plugin install customs@customs
```

The plugin gives you no `customs` command in your terminal. Use these in Claude Code instead:

- `/customs:report` shows what it caught (add `--last` for the latest session, `--days N`, or `--all`).
- `/customs:mode` shows the mode. Change it with `/customs:mode warn` (or `block`, the default, `rewrite`, `observe`, `off`).
  `/customs:mode --strict` catches more, and `/customs:mode --no-strict` undoes it.

To remove it: `claude plugin uninstall customs@customs`. Its logs stay in `~/.customs`; delete that folder to
erase them (with the plugin gone, nothing points at it any more).

Use the plugin or the install line from the main README, not both. Full documentation:
https://github.com/HedayatFarahi/customs

Why this folder has its own `customs.py`: Claude Code installs a plugin by copying only the plugin's folder,
so the plugin can't use the `customs.py` at the top of the repo. The copy here is the same file, and the word
list is the same words split into smaller files. A test fails if they ever differ.
