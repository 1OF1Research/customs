# Reddit post (draft, r/LocalLLaMA or r/ClaudeAI)

Draft only. Read each subreddit's self-promotion rules first and follow them. Post as a text post with
the GIF or a screenshot of `docs/readme/session-dark.svg`. For r/LocalLLaMA, keep the paragraph about
open models; for r/ClaudeAI you can drop it. Check every number against docs/LAUNCH.md section 4.

---

**Title:** A small local check that catches when an agent puts its own guess into a web search (evals are Claude-only so far)

**Body:**

Dan Shapiro wrote up a failure mode he named "search smuggling": a research agent guesses the answer, then searches for the guess, so the results "confirm" it with real citations. He measured it across 11 models, 25 runs at each of four thinking levels; in 579 of the 1,075 runs the agent put a price into its searches. His post: https://www.danshapiro.com/blog/2026/12/search-smuggling/

I built customs to catch the obvious cases before the search goes out. A real example from Claude Code with Fable 5.2 on Dec 18. Asked what hourly rate would put a Seattle therapist at the 95th percentile, it searched:

    Seattle therapist fee $300 per session psychologist private pay highest rates

customs, in block mode:

    customs: "$300" is an amount nobody gave
    Not sent. Search instead: Seattle therapist fee per session psychologist private pay highest rates

Fable ran the suggested search, and its answer said: "customs stopped the $300 I added to one search query, so I searched without it."

How it works: it compares each query with what the user said and what the agent has already read. Amounts nobody gave and loaded wording ("is the Tesla Model 3 overpriced") are caught. A number the user gave, or one from a page the agent read, was given, so it stays. Years, "top 10", model names and version numbers are left alone. It's one Python file with zero dependencies, no model calls and no network; nothing leaves your machine.

Honest limits:

- Evals so far ran on Claude models only (Haiku, Sonnet, Opus, Fable). It's a pilot: 94% precision (17 of 18 caught searches were genuine guesses) on 669 labeled real queries, with our own labels so far. Human labels welcome.
- It only catches guesses that look like guesses: amounts and loaded words. A guess in plain words gets through, and so does a guess that matches a number on a page the agent already read.
- Only Claude Code has a built-in hook. Any other agent has to call it before each search (`customs check --json "<query>" -c "<context>"`, or `from customs import check` in Python). Codex runs its web search on OpenAI's servers, so a client hook can't stop it.
- In warn mode (the search still runs, the agent is told) the outcome barely changed at our sample size. Block or rewrite mode is what actually stops the guess.

For open models: the benchmark has an OpenRouter harness in `bench/` that hasn't been run yet. If you run agents on open models and can try it, or just wire `check()` into your own agent loop, I'd really like to know what it catches and what it gets wrong.

Try it without installing anything:

    curl -fsSLO https://raw.githubusercontent.com/HedayatFarahi/customs/main/customs.py && python3 customs.py demo

Repo (Apache-2.0, with runs, labels and the scorer): https://github.com/HedayatFarahi/customs
