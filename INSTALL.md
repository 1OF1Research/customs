# Installing customs

This page is the install guide for AI agents asked to install customs, and for anyone who wants to see what
that does. customs catches guesses in an agent's web searches: amounts or loaded words nobody gave.

Pick the case that fits you:

- **A chat** on claude.ai, in the Claude app, in ChatGPT or in the Gemini app:
  [You are a chat in a chat app](#you-are-a-chat-in-a-chat-app).
- **Claude Code, Codex, Gemini CLI or OpenCode** on the user's computer:
  [the installer](#you-are-claude-code-codex-gemini-cli-or-opencode-on-the-users-computer).
- **Another agent that loads skills:** [the skill](#you-are-another-agent-that-supports-agent-skills).

## You are a chat in a chat app

That's a chat on claude.ai, in the Claude app (not its Code tab), in ChatGPT or in the Gemini app, even if you
can run code in a sandbox there. customs' check is a hook that runs on the user's computer, so it can't run
here. Set up the customs skill instead: the same rule, as instructions you follow before each search. It asks;
it can't stop a search. Don't install anything in your sandbox, and don't give the user terminal commands:
those are for agents on their computer.

Do only the part for the app you're in:

- **Gemini app:** create the skill yourself. Name: `customs`. Description and instructions: copy them unchanged
  from [SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md) (the description is in its header, the instructions are everything after
  the header). Then tell the user it's saved under **Customize → Skills**. If you can't create skills, the
  user uploads [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under **Customize → Skills → Create → Upload**, then clicks
  **Create**.
- **Claude:** if you can make files, fetch [SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md), make `customs.zip` holding it unchanged
  as `customs/SKILL.md` (the `customs` folder at the zip's root) and present it: Claude shows the user a card
  with a **Save** button, and one click installs it. If you can't, the user downloads
  [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) and uploads it under **Plugins → Add → Upload plugin** (in an older
  sidebar: **Customize → Skills**). Skills need code execution: Settings → **Code execution and file
  creation** (called **Create and edit files** in newer layouts).
- **ChatGPT:** on Business, Enterprise, Healthcare and Edu plans, the user uploads
  [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under **Plugins → Skills → Add → Upload from your computer**. On other
  plans, ask the user whether to save the rule (the "Take out" and "Keep" lists in [SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md)) to
  your memory, so it holds in future chats too, and save it if they say yes.
- **Another chat app:** offer to add that rule to the user's custom instructions.

Keep your answer short: what you did, or the few clicks left for the user. Follow the rule yourself for the
rest of this conversation. End with one line, with no commands in it: in Claude Code, Codex, Gemini CLI or
OpenCode, the same install sentence sets up the full check, which can stop a guessed search.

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
