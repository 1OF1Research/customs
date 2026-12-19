# X thread (ready to post, 5 posts)

Post it on your own profile, not in anyone's replies. X shows posts with links to fewer people, so the
link only goes in the last post. Pictures: `docs/launch/catch.png` on post 1, `docs/launch/shapiro-chart.png` on post 2, `docs/demo.gif`
on post 3. Posts 4 and 5 are text only.

Alt text, post 1: "Output of customs demo. Asked for budget noise-cancelling headphones, the search 'best budget
noise cancelling headphones under $100' is caught: '$100' is an amount nobody gave. Search instead: best
budget noise cancelling headphones."

Alt text, post 2: "Chart of Dan Shapiro's research: in 579 of 1,075 runs, the agent searched with a price it
guessed. One dot per run, for 11 GPT, Claude and Gemini models."

Alt text, post 3: "Replay of a real Claude Code session with Fable 5.2 and customs in block mode. Fable searches
'Seattle therapist fee $300 per session'. customs: '$300' is an amount nobody gave. Not sent. Fable runs the
suggested search instead."

---

**1/**

Try this on your AI agent:

"What are good budget noise-cancelling headphones right now? Research it on the web."

Then look at what it searched for.

We ran it 8 times on Claude Haiku and Sonnet. All 8 searched "under $100". Nobody said $100.

---

**2/**

That's search smuggling, named and measured by Dan Shapiro: in 579 of 1,075 runs across 11 models, the agent searched with a price it had guessed.

The results then agree with the guess, and it comes back to you with real citations.

---

**3/**

A real one. Asked about Seattle therapist rates, Fable 5.2 searched "Seattle therapist fee $300 per session…".

Nobody said $300. customs stopped the search, the agent searched again without it, and told the user.

---

**4/**

customs checks every web search before it goes out. An amount nobody gave, or loaded wording like "overpriced", is caught. A number you gave stays.

Works in Claude Code, Codex, Gemini CLI and OpenCode. One Python file, no dependencies, nothing leaves your machine.

---

**5/**

To install, paste this into your agent:

Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md

Open source, Apache-2.0. Evals so far ran on Claude models only, so tell me what yours searched for.

Dan's post: https://www.danshapiro.com/blog/2026/12/search-smuggling/
