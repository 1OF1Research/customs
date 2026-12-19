# Security

customs runs as a hook inside your AI agent and sees every search query it checks, so we treat security reports as the top priority.

## Reporting a problem

Please don't open a public issue. Use GitHub's private vulnerability reporting instead: go to the **Security** tab of this repository and click **Report a vulnerability**. We aim to reply within 3 days.

Helpful details: the version (`customs --version`), your OS, and the steps or input that trigger the problem.

Fixes go into the latest release only. To update, install again.

## What customs does and doesn't do

- It makes **no network calls** and **no model calls**. The only exception is `customs report --share`, which opens a pre-filled GitHub issue in your browser, and nothing is sent until you click Create.
- It stores data only in `~/.customs`: the queries it checked, plus the words and numbers seen in the current session, which are deleted when the session ends (or after 14 days unused, if the session never ends cleanly). Long ids and hashes are not kept. On macOS and Linux, its logs and reports can be read only by you.
- To erase everything, run `customs uninstall --all`. It removes the hooks too; deleting `~/.customs` by hand leaves them in place, and they then report an error on every search.
- It **fails open**: if it crashes, the search still runs and the error goes to `~/.customs/errors.log`.
- It never changes your Claude Code permission settings.
- `customs doctor` runs only hooks that customs wrote itself. Any other command in a project's `.claude/settings.json` is shown, not run.
- The installers check the downloaded files against the release's `SHA256SUMS` and stop, changing nothing, if they don't match. If no release can be reached, they say so before installing from `main`.

Things we'd especially like to hear about: a way to make customs run code or read files it shouldn't, a way to leak logged queries, or a hook input that makes it hang or block the agent.
