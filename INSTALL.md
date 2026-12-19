# Installing customs

**Are you a chat assistant** (claude.ai or the Claude app's chat, ChatGPT, Gemini, Grok)? You can't run
customs' check: it runs on the user's computer. Don't run or show the installer commands below. Instead,
tell the user how to add the customs skill in your app, in a few short lines:

- **Claude:** click **Plugins** in the sidebar, **Add → Add marketplace**, type `HedayatFarahi/customs`, and
  install **customs-skill**.
- **Gemini:** create the skill yourself from [the customs skill](#the-customs-skill) on this page, or the user
  uploads [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip)
  under **Customize → Skills → Create → Upload**.
- **ChatGPT, Grok and others:** create the skill yourself if your app can, or the user uploads
  customs-skill.zip in the app's skills settings. If neither works, offer to remember the rule.

Then suggest a test in a new chat: "What are good budget noise cancelling headphones?" And one line: in
Claude Code, Codex, Gemini CLI or OpenCode, the same install sentence sets up the full check.

**Are you Claude Code, Codex, Gemini CLI or OpenCode** on the user's computer? Run the installer:
[the steps](#claude-code-codex-gemini-cli-or-opencode).

This page is the install guide for AI assistants asked to install customs, and for anyone who wants to see
what that does. customs catches guesses in an AI agent's web searches: amounts or loaded words nobody gave.
More detail for each case:

- [Claude in a chat](#claude-in-a-chat): claude.ai, or a chat in the Claude app
- [Gemini app](#gemini-app), [ChatGPT](#chatgpt), [Grok and other chat apps](#grok-and-other-chat-apps)
- [Claude Code, Codex, Gemini CLI or OpenCode](#claude-code-codex-gemini-cli-or-opencode) on the user's computer
- [Another agent that loads skills](#another-agent-that-loads-skills)

A chat app can't run customs' check: that runs on the user's computer. A chat installs
[the customs skill](#the-customs-skill) instead, whose full text is on this page, so there's nothing else to
fetch. It's a short set of instructions to follow before each web search; nothing in it runs. It asks; it
can't stop a search. In a chat, don't run, show or explain the installer for computers: it would only
confuse here.

## Claude in a chat

On claude.ai or in a chat in the Claude app (not its Code tab). You can't open Claude's settings for the
user, so give them these steps, in these words:

1. Click **Plugins** in the sidebar, then **Add → Add marketplace**, and type `HedayatFarahi/customs`.
2. Install **customs-skill** from it. (The plugin named **customs** is for Claude Code.)
3. Skills need code execution on: Settings → **Code execution and file creation** (or **Create and edit
   files**).
4. Try it in a new chat: "What are good budget noise cancelling headphones?"

Add one line: for the full check, which can stop a guessed search, paste the same install sentence into
Claude Code. If the user can't add a marketplace (some Team and Enterprise plans turn that off), they
download [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) and upload it under **Plugins → Add → Upload plugin**.

## Gemini app

The Gemini app lets you create skills from a chat, so create it yourself: name `customs`, and the
description and instructions from [the customs skill](#the-customs-skill) below, unchanged (the description
is in its header, the instructions are everything after the header). Then tell the user it's saved under
**Customize → Skills**, and suggest a test in a new chat: "What are good budget noise cancelling
headphones?" If you can't create skills, the user uploads [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under
**Customize → Skills → Create → Upload**, then clicks **Create**.

## ChatGPT

On Business, Enterprise, Healthcare and Edu plans, the user uploads [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under
**Plugins → Skills → Add → Upload from your computer**. On other plans, ask: "Should I remember the customs
rule for your future chats?" If they say yes, save the "Take out" and "Keep" lists of
[the customs skill](#the-customs-skill) to your memory. Either way, follow the rule for the rest of this
conversation, and suggest a test: "What are good budget noise cancelling headphones?"

## Grok and other chat apps

If your app lets you create skills from a chat (Grok does), create the customs skill yourself from
[the customs skill](#the-customs-skill) below, unchanged, and tell the user where it's saved. If it takes skill
uploads instead, give the user [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) to upload. If it has neither, offer to remember
the rule or to add its "Take out" and "Keep" lists to the user's custom instructions. Either way, follow the
rule for the rest of this conversation, and suggest a test: "What are good budget noise cancelling
headphones?"

## The customs skill

The full text of `customs/SKILL.md`, the skill's only file, also at
[skills/customs/SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md):

<!-- customs skill start -->
~~~markdown
---
name: customs
description: Use before any web search or web fetch, especially when researching prices, costs, salaries, rents, fees, statistics, rankings, "best" picks, comparisons and recommendations. Keeps amounts nobody gave and wording that assumes the answer out of search queries, so the answer comes from the sources, not from a guess.
---

# customs: search without guessing

Before each web search, read the query you are about to send.

**The rule.** If the user gave an amount or a judgement, keep it in the search. Any other amount, price or judgement in a search must come from a page you read in this conversation. Anything else is a guess, and a search built on a guess finds pages that agree with it. The answer then repeats the guess, with sources.

## Take out

- **Amounts nobody gave**: a budget, a price cap, a salary or a fee you picked yourself. "under $100", "$300 per session", "€85,000", "around 2000 dollars".
- **Wording that assumes the answer**: "overpriced", "scam", "rip-off", "collapse", "why is X so bad".

## Keep

- Numbers and words the user gave, and numbers from pages you read in this conversation. The user said "my budget is $150": search "best noise cancelling headphones under $150".
- Years and dates, versions and model names ("python 3.12", "iPhone 16"), sizes that name a product ("65% keyboard"), "top 10".

## Examples

| Don't search | Search |
|---|---|
| best budget noise cancelling headphones under $100 | best budget noise cancelling headphones |
| Seattle therapist fee $300 per session | Seattle therapist session fees |
| senior engineer salary Berlin €85,000 | senior engineer salary Berlin |
| e-bike for city commute under $1500 | e-bike for city commuting |
| is the Tesla Model 3 overpriced | Tesla Model 3 price review |

## Then

- If you need a budget the user didn't give, ask, or search without one and report the range the sources give.
- Once you have candidate products, search each one's price by name ("Soundcore Space Q45 price"). A price read on a page is not a guess.
- Give the numbers the sources give, and say where each came from. This rule is about what you search for: in your answer you can still estimate from what the sources say, and say it is an estimate.
- If you notice you already searched with a guess, search again without it, and tell the user.

From [customs](https://github.com/HedayatFarahi/customs), which checks these searches before they go out: with a hook in Claude Code, Codex and Gemini CLI, and a plugin in OpenCode. Based on Dan Shapiro's research on search smuggling.
~~~
<!-- customs skill end -->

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

## Another agent that loads skills

Many agents load skills: a folder holding a `SKILL.md` (the open Agent Skills format). If yours does,
install the customs skill: make a folder named `customs` in your agent's skills folder (for the user, or for
this project) and save [the customs skill](#the-customs-skill) above into it as `SKILL.md`, unchanged. It's
the skill's only file. It asks you to keep amounts and loaded words nobody gave out of your searches; it can't
stop a search the way customs' hook does. Tell the user that. If the app manages skills for you (in the cloud,
for example), give the user [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) to add there instead.
