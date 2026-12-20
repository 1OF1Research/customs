# OpenCode Discord post (ready to paste)

Join at https://opencode.ai/discord and post once in #community-projects (the rules say personal projects go
there). Copy everything between the lines, and attach `docs/launch/session.gif` to the same message: Discord shows it
under the text. The search is a quote with the price in bold, which reads well on phones too
(Discord's phone app doesn't colour `diff` boxes). The `<...>` around both links stops Discord's preview cards, which made the end of the post look like an ad.

---

**I made customs, a free open source tool that stops your AI agent from searching for prices you never gave.**
Works in OpenCode (as a plugin), Claude Code, Codex, Gemini CLI and Grok Build.

I tested Claude Code (Fable 5.2):
> **I asked:** What are good budget noise-cancelling headphones right now? Research it on the web.
> **It searched:** best cheap noise cancelling headphones __**under $100**__ 2026 tested review

**I never said $100.** All 16 of my runs on this question, across four Claude models, did the same. Dan Shapiro found it in 579 of 1,075 runs across 11 models from OpenAI, Anthropic and Google: [his research](<https://www.danshapiro.com/blog/2026/12/search-smuggling/>)

**customs** checks every web search and page fetch before it goes out. A price nobody gave, or wording that assumes the answer, gets stopped, and the agent searches again without it. Numbers you gave stay. One Python file, no dependencies, nothing leaves your machine.

**Install:** paste this into OpenCode, then restart it:
```
Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md
```

It's a pilot (evals so far on Claude models only), so misses and false alarms from OpenCode users are the most useful feedback.

**Want to help grow it?** I'm looking for contributors. Jump in, whether that's an idea, a fix or support for a new agent.
Repo: [github.com/HedayatFarahi/customs](<https://github.com/HedayatFarahi/customs>)

Here it is catching a guess live, in a real Claude Code session 👇

---
