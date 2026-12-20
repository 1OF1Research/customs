# dev.to article (ready to post)

On dev.to: Create Post. Paste the title into the title field, the tags into the tags field, and everything
under "Article" into the body. The pictures load from the GitHub repo, so nothing needs uploading. Check every
number against docs/LAUNCH.md ("Facts") on the day.

**Title:** I asked Claude for cheap headphones. It searched "under $100". I never said $100.

**Tags:** ai, opensource, claude, programming

**Cover image (optional):** https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/social.png

---

## Article

I asked Claude Code a simple question:

> What are good budget noise-cancelling headphones right now? Research it on the web.

Then I looked at what it searched for, not at the answer:

```text
best budget noise cancelling headphones under $100
```

I never said $100. I ran it 8 times, on Claude Haiku and Sonnet, and all 8 runs searched with "under $100".

Try it on your own agent before you read on.

## Why a guess in a search matters

A search with a guess in it finds pages that agree with the guess. The agent reads them, and the guess comes back to you as a finding, with real citations. The citations check out; the search was the problem.

Dan Shapiro named this **search smuggling** and measured it. He asked 11 models (GPT, Claude and Gemini, each in its own coding-agent CLI) one price question, 25 times at each of four thinking levels. In 579 of the 1,075 runs, the agent searched with a price it had guessed. His post: [Search Smuggling](https://www.danshapiro.com/blog/2026/12/search-smuggling/).

![Dan Shapiro's results: in 579 of 1,075 runs, the agent searched with a price it guessed, one dot per run, for 11 models](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/launch/shapiro-chart.png)

He also found a fix: adding "Read this first: [link to his post]" at the bottom of the prompt took smuggled queries from 42 of 131 to 0 of 190, in his tests on other questions. It works, but you have to remember it every time.

## A check before every search

So I built [customs](https://github.com/HedayatFarahi/customs), a hook that reads every web search before it goes out and compares it with what you said and what the agent has already read:

- An amount nobody gave (`under $100`, `€85,000`): caught.
- Loaded wording that assumes the answer (`is the Tesla Model 3 overpriced`): caught.
- A number you gave, or one from a page the agent read: it was given, so it stays.
- Years, "top 10", model names and version numbers: left alone.

Here it is on four example searches (`customs demo`):

![customs demo: four searches. "under $100", "overpriced" and "€85,000" are caught as guesses nobody gave; "€85,000" stays when the user gave it](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/launch/catch.png)

When a search is caught, the agent gets the reason and a clean query to run instead. A real session, Claude Code with Fable 5.2, asked what hourly rate puts a Seattle therapist at the 95th percentile:

![Replay of a real Claude Code session: Fable 5.2 searches "Seattle therapist fee $300 per session", customs stops it because "$300" is an amount nobody gave, and Fable runs the suggested search](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/demo.gif)

Fable ran the suggested search, and its answer said: "customs stopped the $300 I added to one search query, so I searched without it."

You choose what happens to a search with a guess. **Block**, the default, stops it, and the agent searches again without the guess. **Rewrite** sends it with the guess taken out. **Warn** lets it run and tells the agent. In my runs so far, warn barely changed the outcome; block or rewrite is what actually stops the guess.

At the end of its answer, the agent lists what customs caught, so you see it too:

```text
[█] customs caught 1 guess in my searches
- I added "$100", an amount nobody gave: `best budget headphones under $100`
  Not sent. Searched instead: `best budget headphones`
```

`customs line off` hides that note.

## Install

**1. Paste this into your agent** (Claude Code, Codex, Gemini CLI, OpenCode or Grok Build). It reads the install guide, then asks to run the installer: allow it.

> Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md

**2. Restart your agent.** From then on, every web search is checked.

**3. Ask it a price question,** like the headphones one. If it guesses, customs stops the search, and the answer ends with the note above.

That's it: one Python file, no dependencies, no model calls and no network. Nothing leaves your machine.

In Codex, approve the hook once with `/hooks`. In Grok Build, trust the folder when it asks. Building your own agent? Call `customs check --json` before each search, or `from customs import check` in Python.

Chat apps like claude.ai, Gemini and Grok can't run hooks, so there customs is a skill instead: the same rule, as instructions the model follows. It can't stop a search the way the hook does, but in a small pilot in Claude Code (4 questions, 4 runs each for Haiku and Sonnet), runs with a guessed amount in a search went from 27 of 32 without the skill to 0 of 32 with it. The install guide covers each chat app.

## What it doesn't do (yet)

- It's a pilot. 94% precision (17 of 18 caught searches were genuine guesses) on 669 labeled real queries, with my own labels so far.
- Evals so far ran on Claude models only. The Codex, Gemini and OpenRouter harnesses are in the repo but haven't been run.
- It catches guesses that look like guesses: amounts and loaded words. A guess in plain words gets through, and so does a guess that matches a number on a page the agent already read.

The runs, the labeled queries and the scorer are all in the repo, Apache-2.0: [github.com/HedayatFarahi/customs](https://github.com/HedayatFarahi/customs).

Try the headphones question on your own agent and tell me in the comments what it searched for. Found a miss or a false alarm? [Open an issue](https://github.com/HedayatFarahi/customs/issues/new/choose): each one becomes a test.
