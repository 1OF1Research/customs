# LinkedIn post (ready to post)

Attach `docs/demo.gif`, or `docs/launch/catch.png` for a still.

---

Ask your AI agent: "What are good budget noise-cancelling headphones right now? Research it on the web."

Then look at what it searched for.

We ran that 8 times on Claude Haiku and Sonnet. All 8 searched "under $100". Nobody said $100.

A search like that finds pages that agree with the guess, and the guess comes back to you as a finding, with real citations. Dan Shapiro named this "search smuggling" and measured it: in 579 of 1,075 runs across 11 models, the agent searched with a price it had guessed. His post is worth reading in full: https://www.danshapiro.com/blog/2026/12/search-smuggling/

So I built customs, an open-source check that reads every web search before it goes out. An amount nobody gave, or loaded wording like "overpriced", is caught, and the agent searches again without it. A number you gave stays.

- Works in Claude Code, Codex, Gemini CLI and OpenCode. To install, paste one sentence into your agent.
- One Python file, no dependencies, no model calls. Nothing leaves your machine.
- Apache-2.0, with the runs and labels in the repo.

It's a pilot: 94% precision (17 of 18) on 669 labeled real queries, and evals so far ran on Claude models only. If you build agents that search the web, I'd like to hear where it helps and where it gets in the way.

https://github.com/HedayatFarahi/customs
