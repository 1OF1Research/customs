# Reddit posts (ready to post)

Read each subreddit's rules on self-promotion first. Post as a text post and add `docs/launch/catch.png`
if the subreddit allows images. Post all three on the same day, about 3 hours apart, so Reddit's spam filter doesn't flag the same
link posted many times at once. Answer comments.

- r/ClaudeAI and r/ClaudeCode: the post below as it is.
- r/LocalLLaMA: change the title to "Agents search for their own guesses. A small local check that catches it,
  evals on Claude only so far: who can test open models?" and keep the last paragraph.

---

**Title:** Ask Claude for budget headphones, then look at what it searches for. In 8 of 8 of our runs it added "under $100" on its own

**Body:**

Try it: ask your agent "What are good budget noise-cancelling headphones right now? Research it on the web." and look at its web searches. We ran it 4 times each on Haiku and Sonnet in Claude Code. All 8 runs searched with "under $100". Nobody said $100.

Dan Shapiro named this "search smuggling" and measured it across 11 models: in 579 of 1,075 runs, the agent put a price it had guessed into its searches. The results then agree with the guess, and it comes back as a finding with real citations. His post: https://www.danshapiro.com/blog/2026/12/search-smuggling/

I built customs to catch it before the search goes out. A real example, Claude Code with Fable 5.2: asked what hourly rate puts a Seattle therapist at the 95th percentile, it searched `Seattle therapist fee $300 per session psychologist private pay highest rates`. customs, in block mode:

    customs: "$300" is an amount nobody gave
    Not sent. Search instead: Seattle therapist fee per session psychologist private pay highest rates

Fable ran the suggested search, and its answer said: "customs stopped the $300 I added to one search query, so I searched without it."

How it works: it compares each query with what the user said and what the agent has read. Amounts nobody gave and loaded wording ("is the Tesla Model 3 overpriced") are caught. A number the user gave, or one from a page the agent read, stays. One Python file, no dependencies, no model calls, nothing leaves your machine.

Install: paste this into Claude Code, Codex, Gemini CLI or OpenCode:

    Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md

Honest limits:

- It's a pilot. 94% precision (17 of 18 caught searches were genuine guesses) on 669 labeled real queries, with our own labels so far. Evals so far ran on Claude models only.
- It catches guesses that look like guesses: amounts and loaded words. A guess in plain words gets through.
- In warn mode the search still runs and the agent is told; block mode is what actually stops it.

For open models: the benchmark has an OpenRouter harness in `bench/` that hasn't been run yet. If you can run it, or wire `from customs import check` into your own agent, I'd like to know what it catches and what it gets wrong.

Repo (Apache-2.0, with the runs and labels): https://github.com/HedayatFarahi/customs
