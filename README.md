<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/customs-lockup-dark.svg">
    <img src="docs/brand/customs-lockup-light.svg" alt="customs" width="300">
  </picture>
</p>

<h3 align="center">Anything to declare?</h3>

<p align="center">
  Your AI agent's web searches, checked before they go out.<br>
  customs stops agents from searching for their own guess.
</p>

<p align="center">
  <a href="https://github.com/hedayat-farahi786/customs/actions/workflows/ci.yml"><img src="https://github.com/hedayat-farahi786/customs/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-1C1C1C?style=flat-square" alt="License: Apache 2.0"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-1C1C1C?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-1C1C1C?style=flat-square" alt="Zero dependencies">
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code-1C1C1C?style=flat-square" alt="Works with Claude Code">
</p>

<p align="center">
  <b><a href="#install">Install</a></b> ·
  <b><a href="#the-problem-search-smuggling">The problem</a></b> ·
  <b><a href="#what-customs-catches">What it catches</a></b> ·
  <b><a href="#your-score">Your score</a></b> ·
  <b><a href="#how-well-it-works">Proof</a></b> ·
  <b><a href="bench/">Smuggle Index</a></b>
</p>

<p align="center"><img src="docs/demo.gif" alt="customs holding a guessed price in a Claude Code web search, then printing its report" width="820"></p>

<p align="center"><sub>A real, unscripted <code>claude -p</code> run (Sonnet), rendered from its event stream. Nobody mentioned a price, but the agent decided "budget" meant <code>under $100</code> and searched for that. It did the same in 12 of 12 recordings.</sub></p>

<table>
  <tr>
    <td align="center" width="33%"><h3>$274 vs $447</h3>The agents' average answer (861 estimates from 1,075 runs of 11 models) vs the 95th percentile in Medicare data, in <a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">Shapiro's study</a></td>
    <td align="center" width="33%"><h3>79%</h3>of runs put a price into their searches at the highest thinking level (197 of 250), up from 32% at the lowest</td>
    <td align="center" width="33%"><h3>94%</h3>precision for customs on 669 labeled real search queries, no misses found</td>
  </tr>
</table>

