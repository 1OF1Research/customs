# GitHub Discussions, Show and tell (draft)

Draft only. Post it yourself once Discussions is on and the repo is public.

---

**Title:** customs: catches guesses in your AI agent's web searches

Agents sometimes guess an answer and then search for it, so the guess comes back with citations. [Dan Shapiro named this search smuggling](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and measured it across 11 models.

customs checks each search query before it goes out. In a real Claude Code session with Fable 5.2 (Dec 18, block mode), asked for the 95th-percentile therapist rate in Seattle, the agent searched `Seattle therapist fee $300 per session psychologist private pay highest rates`. customs: "$300" is an amount nobody gave. Not sent. Fable ran the suggested search instead and said so in its answer.

- One Python file, zero dependencies, no model calls, no network.
- Built-in hook for Claude Code (`customs install`); any other agent calls `customs check --json` or `from customs import check`.
- A pilot: 94% precision (17 of 18) on 669 labeled real queries. Evals so far ran on Claude models only.

Try it: `python3 customs.py demo`. Repo: https://github.com/HedayatFarahi/customs

Feedback on false positives and misses is the most useful thing you can send.
