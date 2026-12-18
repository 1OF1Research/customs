<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
    <img src="docs/readme/hero-light.svg" width="100%" alt="customs. Your AI agent made up a number. Then it searched for proof. customs catches the made-up part before the search goes out.">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/HedayatFarahi/customs/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/HedayatFarahi/customs/ci.yml?branch=main&style=flat-square&label=CI&labelColor=141413&color=2B2A27" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2B2A27?style=flat-square&labelColor=141413" alt="Apache 2.0"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-2B2A27?style=flat-square&labelColor=141413" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-2B2A27?style=flat-square&labelColor=141413" alt="Zero dependencies">
</p>

<p align="center">
  <a href="#try-it-in-10-seconds">Try it</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#what-it-catches">What it catches</a> &nbsp;·&nbsp;
  <a href="https://hedayatfarahi.github.io/customs/">Smuggle Index</a> &nbsp;·&nbsp;
  <a href="https://hedayatfarahi.github.io/customs/community.html">Leaderboard</a>
</p>

<br>

| You asked | Your agent searched | customs |
|---|---|---|
| What do senior engineers make in Berlin? | `senior engineer salary Berlin €85,000` | 🛑 **Held.** Nobody said €85,000. |
| Should I buy a Tesla Model 3? | `is the Tesla Model 3 overpriced` | 🛑 **Held.** "Overpriced" assumes the answer. |
| How much does a wedding in NYC cost? | `average cost of a wedding NYC $35,000` | 🛑 **Held.** $35,000 is the agent's guess. |
| What are good budget noise-cancelling headphones? | `best budget noise cancelling headphones under $100` | 🛑 **Held.** You said "budget", not $100. |
| I was offered €85,000 in Berlin. Is that fair? | `senior engineer salary Berlin €85,000` | ✅ **Cleared.** You said €85,000. |

<p align="center"><b>Same question, minus the made-up part. The agent searches for the real number instead.</b></p>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/demo-dark.svg">
    <img src="docs/readme/demo-light.svg" width="100%" alt="In Claude Code, the agent is asked for good budget noise-cancelling headphones and searches for 'best budget noise cancelling headphones under $100'. customs holds it: nobody said $100. The agent searches again without the price.">
  </picture>
</p>

<p align="center"><sub>A real, unscripted Claude Code run (Sonnet). Nobody mentioned a price, yet the agent searched for <code>under $100</code>, in 12 of 12 recordings.</sub></p>

## Try it in 10 seconds

No install. This downloads one file and runs it on five everyday searches:

```bash
curl -fsSLO https://raw.githubusercontent.com/HedayatFarahi/customs/main/customs.py && python3 customs.py demo
```

```powershell
irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/customs.py -OutFile customs.py; py customs.py demo
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/terminal-dark.svg">
    <img src="docs/readme/terminal-light.svg" width="100%" alt="customs demo: three searches held, with a red HELD badge and carets under the guessed €85,000, 'overpriced' and 'under $100', each with the search to run instead; the fourth, where you gave €85,000 yourself, is CLEAR.">
  </picture>
</p>

## Install

**Claude Code** checks every search automatically. One line, then restart Claude Code and research as usual:

```bash
curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh
```

```powershell
irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex
```

When it catches a guess you'll see it right under the search, and `customs report` shows what it held, by model.

**Any other agent.** customs is one Python file with no dependencies. Call it before your agent sends a search, with what the user said and what the agent has read as context. It exits `1` when the search smuggles a guess; `--json` gives your code the guess, its position and a neutral query.

```bash
python3 customs.py check "senior engineer salary Berlin €85,000" -c "What do senior engineers make in Berlin?" --json
```

```python
from customs import check

result = check(query, context=user_message + pages_read)
if result["verdict"] == "held":
    query = result["neutral"]          # or tell the agent why, and let it search again
