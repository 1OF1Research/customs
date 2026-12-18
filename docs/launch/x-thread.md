# X / Twitter thread (draft, 6 posts)

Draft only. Check every number against docs/LAUNCH.md section 4 on the day. Tag Dan Shapiro only
with a handle you have confirmed is his.

Attach `docs/demo.gif` to post 1. Alt text:
"Replay of a real Claude Code session with Fable 5.2 and customs in block mode. Fable searches 'Seattle
therapist fee $300 per session psychologist private pay highest rates'. customs: '$300' is an amount nobody
gave. Not sent. Fable runs the suggested search instead. Then the output of customs demo: three searches
caught, one cleared."

---

**1/**

Your AI agent may search for its own guess.

Asked what hourly rate puts a Seattle therapist at the 95th percentile, Fable 5.2 searched:

"Seattle therapist fee $300 per session psychologist private pay highest rates"

Nobody said $300. customs caught it before it went out.

---

**2/**

Dan Shapiro named this "search smuggling" and measured it: 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, the agent put a price into its searches.

Then the guess comes back with real citations.

https://www.danshapiro.com/blog/2026/12/search-smuggling/

---

**3/**

customs reads every query before it goes out and compares it with what you said and what the agent has read.

An amount nobody gave: caught. Loaded wording ("overpriced"): caught. A number you or a page it read gave: was given, so it stays.

No model calls, no network.

---

**4/**

In that run (Claude Code, block mode) the search wasn't sent. Fable got the search to run instead, ran it, and its answer said:

"customs stopped the $300 I added to one search query, so I searched without it."

---

**5/**

Works with any agent: one Python file, zero dependencies. Claude Code gets a built-in hook; any other agent calls customs check before each search.

A pilot, not a ranking: 94% precision (17 of 18) on 669 labeled real queries. Evals so far ran on Claude models only.

---

**6/**

Try it in 10 seconds, no install:

curl -fsSLO https://raw.githubusercontent.com/HedayatFarahi/customs/main/customs.py && python3 customs.py demo

Code, runs, labels and the scorer, Apache-2.0:
https://github.com/HedayatFarahi/customs
