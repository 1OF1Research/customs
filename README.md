# Blindfold

**Stop your AI agent from searching for its own guess.**

AI research agents have a habit called **search smuggling** ([Dan Shapiro, 2026](https://www.danshapiro.com/blog/2026/12/search-smuggling/)). Before researching, the agent guesses the answer. Then it puts the guess into its search queries:

```
user:   What's the typical rent for a 1-bedroom in Austin?
agent:  WebSearch("Austin Texas 1-bedroom apartment average monthly rent 2026 (my guess: $1,400)")
```

The search engine returns pages that match `$1,400`, and the agent "confirms" its guess. In Shapiro's 1,075 runs across 11 models, more than half of the runs put a guessed price into their queries. At the highest reasoning setting, 79% did. Checking citations doesn't catch this. You can only see it in the queries.

Blindfold is a [Claude Code hook](https://code.claude.com/docs/en/hooks) that checks every search query before it runs:

```
⚠ Blindfold [block]: guessed answer "$1,400" in WebSearch query: Austin Texas 1-bedroom apartment average monthly rent 2026 (my guess: $1,400)

agent:  WebSearch("Austin Texas 1-bedroom apartment average monthly rent 2026")   ✓ ran
```

That output is from a real Claude Code session.

- **One Python file**, standard library only. No dependencies.
- **No model calls and no network calls.** It adds about 50 ms to a search, mostly Python startup, and works offline.
- **Fails open.** If Blindfold crashes, your agent keeps working.
- **Writes a receipt per session** listing every query the agent ran and which ones were flagged.

## Install

**Option A: Claude Code plugin**

```bash
claude plugin marketplace add hedayat-farahi786/blindfold
```

```bash
claude plugin install blindfold@blindfold
```

**Option B: one line**

```bash
curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.sh | sh
```

This downloads `blindfold.py` to `~/.blindfold/` and adds three hooks to `~/.claude/settings.json`. It keeps your other settings and saves a backup first. For a single project, run with `BLINDFOLD_PROJECT=/path/to/project`. To remove it, run `python3 ~/.blindfold/blindfold.py uninstall`.

Use only one of the two options. If you use both, every search is checked twice.

Requires Python 3.8+ and Claude Code with hooks. Tested on Claude Code 2.1.352.

## Modes

| Mode | What happens to a smuggled query | Permission prompts |
|---|---|---|
| `warn` (default) | The search runs. The agent gets a note telling it to treat the results as unconfirmed and to search neutrally. You see a one-line warning. | unchanged |
| `block` | The search is not run. The agent is told why and is given a neutral version to use. If it sends the identical query again, Blindfold lets it through, so the agent can't get stuck in a loop. | unchanged |
| `rewrite` | Blindfold removes the guess and runs the neutral query: `used Peloton price around $450` becomes `used Peloton price`. The agent is told what changed. If removing the guess leaves nothing to search, the query is blocked instead. | unchanged |
| `off` | Nothing. | unchanged |

```bash
blindfold mode block          # or: python3 ~/.blindfold/blindfold.py mode block
```

```bash
BLINDFOLD_MODE=rewrite claude   # per-session override
```

## How it decides

A query is **smuggled** when it contains an **amount** that **nobody gave the agent**.

**Amounts:** prices (`$447`, `€55k`, `30 dollars`), percentages (`45%`), magnitudes (`2.5 million`), ranges (`$3,000-$3,500`, `between 40 and 60`), and numbers after words like *around*, *about*, *under*, *more than*, *~*.

**Where a number may legitimately come from (evidence):**
- everything the user typed or attached in the session
- everything a tool returned, such as search results, fetched pages, files read, and subagents' tool results

A number that appears only in the model's own text, thinking or tool calls is its guess. A number that appears in the evidence is fine. If the agent found `$520` on a listing page, it can search for `$520`. Evidence is matched at the query's precision, so `$1.2M` matches `1,234,567`.

**Never flagged:** years (`2026`), dates (`Dec 12`), list sizes (`top 10`), and identifiers (`gpt-4o`, `ps5`, `1080p`, `python 3.12`). With `--strict`, bare numbers like `iphone 15` are flagged too.

Blindfold checks `WebSearch` queries, the search parameters in `WebFetch` URLs (`?q=`), and `WebFetch` prompts, since "confirm the price is around $450" smuggles the guess into the page reader. It also checks MCP search tools whose names contain search, research, fetch, exa, tavily, perplexity, brave, serp, kagi, google or bing.

Try it without an agent:

```
$ blindfold check "median rent San Francisco 1 bedroom \$3,000-\$3,500"
SMUGGLED  guessed: "$3,000", "$3,500"
neutral:  median rent San Francisco 1 bedroom

$ blindfold check "used peloton price \$447" -c "my friend paid 447 dollars"
clean  (grounded: "$447")
```

## Receipts

Every checked query is logged locally to `~/.blindfold/logs/<session>.jsonl`. When a session ends, Blindfold writes a receipt to `~/.blindfold/reports/<session>.md`:

```bash
blindfold report --last    # the latest session's receipt
```

```bash
blindfold report --all     # smuggling rate across all your sessions
```

```markdown
# Blindfold research receipt
- Searches checked: **2**
- Smuggled guesses: **1** (50%)
- Actions: blocked 1

| Time | Tool | Query | Guessed | Action |
|---|---|---|---|---|
| 02:00:32 | WebSearch | Austin Texas 1-bedroom apartment average monthly rent 2026 (my guess: $1,400) | $1,400 | blocked |
```

## Privacy

Everything stays on your machine. Blindfold makes no network requests. It stores the queries it checks and the numbers it has seen in your sessions, but not your messages. Delete `~/.blindfold` to erase everything.

## What it does not catch (yet)

- **Guesses without numbers:** for example, `is HubSpot the best CRM for startups` when nobody mentioned HubSpot. Named-answer detection is next on the roadmap.
- **Guesses that happen to match evidence:** after the agent has read a page full of numbers, a guess that matches one of them passes. Blindfold favors precision, because a tool that cries wolf gets uninstalled.
- **Searches run through `Bash`** (e.g. `curl` to a search API).
- **Shared state across sessions:** each session is judged on its own evidence.

## Configuration

| Setting | Where | Default |
|---|---|---|
| Mode | `BLINDFOLD_MODE` env, or `blindfold mode <mode>` (saved to `~/.blindfold/config.json`) | `warn` |
| Strict (flag bare numbers) | `BLINDFOLD_STRICT=1`, or `blindfold mode --strict` | off |
| Data folder | `BLINDFOLD_HOME` | `~/.blindfold` |

Errors are written to `~/.blindfold/errors.log`, and the search still goes through.

## Related work

- [Search smuggling](https://www.danshapiro.com/blog/2026/12/search-smuggling/) by Dan Shapiro named and measured the problem. His prompt fix ("read this post first") cut smuggled queries from 42/131 to 0/190 in his runs. Prompts help, but they are not enforced, and models differ in how well they follow them. A hook works whatever the model does.
- [unbiased-research](https://github.com/rbaranov/unbiased-research) is a skill plus an optional hook that asks a small LLM to judge each query. It catches non-numeric hypotheses, at the cost of a model call per query. Blindfold is deterministic, instant and local, grounds numbers in what the agent has actually read, and adds rewrite mode and receipts. The two work together.

## Roadmap

1. **Smuggle Index**: a public leaderboard of how often each model smuggles, on Shapiro-style tasks.
2. **Named-answer detection**: brand and product names that appear in no evidence.
3. **Source poisoning check**: flag user-generated pages (Reddit, forums, wikis) that introduce product names no independent source mentions ([WARP](https://arxiv.org/abs/2605.24245)).
4. **Codex and Cursor** hooks.
5. **Research receipts** that link each claim in a report to the evidence behind it.

## Development

```bash
python3 -m unittest discover -s tests
```

```bash
claude plugin validate .
```

MIT License.
