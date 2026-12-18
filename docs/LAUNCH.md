# Launch kit

## Before launch (only the repo owner can do these)

1. Merge `claude/sleepy-ritchie-f2c3fj` into `main` and make the repository **public**. The install one-liners and `claude plugin marketplace add` only work after that.
2. Settings → General: description "Stop your AI agent from searching for its own guess", topics `claude-code`, `ai-agents`, `llm`, `search`, `hooks`, `research`, `evals`. Upload `docs/social.png` as the social preview.
3. Settings → Pages: deploy from `main`, folder `/docs`. The Smuggle Index page is `docs/index.html`.
4. Check the facts we couldn't reach from here against [Shapiro's post](https://www.danshapiro.com/blog/2026/12/search-smuggling/): the Seattle therapist question, $447 vs $274, 1,075 runs, 11 models, 79% at the highest setting, and his prompt fix (42/131 → 0/190).
5. Install it once yourself on Windows with `install.ps1`, run a research question in Claude Code, and run `blindfold report`.
6. Post on a weekday morning, US Eastern time, and stay in the thread for the first few hours.

## Show HN

**Title:** Show HN: Blindfold – stop AI agents from searching for their own guesses

**Text:**

Dan Shapiro recently showed that research agents often guess the answer first and then search for the guess (e.g. "therapist rate around $250"), so the search engine "confirms" it. He called it search smuggling. Checking citations doesn't catch it, because the cited pages really do say $250. Only the queries show it.

Blindfold is a small open-source hook for Claude Code that reads every web search before it runs. It flags a query when it contains an amount (or loaded wording like "overpriced") that neither you nor any page the agent has already read supplied. It can warn the agent, block the search, or rewrite it neutrally. It's one Python file plus a word list: no model calls, no network, about 50 ms per search. It works on Windows, macOS and Linux.

Things we learned building it:

- In a pilot on 30 research tasks, 12% of Claude Code runs (Haiku and Sonnet) smuggled a guess. That's less than in Shapiro's study, and it's often subtle. Asked for "budget noise-cancelling headphones", Sonnet decided on its own that budget meant "under $100" and searched for that, in 9 of 9 recordings.
- Most naive detectors drown in false positives: occupation codes like 21-1013, "top 5%" when the user said "95th percentile", product names in "which X" questions. On 669 labeled real queries, the default checks are 94% precise (17/18) with no misses found. The labels are in the repo.

We're building the Smuggle Index next: the same tasks across Claude, GPT, Gemini and open models, with every query published so anyone can re-score it.

Repo: https://github.com/hedayat-farahi786/blindfold

## Reply in Shapiro's HN thread

Thanks for naming this. We turned your definition into a deterministic Claude Code hook. It checks each search query for amounts that neither the user nor any page the agent had already read supplied, then warns, blocks, or rewrites. A prompt line helps, but a hook enforces the rule whatever the model does. Code, and 669 labeled real queries: https://github.com/hedayat-farahi786/blindfold

## Short post (X / LinkedIn)

Your AI agent may be searching for its own guess.

Asked for "budget noise-cancelling headphones", it searched "under $100". Nobody said $100.

Blindfold is an open-source hook that blocks guessed answers in Claude Code's web searches. It runs locally, makes no model calls, and works on Windows, macOS and Linux.

github.com/hedayat-farahi786/blindfold (h/t @danshapiro for naming "search smuggling")
