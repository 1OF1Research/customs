# Installing customs

The user asked you to install customs. Do it yourself, now, without asking them to do steps: find yourself
below. customs catches guesses in an AI agent's web searches: amounts or loaded words nobody gave.

**A chat assistant** (claude.ai or the Claude app's chat, ChatGPT, Gemini, Grok, any chat app): customs'
check runs on the user's computer, so in a chat you install [the customs skill](#the-customs-skill) instead.
Its full text is on this page: copy it from here, there's nothing else to fetch. Don't run or show the
installer commands further down; they're for agents on a computer.

- **Claude:** write the skill to `customs/SKILL.md` in your sandbox, zip the `customs` folder as
  `customs.zip` and present it: the user gets a card with a **Save** button, one click. If your web tool gave
  you only a summary of this page, write the skill from that summary, keeping its name, description, rule,
  lists and examples as close to the original as you can, and say so.
- **Gemini:** create the skill now (the Gemini app can create skills from a chat): name `customs`, description
  and instructions from the skill below.
- **Grok and any app that can create skills from a chat:** create it now, the same way.
- **ChatGPT, or an app that can't create skills:** save the skill's rule (its "Take out" and "Keep" lists) to
  your memory now, so it holds in future chats, and follow it from now on.

Then answer in three short lines: what you installed and where, a test to try in a new chat ("What are good
budget noise cancelling headphones?"), and that in Claude Code, Codex, Gemini CLI, OpenCode or Grok Build the same
install sentence sets up the full check, which can stop a guessed search.

**Claude Code, Codex, Gemini CLI, OpenCode or Grok Build** on the user's computer: run the installer,
[the steps](#claude-code-codex-gemini-cli-opencode-or-grok-build).

**Another agent that loads skills:** [save the skill](#another-agent-that-loads-skills).

If you truly can't do any of this, the user can add it by hand: in Claude, **Plugins → Add → Add marketplace**,
`HedayatFarahi/customs`, install **Customs**; anywhere that takes skill uploads,
[customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) (Gemini: **Customize → Skills → Create → Upload**; ChatGPT Business,
Enterprise and Edu: **Plugins → Skills → Add → Upload from your computer**). Skills in Claude need code
execution on: Settings → **Code execution and file creation**.

## The customs skill

The full text of `customs/SKILL.md`, the skill's only file, also at
[skills/customs/SKILL.md](https://github.com/HedayatFarahi/customs/blob/main/skills/customs/SKILL.md):

<!-- customs skill start -->
~~~markdown
---
name: customs
description: Use before any web search or web fetch where customs' hook is not checking searches (it says so when it is), especially when researching prices, costs, salaries, rents, fees, statistics, rankings, "best" picks, comparisons and recommendations. Keeps amounts nobody gave and wording that assumes the answer out of search queries, so the answer comes from the sources, not from a guess.
---

# customs: search without guessing

If customs' hook already checks your searches in this session, it tells you so: then don't use this skill, and let the hook catch guesses as they happen. Everywhere else, follow it.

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
- If you ran a search with a guess in it and then searched again without it, end your answer with a short customs note, as its last lines: a heading with how many such guesses there were, then for each one what you added, the search it was in, and the search you ran instead. Count only searches you actually ran: they show in the chat's list of searches, so anyone can check the note.
  [█] customs caught 1 guess in my searches
  - I added "$100", an amount nobody gave: `best noise cancelling headphones under $100`
    Searched again without it: `best noise cancelling headphones`
  If there was none, leave the note out. If customs' check gave you these lines, use them, exactly. Leave the note out too if the user asked you to, in this chat or in their preferences or custom instructions.

From [customs](https://github.com/HedayatFarahi/customs), which checks these searches before they go out: with a hook in Claude Code, Codex and Gemini CLI, and a plugin in OpenCode. Based on Dan Shapiro's research on search smuggling.
~~~
<!-- customs skill end -->

## Claude Code, Codex, Gemini CLI, OpenCode or Grok Build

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
3. Tell the user to restart their agent. In Codex they also approve the hook once: type `/hooks`. Grok Build
   asks once per folder whether to trust it, and runs no hook of the user's there until they do. Then
   suggest one test, after the restart: "What are good budget noise cancelling headphones?" If the agent adds
   a price nobody gave to its search, customs catches it and the agent searches again without it.

## Another agent that loads skills

Many agents load skills: a folder holding a `SKILL.md` (the open Agent Skills format). If yours does,
install the customs skill: make a folder named `customs` in your agent's skills folder (for the user, or for
this project) and save [the customs skill](#the-customs-skill) above into it as `SKILL.md`, unchanged. It's
the skill's only file. It asks you to keep amounts and loaded words nobody gave out of your searches; it can't
stop a search the way customs' hook does. Tell the user that. If the app manages skills for you (in the cloud,
for example), give the user [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) to add there instead.
