# Installing customs

This page is the install guide for AI agents asked to install customs, and for anyone who wants to see what
that does. customs catches guesses in an agent's web searches: amounts or loaded words nobody gave.

Pick the case that fits you.

## You can run commands on the user's computer

For example Claude Code (in a terminal, the Claude desktop app's Code tab or an IDE), Codex, Gemini CLI or
OpenCode.

1. Read the installer first: [install.sh](https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh)
   on macOS and Linux, [install.ps1](https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1)
   on Windows. It downloads `customs.py` and its word list from the latest release, checks them against the
   release's `SHA256SUMS`, and sets up a hook in each agent it finds. It needs Python 3.9 or newer.
2. Run it, with the user's OK:
   - macOS and Linux: `curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh`
   - Windows: `irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex`
3. Check it: `customs doctor`. If `customs` isn't found yet, run the command the installer printed for it.
4. Tell the user to restart their agent. In Codex they also approve the hook once: type `/hooks`.

## You are a chat assistant and can't run commands on the user's computer

For example a chat on claude.ai or in the Claude app, or another chat app. customs itself can't run here:
its check is a hook in an agent on the user's computer. Don't install anything in your own workspace; it
would not protect the user.

Set up the customs skill instead. It holds the same rule as instructions:

- **In Claude, with code execution on:** fetch
  [skills/customs/SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md),
  save it unchanged as a skill named `customs` (a folder `customs` holding `SKILL.md`), and give it to the
  user so they can add it to their skills. If you can't save skills, give them
  [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip)
  to upload under Customize → Skills, after turning on Settings → Capabilities → Code execution and file
  creation.
- **Elsewhere:** tell the user customs needs an agent on their computer, and offer to follow the rule in
  [SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) for the
  rest of this conversation, or to add it to their custom instructions.

Either way, tell the user what you did and why.