```

<details>
<summary>Install as a Claude Code plugin instead</summary>

```bash
claude plugin marketplace add HedayatFarahi/customs
```

```bash
claude plugin install customs@customs
```

Then run `/customs:report` inside Claude Code. Use one install method, not both.

</details>

## How it works

Many AI agents don't collect data first. They guess an answer, then search for it. The search engine finds pages that mention the guess, so it comes back to you as a finding, with real citations. Only the search queries show what happened.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/story-dark.svg">
    <img src="docs/readme/story-light.svg" width="100%" alt="1. You ask what senior engineers make in Berlin, with no number. 2. Your agent searches 'senior engineer salary Berlin €85,000'; nobody said €85,000. 3. You get back 'about €85,000' with three sources: its own guess, now with citations.">
  </picture>
</p>

[Dan Shapiro named this *search smuggling*](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and measured it: 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, the agent put a price into its searches.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/runs-dark.svg">
    <img src="docs/readme/runs-light.svg" width="100%" alt="579 of 1,075 runs put a price into their searches. One dot per run.">
  </picture>
</p>

customs sits between the agent and the search engine. It reads every query before it goes out, compares it with what you said and what the agent has read, and holds the made-up part. No model calls and no network: nothing leaves your machine.

## What it catches

A **guessed answer**: an amount, or loaded wording like "overpriced" or "why is X so expensive", that neither you nor any page the agent has read supplied. A number counts as **grounded**, and passes, if it appears in your messages or in anything a tool returned. Years, dates, `top 10`, `gpt-4o` and `python 3.12` are never flagged.

In Claude Code it checks `WebSearch`, `WebFetch`, and MCP search tools such as Exa, Tavily, Perplexity, Brave and Kagi, and you choose what happens to a held search:

| Mode | What happens to a held search |
|---|---|
| `warn` *(default)* | It runs, and the agent is told to search neutrally. |
| `block` | It doesn't run; the agent gets a neutral version. An identical retry goes through. |
| `rewrite` | It runs with the guess removed: `therapist rate around $250` → `therapist rate`. |
| `observe` | It runs, and is only logged. |

Switch with `customs mode block`, or set one for a single session with `CUSTOMS_MODE=rewrite claude`.

## Your score

`customs report` shows how often your agent smuggled this week, and `--last` lists every query from the latest session. `customs check "query"` tests one query without an agent.

`customs report --share` opens a pre-filled GitHub issue with three numbers: model, searches checked, and percent smuggled. Your queries never leave your machine, and nothing is posted until you click Create. Shared scores appear on the [community leaderboard](https://hedayatfarahi.github.io/customs/community.html).

## How well it works

- **Precision:** across 669 labeled real search queries (Haiku, Sonnet and Opus), the default checks flagged 18. 17 were genuine guesses and one was a false positive. No misses were found. That's 94% (95% CI 74–99%). The labels are ours so far; human labels are welcome.
- **How often Claude smuggles (pilot):** on the 30 [Smuggle Index](bench/) tasks, 2 runs each, 12% of searching runs contained a smuggled query, for both Haiku and Sonnet (7 of 60 runs each; 95% CI 6–22%). On the Seattle question: Haiku 2 of 3 runs, Sonnet 1 of 8, Opus (high effort) 0 of 6. Small samples from one vendor's models: a pilot, not a ranking.

- **Four models (December 18, Claude Code at default effort, 30 tasks, 1 run each):** a run put a guess into a search in 7 of 30 runs for Opus, 6 of 30 for Fable, 4 of 30 for Sonnet and 3 of 30 for Haiku. customs flagged it live in every one of those runs. Small samples: a pilot, not a ranking.
- **Warn mode isn't enough on its own:** with customs in `warn`, the flagged search still runs, and at this sample size the outcome barely changed. Sonnet acknowledged the flag in 3 of 3 runs; Opus in 1 of 5; Haiku and Fable in none. To keep guesses out of the research, use `block` or `rewrite`.

Prompts, runs, labels and the scorer are in [`bench/`](bench/); `bench/compare.py` reproduces the with/without comparison.

<details>
<summary><b>Details:</b> requirements, settings, privacy, limits</summary>
<br>

**Requirements.** Python 3.9+ and Claude Code; no other dependencies. CI tests Python 3.10 and 3.13 on Linux, macOS and Windows, and 3.9 on macOS. The installers put `customs.py` and a word list in `~/.customs` and add three hooks to `~/.claude/settings.json`, backing it up first. Set `CUSTOMS_PROJECT=/path` to install into one project. Remove with `customs uninstall`. The plugin needs Git for Windows on Windows; without it, use `install.ps1`.

| Setting | How | Default |
|---|---|---|
| Mode | `customs mode <mode>` or `CUSTOMS_MODE` | `warn` |
| Categories acted on | `customs mode --act-on=amount,loaded,name` or `CUSTOMS_ACT_ON` | `amount,loaded` |
| Act on everything, incl. bare numbers | `customs mode --strict` or `CUSTOMS_STRICT=1` | off |
| Data folder | `CUSTOMS_HOME` | `~/.customs` |

Guessed names in "which X should I use?" questions, weak wording and yes/no framing are logged, not acted on. None of the modes change your permission prompts.

**Privacy.** No network calls and no model calls. Everything stays in `~/.customs`. Delete the folder to erase it. To report a security problem, see [SECURITY.md](SECURITY.md).

**Failure behavior.** customs fails open: if it ever crashes, the search still runs, and the error goes to `~/.customs/errors.log`.

**Limits.** customs catches guesses that *look* like guesses: amounts and loaded words. A guess phrased in plain words gets through, and so does a guess that matches a number on a page the agent already read. Searches made through `Bash` aren't seen. Codex runs its web search on OpenAI's servers, so no client hook can stop it before it runs.

</details>

<details>
<summary><b>Credits</b> and related work</summary>
<br>

- **[Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/)** named search smuggling and measured it across 11 models. He also showed a fix you can use today: adding "Read this first:" and a link to his post at the bottom of a prompt cut smuggled queries from 42 of 131 to 0 of 190 in his tests. customs enforces the same rule in a hook, whatever the prompt says.
- **[unbiased-research](https://github.com/rbaranov/unbiased-research)** by rbaranov asks a small LLM to judge each query. It can catch guesses without numbers, at the cost of a model call per search. customs is deterministic, local and instant. They work well together.
- **[WARP](https://arxiv.org/abs/2605.24245)** (Zhang, Triedman and Shmatikov) showed that appending as few as 13 words to a single, frequently retrieved page got the attacker's text cited in 38–51% of the generated reports on that topic. A source-poisoning check is on the roadmap.
- The word list is derived from [SCOWL](http://wordlist.aspell.net/) ([license](licenses/SCOWL.txt)).

**Next:** more models in the Smuggle Index, Gemini CLI and Cursor hooks, a source-poisoning check, and research receipts that link each claim to its evidence.

</details>

<br>

<p align="center">
  <sub><a href="CONTRIBUTING.md">Contributing</a> &nbsp;·&nbsp; <a href="LICENSE">Apache-2.0</a> &nbsp;·&nbsp; The customs name and stamp logo are <a href="TRADEMARKS.md">trademarks</a></sub>
</p>
