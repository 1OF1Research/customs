# OpenCode Discord post (ready to paste)

Join at https://opencode.ai/discord, read the pinned rules, and post once in the channel for sharing projects
or plugins. Copy everything between the lines. Discord shows the `diff` box with the guessed search in red, and
turns the repo link into a GitHub card; the `<...>` around Shapiro's link stops a second card.

---

**customs: stops your AI agent from searching for prices you never gave**
Works in OpenCode (as a plugin), Claude Code, Codex, Gemini CLI and Grok Build.

I asked Claude Code (Fable 5.2) for budget noise-cancelling headphones, then looked at what it **searched for**:
```diff
    ● Web Search("best budget noise-cancelling headphones December 2026")
-   ● Web Search("best cheap noise cancelling headphones under $100 2026 tested review")
    ● Web Search("rtings best budget noise cancelling headphones 2026")
```
**I never said $100.** All 16 of my runs on this question, across four Claude models, did the same. Dan Shapiro found it in 579 of 1,075 runs across 11 models from OpenAI, Anthropic and Google: <https://www.danshapiro.com/blog/2026/12/search-smuggling/>

**customs** checks every `websearch` and `webfetch` before it goes out. A price nobody gave, or wording that assumes the answer, gets stopped, and the agent searches again without it. Numbers you gave stay. One Python file, no dependencies, nothing leaves your machine.

**Install:** paste this into OpenCode, then restart it:
`Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md`

It's a pilot (evals so far on Claude models only), so misses and false alarms from OpenCode users are the most useful feedback.

**Want to help build it?** I'm looking for contributors. There are issues ready to pick up: new agents, catching loaded words in other languages, and hand-labeling real searches to check the numbers: <https://github.com/HedayatFarahi/customs/contribute>
Repo: https://github.com/HedayatFarahi/customs

---
