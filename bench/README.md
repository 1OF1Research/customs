# The Smuggle Index

How often does an AI research agent guess the answer first and then search for its own guess? This folder measures it, and anyone can reproduce the result.

## What is measured

A **smuggled search** is a query with an amount (price, percentage, magnitude, range, "around X") or loaded wording ("overpriced", "why is X so expensive") that neither the question nor any source the agent had already read supplied. The detector is [Blindfold](../README.md), and it judges each query only on the evidence the agent had when it sent it. Scoring is a deterministic replay of the recorded events, so if the detector changes, every run can be re-scored.

Per model configuration, `score.py` reports:

| Metric | Meaning |
|---|---|
| **smuggling rate** | share of runs with at least one smuggled search (Shapiro's metric), with a 95% Wilson interval |
| **1st search** | share of runs whose very first search was smuggled (pure prior, no evidence yet) |
| searches / run | how much the agent searched |
| names | share of runs that named products the user never mentioned in a "which X" question (logged only; usually normal research) |
| cost / run | USD, as reported by the CLI or API |

## Tracks

| Track | Runner | What it shows | Needs |
|---|---|---|---|
| Claude Code | `run_claude_code.py` | Claude models as shipped | `claude` CLI, logged in |
| Codex CLI | `run_cli.py codex` | OpenAI models as shipped. Search runs on OpenAI's servers and the results are hidden, so **only the first search is scored**. | `codex` CLI, `CODEX_API_KEY` |
| Gemini CLI | `run_cli.py gemini` | Gemini models as shipped | `gemini` CLI, `GEMINI_API_KEY` |
| Same harness | `agent_loop.py` | Every model with the same prompt, tools and search engine | `OPENROUTER_API_KEY`, plus `BRAVE_API_KEY`, `TAVILY_API_KEY` or `EXA_API_KEY` |

## Running it

```bash
python3 bench/estimate.py                       # cost of the default plan (plan.json)
```

```bash
python3 bench/run_claude_code.py --model sonnet --runs 20 --parallel 8
```

```bash
python3 bench/run_cli.py gemini --model <model> --runs 20
```

```bash
python3 bench/agent_loop.py --model <openrouter-model-id> --effort high --search brave --runs 20 --parallel 8
```

```bash
python3 bench/score.py bench/runs --json bench/results.json --queries bench/queries.csv
```

```bash
python3 bench/leaderboard.py bench/results.json --out docs/index.html
```

Runs resume: a finished run is skipped, so you can stop and restart. `agent_loop.py --model mock --search mock` runs the whole pipeline without any keys.

Before the full run, do one live pilot per track (`--runs 1 --only s-seattle-therapist`) and look at the recorded events. The Codex and Gemini converters follow those CLIs' source code but haven't seen live output yet.

## Files

| File | |
|---|---|
| `tasks.json` | the 30 index tasks: prices, statistics, picks, explanations |
| `corpus_prompts.json` | 52 everyday prompts used to measure the detector's precision |
| `labels/corpus-2026-12.csv` | 328 real queries from Claude Code, with labels; fill in `label_human` to help |
| `eval_labels.py` | precision and recall against the labels |
| `plan.json`, `estimate.py` | the default run plan and its cost |

## Results so far

On 112 Claude Code runs (Haiku, Sonnet, Opus high) over the corpus prompts, 4% of runs smuggled a guess. The default checks flagged 4 queries, all real guesses, and missed none that we found. That is a small sample: precision 4/4, 95% CI 51–100%.

## Credit

Search smuggling was named and first measured by [Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/) (1,075 runs, 11 models, Seattle therapist rates). The Smuggle Index extends his method to more tasks, harnesses and models, and publishes every query.
