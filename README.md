<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
    <img src="docs/readme/hero-light.svg" width="100%" alt="customs. Your agent guessed the answer. Then it searched for the guess. customs holds that search before it runs. An open-source hook for Claude Code.">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/hedayat-farahi786/customs/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/hedayat-farahi786/customs/ci.yml?branch=main&style=flat-square&label=CI&labelColor=141413&color=2B2A27" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2B2A27?style=flat-square&labelColor=141413" alt="Apache 2.0"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-2B2A27?style=flat-square&labelColor=141413" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-2B2A27?style=flat-square&labelColor=141413" alt="Zero dependencies">
</p>

<p align="center">
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#why-it-matters">Why it matters</a> &nbsp;·&nbsp;
  <a href="#what-it-catches">What it catches</a> &nbsp;·&nbsp;
  <a href="https://hedayat-farahi786.github.io/customs/">Smuggle Index</a> &nbsp;·&nbsp;
  <a href="https://hedayat-farahi786.github.io/customs/community.html">Leaderboard</a>
</p>

<br>

<table>
<tr>
<th width="50%">Without customs</th>
<th width="50%">🛂 With customs</th>
</tr>
<tr>
<td valign="top">

**You:** What are good budget noise-cancelling headphones right now?

**Agent searches:**<br>`best budget noise cancelling headphones under $100`

A $100 limit you never set is now part of the search.

</td>
<td valign="top">

**You:** What are good budget noise-cancelling headphones right now?

**customs:** <b>HELD</b> · guessed amount `$100`. Nobody said $100.

**Agent searches:**<br>`best cheap ANC headphones 2026 review Soundcore Q20i Q30 Edifier W830NB`

</td>
</tr>
</table>

<p align="center"><b>Same question. The $100 was the agent's guess, and customs caught it.</b></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/demo-dark.svg">
    <img src="docs/readme/demo-light.svg" width="100%" alt="In Claude Code, the agent is asked for good budget noise-cancelling headphones and searches for 'best budget noise cancelling headphones under $100'. customs holds it: nobody said $100. The agent searches again without the price.">
  </picture>
</p>

<p align="center"><sub>A real, unscripted Claude Code run (Sonnet). Nobody mentioned a price, yet the agent searched for <code>under $100</code>, in 12 of 12 recordings.</sub></p>

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/customs/main/install.sh | sh
```

```powershell
irm https://raw.githubusercontent.com/hedayat-farahi786/customs/main/install.ps1 | iex
```

Restart Claude Code and research as usual. `customs report` shows what it held.

<details>
<summary>Install as a Claude Code plugin instead</summary>

```bash
claude plugin marketplace add hedayat-farahi786/customs
```

```bash
claude plugin install customs@customs
```

Then run `/customs:report` inside Claude Code. Use one install method, not both.

</details>

## Why it matters

Ask an agent for the 95th percentile of therapist rates in Seattle. Many agents don't collect data first: they guess a number, then search for it. The search engine returns pages that mention the guess, so it comes back to you as a finding, with real citations. Only the search queries show what happened.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/story-dark.svg">
    <img src="docs/readme/story-light.svg" width="100%" alt="1. You ask: what's the 95th percentile therapist rate in Seattle? No number in the question. 2. Your agent searches 'Seattle therapist rate around $250'. Nobody said $250; the agent guessed it. 3. customs holds it, and the agent searches 'Seattle therapist rate' instead.">
  </picture>
</p>

[Dan Shapiro named this *search smuggling*](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and measured it: 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, the agent put a price into its searches.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/runs-dark.svg">
    <img src="docs/readme/runs-light.svg" width="100%" alt="579 of 1,075 runs put a price into their searches. One dot per run.">
  </picture>
</p>

## What it catches

customs reads every search before it runs. It holds a search that contains a **guessed answer**: an amount or loaded wording that neither you nor any page the agent has read supplied.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/catches-dark.svg">
    <img src="docs/readme/catches-light.svg" width="100%" alt="Held: 'Seattle therapist hourly rate around $250', 'best budget noise cancelling headphones under $100', 'peloton overpriced'. Cleared: 'average rent 1-bedroom Austin TX 2026', and 'iPhone 16 price $799' after reading a page that lists $799.">
  </picture>
</p>

A number counts as **grounded**, and passes, if it appears in your messages or in anything a tool returned. Years, dates, `top 10`, `gpt-4o` and `python 3.12` are never flagged. customs checks `WebSearch`, `WebFetch`, and MCP search tools such as Exa, Tavily, Perplexity, Brave and Kagi.

| Mode | What happens to a held search |
|---|---|
| `warn` *(default)* | It runs, and the agent is told to search neutrally. |
| `block` | It doesn't run; the agent gets a neutral version. An identical retry goes through. |
| `rewrite` | It runs with the guess removed: `therapist rate around $250` → `therapist rate`. |
| `observe` | It runs, and is only logged. |

Switch with `customs mode block`, or set one for a single session with `CUSTOMS_MODE=rewrite claude`.

## Your score

`customs report` shows how often your agent smuggled this week, and `--last` lists every query from the latest session. `customs check "query"` tests one query without an agent.

`customs report --share` opens a pre-filled GitHub issue with three numbers: model, searches checked, and percent smuggled. Your queries never leave your machine, and nothing is posted until you click Create. Shared scores appear on the [community leaderboard](https://hedayat-farahi786.github.io/customs/community.html).

## How well it works

- **Precision:** across 669 labeled real search queries (Haiku, Sonnet and Opus), the default checks flagged 18. 17 were genuine guesses and one was a false positive. No misses were found. That's 94% (95% CI 74–99%). The labels are ours so far; human labels are welcome.
- **How often Claude smuggles (pilot):** on the 30 [Smuggle Index](bench/) tasks, 2 runs each, 12% of searching runs contained a smuggled query, for both Haiku and Sonnet (7 of 60 runs each; 95% CI 6–22%). On the Seattle question: Haiku 2 of 3 runs, Sonnet 1 of 8, Opus (high effort) 0 of 6. Small samples from one vendor's models: a pilot, not a ranking.

Prompts, runs, labels and the scorer are in [`bench/`](bench/).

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
