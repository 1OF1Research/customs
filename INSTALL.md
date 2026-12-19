# Installing customs

This page is the install guide for AI assistants asked to install customs, and for anyone who wants to see
what that does. customs catches guesses in an AI agent's web searches: amounts or loaded words nobody gave.

Find yourself below and do only that part. The user asked you to install customs, so go ahead.

- [Claude in a chat](#claude-in-a-chat): claude.ai, or a chat in the Claude app
- [Claude Code, Codex, Gemini CLI or OpenCode](#claude-code-codex-gemini-cli-or-opencode) on the user's computer
- [Gemini app](#gemini-app), [ChatGPT](#chatgpt), [another chat app](#another-chat-app)
- [Another agent that loads skills](#another-agent-that-loads-skills)

## Claude in a chat

On claude.ai or in a chat in the Claude app (not its Code tab), install the customs skill: a short set of
instructions you follow before each web search. Nothing in it runs.

1. Read [SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) with
   your web tool.
2. Write it, unchanged, to `customs/SKILL.md` in your sandbox, zip the `customs` folder as `customs.zip`, and
   present that file. This needs no network in the sandbox. Claude shows the user a card with a **Save**
   button.
3. Answer in three short lines:
   - "Click **Save** on the card to add the customs skill."
   - "Then try it in a new chat: What are good budget noise cancelling headphones?"
   - "For the full check, which can stop a guessed search, paste the same install sentence into Claude Code."

That's all. Don't run, show or explain the installer from the next section: it's for agents on the user's
computer. If you can't make files, give the user
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) and
these clicks instead: **Plugins → Add → Upload plugin** (in an older sidebar: **Customize → Skills**). Skills
need code execution on: Settings → **Code execution and file creation** (or **Create and edit files**).

## Claude Code, Codex, Gemini CLI or OpenCode

On the user's computer. Claude Code counts wherever it runs: a terminal, the Claude desktop app's Code tab or
an IDE. customs checks these agents' searches with a hook, before each one goes out. If you're a coding agent
in a cloud sandbox, an install there ends with the sandbox: tell the user, and give them the line in step 1 to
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
3. Tell the user to restart their agent. In Codex they also approve the hook once: type `/hooks`. Then
   suggest one test, after the restart: "What are good budget noise cancelling headphones?" If the agent adds
   a price nobody gave to its search, customs catches it and the agent searches again without it.

## Gemini app

The Gemini app lets you create skills from a chat, so create the customs skill yourself. Name: `customs`.
Description and instructions: copy them unchanged from
[SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md) (the description is in
its header, the instructions are everything after it). Then tell the user it's saved under
**Customize → Skills**, and suggest a test in a new chat: "What are good budget noise cancelling headphones?"
If you can't create skills, the user uploads
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under
**Customize → Skills → Create → Upload**, then clicks **Create**. Don't show the installer commands: they're
for agents on the user's computer.

## ChatGPT

On Business, Enterprise, Healthcare and Edu plans, the user uploads
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under
**Plugins → Skills → Add → Upload from your computer**. On other plans, ask: "Should I remember the customs
rule for your future chats?" If they say yes, save the rule (the "Take out" and "Keep" lists in
[SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md)) to your memory. Either
way, follow the rule for the rest of this conversation. Don't show the installer commands: they're for agents
on the user's computer.

## Another chat app

customs' check can't run in a chat. Offer to follow the rule in
[SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md) for the rest of this
conversation, or to add its "Take out" and "Keep" lists to the user's custom instructions.

## Another agent that loads skills

Many agents load skills: a folder holding a `SKILL.md` (the open Agent Skills format). If yours does,
install the customs skill: make a folder named `customs` in your agent's skills folder (for the user, or for
this project) and save
[SKILL.md](https://raw.githubusercontent.com/HedayatFarahi/customs/main/skills/customs/SKILL.md) into it,
unchanged. It's the skill's only file. It asks you to keep amounts and loaded words nobody gave out of your
searches; it can't stop a search the way customs' hook does. Tell the user that. If the app manages skills
for you (in the cloud, for example), give the user
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) to
add there instead.