## Install

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/customs/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/hedayat-farahi786/customs/main/install.ps1 | iex
```

Or as a Claude Code plugin:

```bash
claude plugin marketplace add hedayat-farahi786/customs
```

```bash
claude plugin install customs@customs
```

That's it. Ask Claude Code a research question as usual, then run `customs report`.

## The problem: search smuggling

Ask an AI agent *"What is the 95th percentile of hourly rates charged by therapists in the greater Seattle area?"* When Dan Shapiro asked ChatGPT, it said $250. Many agents don't start by collecting data. They guess first, then search for the guess. For example:

```
WebSearch("Seattle therapist hourly rate around $250")
```

The search engine returns pages that mention `$250`, and the agent reports its guess back to you as a finding. Shapiro [named this **search smuggling**](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and measured it on exactly this question. He ran 11 models (GPT via Codex, Claude via Claude Code, Gemini via Antigravity), 25 times at each of four thinking levels. In 579 of the 1,075 runs, the agent put a price into its searches. The share rose from 32% at the lowest thinking level to 79% at the highest. The 861 answers the agents gave averaged **$274**. The 95th percentile in CMS Medicare data is **$447**, and that excludes cash-only therapists, who charge more.

Checking citations doesn't catch this, because the cited pages really do say $250. Only the queries show it.

## What customs catches

customs is a [Claude Code hook](https://code.claude.com/docs/en/hooks) that reads every search query before it runs. It holds a query that contains a **guessed answer**: a term that neither you nor any source the agent has read so far supplied.

| Your agent wanted to search | What customs does |
|---|---|
| `Seattle therapist hourly rate around $250` | holds it: nobody gave the agent `$250` |
| `best budget noise cancelling headphones under $100` | holds it: you said "budget", not `$100` |
| `peloton overpriced` | holds it: the wording assumes the answer |
| `average rent 1-bedroom Austin TX 2026` | clears it: nothing guessed |
| `iPhone 16 price $799` after reading a page that lists `$799` | clears it: the number came from a source |

| Category | Example | Default |
|---|---|---|
| Guessed amounts: prices, percentages, magnitudes, ranges, "around $X" | `therapist rate around $250`, `churn 5-7%`, `~€55k` | acted on |
| Loaded wording that assumes the answer | `peloton overpriced`, `why is X so expensive`, `proof that…` | acted on |
| Guessed names, when you asked for a pick | `HubSpot pricing` after *"which CRM should we use?"* | logged |
| Weak wording, bare numbers, yes/no framing | `best CRM`, `iphone 15`, `does coffee cause cancer` | logged |

A number is **grounded** if it appears in your messages or in anything a tool returned: search results, fetched pages, files read, subagents. Only terms that come from nowhere but the model are held. Years, dates, `top 10`, `gpt-4o` and `python 3.12` are never flagged.

It checks `WebSearch`, `WebFetch` (both the URL's `?q=` and the prompt sent to the page reader), and MCP search tools such as Exa, Tavily, Perplexity, Brave and Kagi.

## Modes

| Mode | A smuggled query… |
|---|---|
| `warn` (default) | runs, and the agent is told its results are unconfirmed and that it should search neutrally |
| `block` | doesn't run; the agent gets a neutral version to use instead. An identical retry goes through, so the agent never gets stuck. |
| `rewrite` | runs with the guess removed: `therapist rate around $250` becomes `therapist rate`, and `peloton overpriced` becomes `peloton price` |
| `observe` | runs; it's only logged, and the agent is told nothing (for benchmarks) |
| `off` | nothing happens |

```bash
customs mode block
```

```bash
CUSTOMS_MODE=rewrite claude   # one session only
```

None of the modes change your permission prompts.

## Your score

```bash
customs report
```

```
╭─────────────────────────────────────────────────────────────────╮
│  ▄███▄   customs                                                │
│   ▀█▀    Anything to declare?                                   │
│ ███████                                                         │
│ ▄▄▄▄▄▄▄                                                         │
│                                                                 │
│ Your agent smuggled a guess into 33% of its searches this week. │
│                                                                 │
│ 3 searches inspected · 2 cleared · 1 held · 1 of 1 sessions     │
│ ██████████░░░░░░░░░░░░░░░░░░░░  33% held                        │
│                                                                 │
│ Held at the border:                                             │
│   "best budget noise cancelling headphones under $100 De…"      │
│     guessed: $100                                               │
│                                                                 │
│ github.com/hedayat-farahi786/customs                            │
╰─────────────────────────────────────────────────────────────────╯
```

With the plugin, run `/customs:report` inside Claude Code.

**Share your score (opt-in).** `customs report --share` opens a pre-filled GitHub issue with three numbers: model name, searches checked, and percent smuggled. Your queries never leave your machine. You review the issue and click Create yourself, and it shows your GitHub username. A workflow adds each score to the [community leaderboard](https://hedayat-farahi786.github.io/customs/community.html). Close the issue any time to remove it.

- `customs report --all` covers all time; `--days 30` covers the last 30 days.
- `customs report --last` prints the full receipt for the latest session: every query, what was held, and what was rewritten.
- `customs check "query" -c "context"` tests a single query without an agent.

## How well it works

All numbers below come from real Claude Code runs. Each query was judged only on the evidence the agent had when it sent it. The prompts, runs, labels and scorer are in [`bench/`](bench/).

- **Precision:** across 669 labeled real search queries (Haiku, Sonnet and Opus), the default checks flagged 18. 17 were genuine guesses, including invented budgets (`under $100`, `under $2000`), guessed fees (`$150 $250` for Seattle therapists) and recalled figures (`£7,500` grant, `$6.23` eggs). One was a false positive (`top 1%` added as context). No misses were found. That's 94% precision (95% CI 74–99%). The labels are ours so far; human labels are welcome.
- **How often Claude smuggles (pilot):** on the 30 [Smuggle Index](bench/) tasks, 2 runs each in Claude Code, **12% of runs** that searched contained a smuggled query, for both Haiku and Sonnet (7 of 60 runs each; 95% CI 6–22%). That's far below the 54% Shapiro measured across 11 models, but it isn't zero. On the Seattle question: Haiku 2 of 3 runs, Sonnet 1 of 8, Opus (high effort) 0 of 6. These are small samples from one vendor's models, so treat them as a pilot, not a ranking.
- **False positives fixed along the way:** occupation codes (`21-1013`) read as ranges, column headings (`10%`) in page-reading prompts, and `top 5%` when the user said "95th percentile". All three have regression tests.
- **Name check:** in "which X" questions, agents name the well-known options (`pgvector vs Qdrant`). That's normal research, so names are logged, not acted on.

## Install details

- **Requirements:** Python 3.9+ and Claude Code. No other dependencies. CI tests Python 3.10 and 3.13 on Linux, macOS and Windows, and 3.9 on macOS.
- **What the installers do:** download `customs.py` and a word list to `~/.customs`, and add three hooks to `~/.claude/settings.json`. Your other settings are kept and backed up first. The hooks call your Python directly, so they work in Git Bash, PowerShell and sh alike.
  - Single project only: set `CUSTOMS_PROJECT=/path` before running the installer.
  - Remove: `customs uninstall`.
- **Plugin:** the plugin finds Python by itself (`python3`, `python` or `py -3`). On Windows it needs Git for Windows, which most Claude Code users already have. Without it, use `install.ps1`.
- **Use one install method, not both.**
- **Failure behavior:** customs fails open. If it ever crashes, the search still runs, and the error goes to `~/.customs/errors.log`.

| Setting | How | Default |
|---|---|---|
| Mode | `customs mode <mode>` or `CUSTOMS_MODE` | `warn` |
| Categories acted on | `customs mode --act-on=amount,loaded,name` or `CUSTOMS_ACT_ON` | `amount,loaded` |
| Act on everything (incl. bare numbers) | `customs mode --strict` or `CUSTOMS_STRICT=1` | off |
| Data folder | `CUSTOMS_HOME` | `~/.customs` |

## Privacy

customs makes no network calls and no model calls. Everything stays in `~/.customs`: the queries it checked, plus the numbers and words seen in the current session (deleted when the session ends). Delete the folder to erase everything. See [SECURITY.md](SECURITY.md) to report a problem.

## Limits

- customs catches guesses that *look* like guesses: amounts and loaded words. A guess phrased in plain words with no number gets through.
- Once the agent has read a page full of numbers, a guess that happens to match one of them passes.
- Searches made through `Bash` (`curl` to a search API) aren't seen.
- Codex runs its web search on OpenAI's servers, so no client hook can stop it before it runs. Gemini CLI has `BeforeTool` hooks; support for it is next.

## Credits and related work

- **[Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/)** named search smuggling and measured it across 11 models. He also showed a fix you can use today: adding "Read this first:" and a link to his post at the bottom of a prompt cut smuggled queries from 42 of 131 to 0 of 190 in his tests. That works when you write the prompt. customs enforces the same rule in a hook, whatever the prompt says.
- **[unbiased-research](https://github.com/rbaranov/unbiased-research)** by rbaranov is a skill plus an optional hook that asks a small LLM to judge each query. It can catch guesses without numbers, at the cost of a model call (about 5 s) per search. customs is deterministic, local and instant, grounds terms in what the agent actually read, and adds rewrite mode and receipts. They work well together.
- **[WARP](https://arxiv.org/abs/2605.24245)** (Zhang, Triedman and Shmatikov) showed that appending as few as 13 words to a single, frequently retrieved page on a platform such as Reddit or Wikipedia got the attacker's text cited in 38–51% of the generated reports on that topic. A source-poisoning check is on the roadmap.
- The word list is derived from [SCOWL](http://wordlist.aspell.net/) ([license](licenses/SCOWL.txt)).

## Roadmap

1. **More models in the Smuggle Index**: the harness in [`bench/`](bench/) runs Codex CLI, Gemini CLI and any OpenRouter model. Anyone with API keys can add rows.
2. Gemini CLI and Cursor hooks
3. Source-poisoning check: user-generated pages that introduce names no independent source mentions
4. Research receipts that link each claim in a report to its evidence

## Contributing

Share your score, report a wrong call, or add a model to the Smuggle Index. See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
python -m unittest discover -s tests
```

## License

The code is licensed under the [Apache License 2.0](LICENSE). The customs name and stamp logo are trademarks; see [TRADEMARKS.md](TRADEMARKS.md) for how you can use them.
