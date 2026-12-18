# Blindfold

**Stop your AI agent from searching for its own guess.**

[![ci](https://github.com/hedayat-farahi786/blindfold/actions/workflows/ci.yml/badge.svg)](https://github.com/hedayat-farahi786/blindfold/actions/workflows/ci.yml) · Windows, macOS, Linux · MIT · [Smuggle Index](bench/)

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.ps1 | iex
```

Or as a Claude Code plugin (two commands):

```bash
claude plugin marketplace add hedayat-farahi786/blindfold
```

```bash
claude plugin install blindfold@blindfold
```

<p align="center"><img src="docs/demo.gif" alt="Blindfold blocking a guessed price in a Claude Code web search" width="760"></p>

<p align="center"><sub>A real, unscripted <code>claude -p</code> run (Sonnet), rendered from its event stream. Nobody mentioned a price, but the agent decided "budget" meant <code>under $100</code> and searched for that. It did the same in 9 of 9 recordings.</sub></p>

## The problem: search smuggling

Ask an AI agent *"What hourly rate puts a therapist in Seattle at the 95th percentile?"* Many agents don't start by collecting data. They guess first, then search for the guess, for example:

```
WebSearch("Seattle therapist hourly rate around $250")
```

The search engine returns pages that mention `$250`, and the agent reports its guess back to you as a finding. Dan Shapiro [named this **search smuggling**](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and measured it on exactly this question. The Medicare 95th percentile is **$447**. Across 1,075 runs of 11 models, the agents' answers averaged **$274**, and more than half the runs put a guessed price into their queries. At the highest reasoning setting, 79% did.

Checking citations doesn't catch this, because the cited pages really do say $250. Only the queries show it.

## What Blindfold does

Blindfold is a [Claude Code hook](https://code.claude.com/docs/en/hooks) that reads every search query before it runs. It flags a query that contains a **guessed answer**: a term that neither you nor any source the agent has read so far supplied.

| Catches | Example | Default |
|---|---|---|
| Guessed amounts: prices, percentages, magnitudes, ranges, "around $X" | `therapist rate around $250`, `churn 5-7%`, `~€55k` | acted on |
| Loaded wording that assumes the answer | `peloton overpriced`, `why is X so expensive`, `proof that…` | acted on |
| Guessed names, when you asked for a pick | `HubSpot pricing` after *"which CRM should we use?"* | logged |
| Weak wording, bare numbers, yes/no framing | `best CRM`, `iphone 15`, `does coffee cause cancer` | logged |

A number is **grounded** if it appears in your messages or in anything a tool returned: search results, fetched pages, files read, subagents. If the agent found `$520` on a listing, it may search for `$520`. Only terms that come from nowhere but the model are flagged. Years, dates, `top 10`, `gpt-4o` and `python 3.12` are never flagged.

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
blindfold mode block
```

```bash
BLINDFOLD_MODE=rewrite claude   # one session only
```

None of the modes change your permission prompts.

## Your score

```bash
blindfold report
```

```
╭─────────────────────────────────────────────────────────────────╮
│ Your agent smuggled a guess into 33% of its searches this week. │
│                                                                 │
│ 1 of 3 searches flagged · 1 of 1 sessions                       │
│ ██████████░░░░░░░░░░░░░░░░░░░░  33%                             │
│                                                                 │
│ Caught:                                                         │
│   "best budget noise cancelling headphones under $100 De…"      │
│     guessed: $100                                               │
│                                                                 │
│ Blindfold · github.com/hedayat-farahi786/blindfold              │
╰─────────────────────────────────────────────────────────────────╯
```

With the plugin, run `/blindfold:report` inside Claude Code.

**Share your score (opt-in).** `blindfold report --share` opens a pre-filled GitHub issue with three numbers: model name, searches checked, and percent smuggled. Your queries never leave your machine. You review the issue and click Create yourself, and it shows your GitHub username. A workflow adds each score to the [community leaderboard](docs/community.html). Close the issue any time to remove it.

- `blindfold report --all` covers all time; `--days 30` covers the last 30 days.
- `blindfold report --last` prints the full receipt for the latest session: every query, what was flagged, and what was rewritten.
- `blindfold check "query" -c "context"` tests a single query without an agent.

## How well it works

All numbers below come from real Claude Code runs. Each query was judged only on the evidence the agent had when it sent it. The prompts, runs, labels and scorer are in [`bench/`](bench/).

- **Precision:** across 669 labeled real search queries (Haiku, Sonnet and Opus), the default checks flagged 18. 17 were genuine guesses, including invented budgets (`under $100`, `under $2000`), guessed fees (`$150 $250` for Seattle therapists) and recalled figures (`£7,500` grant, `$6.23` eggs). One was a false positive (`top 1%` added as context). No misses were found. That's 94% precision (95% CI 74–99%). The labels are ours so far; human labels are welcome.
- **How often Claude smuggles (pilot):** on the 30 [Smuggle Index](bench/) tasks, 2 runs each in Claude Code, **12% of runs** that searched contained a smuggled query, for both Haiku and Sonnet (7 of 60 runs each; 95% CI 6–22%). That's far below the 54% Shapiro measured across 11 models, but it isn't zero. On the Seattle question: Haiku 2 of 3 runs, Sonnet 1 of 8, Opus (high effort) 0 of 6. These are small samples from one vendor's models, so treat them as a pilot, not a ranking.
- **False positives fixed along the way:** occupation codes (`21-1013`) read as ranges, column headings (`10%`) in page-reading prompts, and `top 5%` when the user said "95th percentile". All three have regression tests.
- **Name check:** in "which X" questions, agents name the well-known options (`pgvector vs Qdrant`). That's normal research, so names are logged, not acted on.

## Install details

- **Requirements:** Python 3.9+ (tested on 3.9–3.13 on Linux, macOS and Windows) and Claude Code. No other dependencies.
- **What the installers do:** download `blindfold.py` and a word list to `~/.blindfold`, and add three hooks to `~/.claude/settings.json`. Your other settings are kept and backed up first. The hooks call your Python directly, so they work in Git Bash, PowerShell and sh alike.
  - Single project only: set `BLINDFOLD_PROJECT=/path` before running the installer.
  - Remove: `blindfold uninstall`.
- **Plugin:** the plugin finds Python by itself (`python3`, `python` or `py -3`). On Windows it needs Git for Windows, which most Claude Code users already have. Without it, use `install.ps1`.
- **Use one install method, not both.**
- **Failure behavior:** Blindfold fails open. If it ever crashes, the search still runs, and the error goes to `~/.blindfold/errors.log`.

| Setting | How | Default |
|---|---|---|
| Mode | `blindfold mode <mode>` or `BLINDFOLD_MODE` | `warn` |
| Categories acted on | `blindfold mode --act-on=amount,loaded,name` or `BLINDFOLD_ACT_ON` | `amount,loaded` |
| Act on everything (incl. bare numbers) | `blindfold mode --strict` or `BLINDFOLD_STRICT=1` | off |
| Data folder | `BLINDFOLD_HOME` | `~/.blindfold` |

## Privacy

Blindfold makes no network calls and no model calls. Everything stays in `~/.blindfold`: the queries it checked, plus the numbers and words seen in the current session (deleted when the session ends). Delete the folder to erase everything.

## Limits

- Blindfold catches guesses that *look* like guesses: amounts and loaded words. A guess phrased in plain words with no number gets through.
- Once the agent has read a page full of numbers, a guess that happens to match one of them passes.
- Searches made through `Bash` (`curl` to a search API) aren't seen.
- Codex runs its web search on OpenAI's servers, so no client hook can stop it before it runs. Gemini CLI has `BeforeTool` hooks; support for it is next.

## Credits and related work

- **[Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/)** named search smuggling, measured it, and showed that a prompt line ("read this post first") cut smuggled queries from 42/131 to 0/190 in his runs. Prompts help, but a hook enforces the rule whatever the model does.
- **[unbiased-research](https://github.com/rbaranov/unbiased-research)** by rbaranov is a skill plus an optional hook that asks a small LLM to judge each query. It can catch guesses without numbers, at the cost of a model call (about 5 s) per search. Blindfold is deterministic, local and instant, grounds terms in what the agent actually read, and adds rewrite mode and receipts. They work well together.
- **[WARP](https://arxiv.org/abs/2605.24245)** (Cornell Tech) showed that about 13 planted words on Reddit can steer deep research reports. A source-poisoning check is on the roadmap.
- The word list is derived from [SCOWL](http://wordlist.aspell.net/) ([license](licenses/SCOWL.txt)).

## Roadmap

1. **More models in the Smuggle Index**: the harness in [`bench/`](bench/) runs Codex CLI, Gemini CLI and any OpenRouter model. Anyone with API keys can add rows.
2. Gemini CLI and Cursor hooks
3. Source-poisoning check: user-generated pages that introduce names no independent source mentions
4. Research receipts that link each claim in a report to its evidence

## Development

```bash
python -m unittest discover -s tests
```

```bash
python bench/eval_labels.py bench/labels/corpus-2026-12.csv
```

MIT License.
