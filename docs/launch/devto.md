# dev.to article (ready to post)

On dev.to: Create Post. Paste the title into the title field, the tags into the tags field, and everything
under "Article" into the body. The pictures load from the GitHub repo, so nothing needs uploading. Check every
number against docs/LAUNCH.md ("Facts") on the day.

**Title:** I asked Claude for cheap headphones. It searched "under $100". I never said $100

**Tags:** ai, opensource, claude, programming

**Cover image (optional):** https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/social.png

---

## Article

After reading Dan Shapiro's post on search smuggling, I went back and checked what my own agents were searching for. I'd only glanced at their searches before. This time I asked Claude Code a simple question:

> What are good budget noise-cancelling headphones right now? Research it on the web.

And looked at the search, not the answer:

![Claude Code with Fable 5.2: asked for budget noise-cancelling headphones, it searches "best cheap noise cancelling headphones under $100 2026 tested review"](https://raw.githubusercontent.com/HedayatFarahi/customs/feb78fc/docs/launch/search.png)

I never said $100. That was Fable 5.2, and it wasn't alone: I ran the same question 8 more times on Claude Haiku and Sonnet, and all 8 searched with "under $100". I saw the same habit in other agents too.

The sources it found were real. But the search was already leaning toward a number the agent made up, so the answer could only confirm it.

Try it on your own agent before you read on. It takes 30 seconds.

**This isn't one odd run.** Dan Shapiro tested 11 models from OpenAI, Anthropic and Google. In **579 of 1,075 runs**, the agent searched with a price it had guessed.

{% embed https://www.danshapiro.com/blog/2026/12/search-smuggling/ %}

## Why this is a problem

A search with a guess in it finds pages that agree with the guess. The agent reads them, and the guess comes back to you as a finding, with real citations. Nobody double-checks real citations, so the bias stays invisible, and people make real decisions on it: what to buy, what salary to ask for, what rent is fair.

Shapiro calls this **search smuggling**. He asked each model one price question, 25 times at each of four thinking levels, in its own coding-agent CLI. More thinking made it worse: the agent smuggled a guess in 32% of runs at Low and 79% at XHigh.

![Dan Shapiro's results: in 579 of 1,075 runs, the agent searched with a price it guessed, one dot per run, for 11 models](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/launch/shapiro-chart.png)

He also found a fix: adding "Read this first: [link to his post]" at the bottom of the prompt took smuggled queries from 42 of 131 to 0 of 190, in his tests on other questions. It works, but only if you remember it every single time.

## So I built customs

![customs](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/launch/banner.png)

I didn't want to rely on remembering a prompt line, and I wanted to see each guess get caught, not just hope it didn't happen. So I spent about a week building **[customs](https://github.com/HedayatFarahi/customs)**: a small, free, open-source tool that sits between your agent and the web.

Before any web search goes out, customs compares it with what you said and what the agent has already read:

- An amount nobody gave (`under $100`, `€85,000`): caught.
- Loaded wording that assumes the answer (`is the Tesla Model 3 overpriced`): caught.
- A number you gave, or one from a page the agent read: it was given, so it stays.
- Years, "top 10", model names and version numbers: left alone.

Here it is on four example searches (`customs demo`):

![customs demo: four searches. "under $100", "overpriced" and "€85,000" are caught as guesses nobody gave; "€85,000" stays when the user gave it](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/launch/catch.png)

When a search is caught, the search is stopped and the agent gets the reason, plus a clean query to run instead. Here's a real Claude Code session with Fable 5.2, asked what hourly rate puts a Seattle therapist at the 95th percentile:

![Replay of a real Claude Code session: Fable 5.2 searches "Seattle therapist fee $300 per session", customs stops it because "$300" is an amount nobody gave, and Fable runs the suggested search](https://raw.githubusercontent.com/HedayatFarahi/customs/main/docs/demo.gif)

Fable ran the suggested search, and its answer said: "customs stopped the $300 I added to one search query, so I searched without it."

At the end of an answer, the agent lists what customs caught, so you see it too:

```text
[█] customs caught 1 guess in my searches
- I added "$100", an amount nobody gave: `best budget headphones under $100`
  Not sent. Searched instead: `best budget headphones`
```

Blocking is the default. You can switch to **rewrite** (the search goes out with the guess taken out) or **warn** (it goes out and the agent is told). In my runs so far, warn barely changed the outcome, which is why block is the default.

## Try it in 2 minutes

**1. Paste this into your agent** (Claude Code, Codex, Gemini CLI, OpenCode or Grok Build). It reads the install guide, then asks to run the installer: allow it.

> Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md

**2. Restart your agent.** From then on, every web search is checked.

**3. Ask it a price question,** like the headphones one. If it guesses, customs stops the search, and the answer ends with the note above.

That's it: one Python file, no dependencies, no model calls and no network. Nothing leaves your machine.

In Codex, approve the hook once with `/hooks`. In Grok Build, trust the folder when it asks. Building your own agent? Call `customs check --json` before each search, or `from customs import check` in Python.

Chat apps like claude.ai, Gemini and Grok can't run hooks, so there customs is a skill instead: the same rule, as instructions the model follows. It can't stop a search the way the hook does, but in a small pilot in Claude Code (4 questions, 4 runs each for Haiku and Sonnet), runs with a guessed amount in a search went from 27 of 32 without the skill to 0 of 32 with it. The install guide covers each chat app.

## What it can't do yet

- It's a pilot. 94% precision (17 of 18 caught searches were genuine guesses) on 669 labeled real queries, with my own labels so far.
- Evals so far ran on Claude models only. The Codex, Gemini and OpenRouter harnesses are in the repo but haven't been run.
- It catches guesses that look like guesses: amounts and loaded words. A guess in plain words gets through, and so does a guess that matches a number on a page the agent already read.

## Help me make it better

- **Try the headphones question** on your agent and tell me in the comments what it searched for.
- **Install customs** and see what it catches in a normal week.
- **Found a miss or a false alarm?** [Open an issue](https://github.com/HedayatFarahi/customs/issues/new/choose): each one becomes a test.
- **Want to help build it?** There are [issues ready to pick up](https://github.com/HedayatFarahi/customs/contribute): new agents, other languages, labeling searches.

Everything is in the repo, Apache-2.0: [github.com/HedayatFarahi/customs](https://github.com/HedayatFarahi/customs). If customs catches a guess for you, a star helps others find it.

*I wrote this post with help from Claude. The runs, the numbers and customs itself are mine.*
