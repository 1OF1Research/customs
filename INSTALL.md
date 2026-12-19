# Installing customs

This page is the install guide for AI agents asked to install customs, and for anyone who wants to see what
that does. customs catches guesses in an agent's web searches: amounts or loaded words nobody gave.

Pick the case that fits you.

## You are Claude Code, Codex, Gemini CLI or OpenCode, on the user's computer

Claude Code counts wherever it runs: a terminal, the Claude desktop app's Code tab or an IDE. customs checks
these agents' searches with a hook, before each one goes out. If you run in a cloud sandbox rather than on the
user's computer, an install there ends with the sandbox: tell the user, and give them the line in step 1 to
run on their own computer.

1. Run the installer, with the user's OK:
   - macOS and Linux: `curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh`
   - Windows: `irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex`

   It downloads `customs.py` and its word list from the latest release, checks them against the release's
   `SHA256SUMS`, and sets up a hook in each agent it finds. It checks for Python 3.9 or newer itself and says
   what to do if it's missing, so there's nothing to check first. You or the user may read it before running
   it: [install.sh](https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh),
   [install.ps1](https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1).

   **If your agent's safety rules refuse the command, stop.** (Gemini CLI, for one, refuses or asks about a
   command that repeats text from a page it read.) Give the user the line above to paste into their own
   terminal. Don't download or run the installer another way, and don't look through files outside your
   workspace.
2. Read what the installer printed: a line for each agent it set up, and a fix for anything it couldn't.
   That's the check. Later, `customs doctor` checks it again, in a new terminal.
3. Tell the user to restart their agent. In Codex they also approve the hook once: type `/hooks`.

## You are another agent that supports Agent Skills

Many agents load skills: a folder holding a `SKILL.md` (the open Agent Skills format). If yours does,
install the customs skill: make a folder named `customs` in your agent's skills folder (for the user, or for
this project) and save
[SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) into it,
unchanged. It's the skill's only file. It asks you to keep amounts and loaded words nobody gave out of your
searches; it can't stop a search the way customs' hook does. Tell the user that. If the app manages skills
for you (in the cloud, for example), give the user
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) to
add there instead.

## You are a chat assistant and can't run commands on the user's computer

For example a chat on claude.ai or in the Claude app, or another chat app. customs itself can't run here:
its check is a hook in an agent on the user's computer. Don't install anything in your own workspace; it
would not protect the user.

Set up the customs skill instead. It holds the same rule as instructions:

- **In Claude:** give the user
  [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip)
  (it holds `customs/SKILL.md`, ready to upload). They upload it under **Plugins → Add → Upload plugin**
  (in an older sidebar: **Customize → Skills**), with code execution turned on in Settings ("Code execution
  and file creation", called "Create and edit files" in newer layouts). If that link doesn't open for them and
  you can make files, fetch
  [SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) and give
  them `customs.zip` holding it unchanged as `customs/SKILL.md` (the `customs` folder at the zip's root).
- **In the Gemini app** (web or Mac): the user uploads the same
  [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip)
  under **Customize → Skills → Create → Upload**, then clicks **Create**. Gemini uses it on its own when a
  question needs a search.
- **In ChatGPT** (Business, Enterprise, Healthcare and Edu plans): the user uploads the same zip under
  **Plugins → Skills → Add → Upload from your computer**.
- **Elsewhere:** tell the user customs needs an agent on their computer, and offer to follow the rule in
  [SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) for the
  rest of this conversation, or to add its rule (the "Take out" and "Keep" lists) to their custom
  instructions.

Either way, tell the user what you did and why.
