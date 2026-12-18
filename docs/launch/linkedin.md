# LinkedIn post (draft)

Draft only. Attach `docs/demo.gif` (or `docs/social.png` if you'd rather post a still). Put the repo
link in the post itself; check every number against docs/LAUNCH.md section 4 on the day.

---

Your AI agent made up a number. Then it searched for proof.

In a real Claude Code run on December 18, Fable 5.2 was asked what hourly rate would put a therapist in Seattle at the 95th percentile of what therapists there charge. One of its searches was:

"Seattle therapist fee $300 per session psychologist private pay highest rates"

Nobody said $300. A search like that finds pages that mention $300, and the guess comes back as a finding, with real citations.

Dan Shapiro named this "search smuggling" and measured it: across 11 models and 1,075 runs, 579 runs put a price into their searches. His post is worth reading in full: https://www.danshapiro.com/blog/2026/12/search-smuggling/

I built customs to catch it. It reads every search query before it goes out and compares it with what the user said and what the agent has read. An amount nobody gave, or loaded wording like "overpriced", is caught; a number the user gave was given, so it stays. In that run, customs was in block mode: the search wasn't sent, Fable ran the suggested search without the $300, and its answer said so.

What it is:
- One Python file, zero dependencies, no model calls, no network. Nothing leaves your machine.
- A built-in hook for Claude Code; any other agent can call it before each search.
- Open source under Apache-2.0, with the runs, labels and scorer in the repo.

What it isn't, yet: a ranking. Our results are a pilot. 94% precision (17 of 18 caught searches were genuine guesses) on 669 labeled real queries, and evals so far ran on Claude models only. A guess phrased in plain words still gets through.

If you build agents that search the web, I'd love to hear where it helps and where it gets in the way.

https://github.com/HedayatFarahi/customs
