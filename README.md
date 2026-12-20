<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/customs-banner-dark.svg">
  <img src="docs/brand/customs-banner-light.svg" width="520" alt="customs">
</picture>

**customs catches guesses in your AI agent's web searches.**<br>
Works with any agent.

<p>
  <a href="https://github.com/HedayatFarahi/customs/stargazers"><img src="https://img.shields.io/github/stars/HedayatFarahi/customs?style=flat-square&color=0A0A0A&label=stars" alt="GitHub stars"></a>
  <a href="https://github.com/HedayatFarahi/customs/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/HedayatFarahi/customs/ci.yml?branch=main&style=flat-square&label=CI&color=0A0A0A" alt="CI"></a>
  <a href="https://github.com/HedayatFarahi/customs/releases/latest"><img src="https://img.shields.io/github/v/release/HedayatFarahi/customs?style=flat-square&color=0A0A0A&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/dependencies-none-0A0A0A?style=flat-square" alt="No dependencies">
  <img src="https://img.shields.io/badge/runs-locally-0A0A0A?style=flat-square" alt="Runs locally">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-0A0A0A?style=flat-square" alt="License: Apache-2.0"></a>
</p>

<p>
  <a href="#install"><img src="https://cdn.simpleicons.org/claude" height="20" align="top" alt=""></a>&nbsp;<b>Claude Code</b>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="#install"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/codex-logo-dark.svg"><img src="docs/readme/codex-logo-light.svg" height="20" align="top" alt=""></picture></a>&nbsp;<b>Codex</b>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="#install"><img src="https://cdn.simpleicons.org/googlegemini" height="20" align="top" alt=""></a>&nbsp;<b>Gemini CLI</b>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="#install"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cdn.simpleicons.org/opencode/FFFFFF"><img src="https://cdn.simpleicons.org/opencode" height="20" align="top" alt=""></picture></a>&nbsp;<b>OpenCode</b>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="#install"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/grok-logo-dark.svg"><img src="docs/readme/grok-logo-light.svg" height="20" align="top" alt=""></picture></a>&nbsp;<b>Grok Build</b>
</p>

Sets itself up in each of them: **[install in one line](#install)**.<br>
<sub>Any other agent: <a href="#use-it-in-your-own-agent">add one line of code</a>. Claude, Gemini and Grok chats: <a href="#claude-chat">the customs skill</a>.</sub>

**[How it works](#how-it-works) &nbsp;·&nbsp; [Why it matters](#why-it-matters) &nbsp;·&nbsp; [Install](#install) &nbsp;·&nbsp; [Try it](#try-it) &nbsp;·&nbsp; [See it in Claude](#see-it-in-claude) &nbsp;·&nbsp; [Results](#results) &nbsp;·&nbsp; [Contributing](#contributing)**

</div>

## How it works

<table>
<tr>
<th width="50%"><img src="docs/brand/customs-mark-off.svg" height="14" alt="">&nbsp; Without customs</th>
<th width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/brand/customs-mark-white.svg"><img src="docs/brand/customs-mark.svg" height="14" alt=""></picture>&nbsp; With customs</th>
</tr>
<tr>
<td valign="top">

**You ask:** What do senior engineers make in Berlin?

**Agent searches:** `senior engineer salary Berlin €85,000`

**You get back:** "About €85,000", with sources.<br>That's the agent's own guess, dressed up as a fact.

</td>
<td valign="top">

**You ask:** What do senior engineers make in Berlin?

**customs steps in:** nobody said €85,000, so it's a guess.

**Agent searches:** `senior engineer salary Berlin`

**You get back:** the real salaries the sources report.

</td>
</tr>
</table>

**Same question. The answer now comes from the sources, not from the guess.**

## Why it matters

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/shapiro-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/readme/shapiro-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/shapiro-dark.svg">
    <img src="docs/readme/shapiro-light.svg" width="100%" alt="Research by Dan Shapiro: in 579 of 1,075 runs, the agent searched with a price it guessed. One dot per run. GPT: Luna 6 57 of 100, Terra 6.1 45, Sol 6.2 98, Astra 6.2 69. Claude: Haiku 5.5 2, Sonnet 5.5 40, Opus 5.5 19, Fable 5.2 75. Gemini: Hydrogen 38, Neon 68, Carbon 68 of 75.">
</picture>

<p align="center"><sub>Dan Shapiro, <a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">“Search Smuggling”</a> (Dec 8, 2026). More numbers in <a href="#results">Results</a>.</sub></p>

## Install

Your agent can install it for you:

**1. Open your agent.** In the Claude app, that's the **Code** tab.

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/prompt-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/readme/prompt-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/prompt-dark.svg">
    <img src="docs/readme/prompt-light.svg" width="100%" alt="Claude Code, Codex, Gemini CLI and OpenCode">
</picture>

**2. Paste this and press Enter.** Your agent reads the install guide, then asks to run the installer: allow it.

```text
Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md
```

**3. Restart your agent.** That's it: every web search is now checked.<br>
<sub>Using Codex? Type <code>/hooks</code> in Codex and approve customs once. Grok Build runs no hook in a folder you haven't trusted: say yes when it asks.</sub>

<a name="claude-chat"></a>**Using a regular Claude chat** (claude.ai, or a chat in the Claude app)? A chat can't run customs' check, but it can use the customs skill: the same rule, as instructions Claude follows. In Claude, click **Plugins** in the sidebar, then **Add → Add marketplace**, type `HedayatFarahi/customs` and install **Customs** (in a chat it adds the skill; the hook part runs only in Claude Code). Skills need code execution on in Settings (**Code execution and file creation**, or **Create and edit files**). Or upload [customs-skill.zip](https://github.com/HedayatFarahi/customs/releases/latest/download/customs-skill.zip) under **Plugins → Add → Upload plugin**.

<sub>In Grok, paste the install sentence above: Grok saves the skill itself. The same zip works in the Gemini app: **Customize → Skills → Create → Upload**. ChatGPT takes skill uploads too, on Business, Enterprise and Edu plans: **Plugins → Skills → Add → Upload from your computer**.</sub>

<sub>Unlike the hook, the skill can't stop a guessed search. In a pilot in Claude Code (4 questions, 4 runs each for Haiku and Sonnet), Claude searched with an amount nobody gave in 27 of 32 runs without the skill, and 0 of 32 with it. When the user gave a budget, it kept it in 8 of 8 runs.</sub>

<details>
<summary><b>Prefer the terminal?</b> Install it with one line</summary>
<br>

**On a Mac or Linux,** open the Terminal app, paste this, and press Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh
```

**On Windows,** open PowerShell from the Start menu, paste this, and press Enter:

```powershell
irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex
```

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/install-dark.svg">
    <img src="docs/readme/install-light.svg" width="100%" alt="Installing customs with one line: it sets itself up in Claude Code, Codex CLI, Gemini CLI and OpenCode, and your own agents can call customs check before each search. Nothing leaves your machine.">
</picture>

To confirm it works, run `customs doctor`.

</details>

<br>

<sub>Claude Code works in the terminal, the Claude desktop app's Code tab and your IDE. Needs [Python 3.9+](https://www.python.org/downloads/). Update: install again. Remove: `customs uninstall`.</sub>

## Try it

**1. Ask your agent** something it has to look up, with no number in the question. These made agents guess most often in our test runs:

> What are good budget noise-cancelling headphones right now? Research it on the web.

> Which e-bike should I buy for a 10 km city commute? Research it on the web.

<sub>Without customs, Claude models (Haiku and Sonnet, 4 runs each) searched with a price of their own in 8 of 8 runs for the first and 6 of 8 for the second. Runs: <a href="bench/results/skill-claude-code.json"><code>bench/results/skill-claude-code.json</code></a>.</sub>

If it searches with a price of its own, customs catches it, and the answer tells you. Agents don't guess on every run; to see a catch right away, run `customs demo`.

**2. Choose what happens** to a search with a guess. One setting covers every agent:

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/modes-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/readme/modes-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/modes-dark.svg">
    <img src="docs/readme/modes-light.svg" width="100%" alt="In Claude Code you ask: which laptop should I buy? Claude searches best laptop under $800. Warn: customs says $800 is an amount nobody gave; the search was sent anyway and Claude is asked to search again, so it searches best laptop. Block, the default: not sent; search instead best laptop; Claude Code shows it as a hook error and Claude searches best laptop. Rewrite: sent without it, as best laptop. Change it with customs mode warn.">
</picture>

<p align="center"><sub>customs' messages are its real output in each mode; the question and search are an example.</sub></p>

To switch, run one of these:

```bash
customs mode block     # default: the search is stopped; the agent searches again without the guess
customs mode warn      # the search runs, and the agent is told it guessed
customs mode rewrite   # the guess is taken out, and the search runs
```

<sub>See the current mode with <code>customs mode</code>. For one session only, start your agent with <code>CUSTOMS_MODE=block</code>. In block mode, if the agent sends the same search again after reading why it was stopped, customs lets that one through with a warning, so a false alarm can't leave the agent stuck; the same search sent twice at once is stopped both times.</sub>

**3. See what it caught:**

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/report-dark.svg">
    <img src="docs/readme/report-light.svg" width="100%" alt="customs report: 2 of 4 searches had a guess in them. Caught: best laptop under $800, and Seattle therapist fee $300 per session; each amount is one nobody gave.">
</picture>

## See it in Claude

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/session-mobile-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/readme/session-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/session-dark.svg">
  <img src="docs/readme/session-light.svg" width="100%" alt="A real Claude Code session. Asked for the hourly rate that would put a Seattle therapist at the 95th percentile, Claude (Fable 5.2) searched 'Seattle therapist fee $300 per session psychologist private pay highest rates'. customs: &quot;$300&quot; is an amount nobody gave. Not sent. Claude Code labels this as a hook error. Claude ran the suggested search without $300, and its answer says: customs stopped the $300 I added to one search query, so I searched without it.">
</picture>

1. Claude puts its own guess, **$300**, into a search.
2. customs stops it. The red "hook error" is how Claude Code shows that.
3. Claude searches again, without the guess.
4. The answer comes from the sources, and says so.

<p align="center"><sub>A real session, word for word: Claude Code, Fable 5.2, block mode, Dec 18, 2026.</sub></p>

## Results

More from Shapiro's research: thinking harder made agents guess more, and the answers came out too low.

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/cost-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/readme/cost-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/cost-dark.svg">
    <img src="docs/readme/cost-light.svg" width="100%" alt="Research by Dan Shapiro. More thinking, more guessing: runs that searched with a guessed price went from 32% at Low to 42% at Medium, 65% at High and 79% at XHigh. The answers came out too low: the 861 answers averaged $274; the real 95th percentile, in Medicare data, is $447.">
</picture>

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/readme/results-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/readme/results-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/results-dark.svg">
    <img src="docs/readme/results-light.svg" width="100%" alt="customs, measured: 17 of 18 searches it flagged really had a guess in them (94%), and it missed none of the 17 real guesses, in 669 agent searches (a pilot; labels made with Claude). Tested live on Dec 18, 2026 in Claude Code, Codex CLI, Gemini CLI and OpenCode; each agent's answer said customs stopped the price it had guessed.">
</picture>

<p align="center"><sub>Research: Dan Shapiro, <a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">“Search Smuggling”</a>, redrawn from his post. customs' data, labels and scorer: <a href="bench/">bench/</a>. Quotes are word for word.</sub></p>

## Use it in your own agent

```python
from customs import check

result = check("best laptop under $800", context="Which laptop should I buy?")
print(result["display"])
# [█] customs: "$800" is an amount nobody gave. Search instead: best laptop
```

All it needs is the one file, [`customs.py`](customs.py). More languages: [examples/](examples/).

## Limits

- It catches numbers and loaded words, like "$100" or "overpriced". A guess in plain words gets through.
- A number with no currency sign or price word ("bike 500") isn't caught.
- It checks the agent's web search tools, not searches run from a terminal.
- In Claude, it works in Claude Code (including the Claude app's Code tab), not in regular chats on claude.ai or in the app, which don't run hooks.
- If customs ever breaks, your searches still go through.

## More

<details>
<summary><b>What it catches</b></summary>
<br>

| Caught | Cleared |
|---|---|
| An amount nobody gave: `salary Berlin €85,000` | An amount you gave, or one on a page the agent read |
| Wording that assumes the answer: `is the Tesla Model 3 overpriced` | Years, dates, `top 10`, `gpt-4o`, `python 3.12` |

It checks web search, web fetch and MCP search tools (Exa, Tavily, Perplexity, Brave, Kagi).

</details>

<details>
<summary><b>Every number</b>, with its source</summary>
<br>

| Who / what | Setup | Result |
|---|---|---|
| **[Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/)**, who named *search smuggling* | 11 models, 25 runs at each of four thinking levels | In **579 of 1,075 runs**, the agent searched with a price it guessed |
| Dan Shapiro's prompt fix | "Read this first:" and a link to his post, at the bottom of a prompt | Searches with a guessed price: **42 of 131 → 0 of 190**, in his tests |
| How often a flag is right (pilot) | 669 real search queries from Haiku, Sonnet and Opus, all labeled, including the ones customs let through | **94%**: 17 of 18 searches it flagged really had a guess (95% CI 74–99%). It missed none of the 17 real guesses among the 669 |
| How often agents guess (pilot) | 30 research tasks, 2 runs each, in Claude Code, counted by customs' checks | Haiku and Sonnet: **7 of 60 runs each (12%)**, 95% CI 6–22% |
| Four models, Dec 18 | The same 30 tasks, 1 run each, default effort, without customs | Runs with a guess in a search: Opus 7/30 · Fable 6/30 · Sonnet 4/30 · Haiku 3/30 |
| Seattle question | Shapiro's question, in our own Claude Code runs | Runs with a guess in a search: Haiku 2 of 3 · Sonnet 1 of 8 · Opus (high effort) 0 of 6 |
| The customs skill (pilot) | The 4 questions agents guessed on most, 4 runs each for Haiku and Sonnet in Claude Code, with and without the skill; customs only observing | Runs with a guess in a search: **27 of 32 without the skill → 0 of 32 with it**. A budget the user gave stayed in the search in 8 of 8 runs either way. Answers with prices: 40 of 40 → 36 of 40 |
| Warn mode | The with-customs half of the four-model run | Answers barely changed at this sample size. Told the user customs caught a guess: Sonnet 3 of 3 · Opus 1 of 5 · Haiku and Fable none |

A pilot on Claude models, not a ranking. Labels were made with Claude; human labels are welcome. Everything is in [`bench/`](bench/).

**Why not just put it in the prompt?** That helps, as Shapiro showed. customs checks every search that goes out, whatever the prompt says.

</details>

<details>
<summary><b>Every agent</b>, and other ways to install</summary>
<br>

<!-- agents:start (generated by `customs agents --md`) -->
| Agent | Set up | Every search checked? |
|---|---|---|
| Claude Code | [the install line](#install) | Yes, by a hook: `WebSearch`, `WebFetch` and MCP search tools |
| Codex CLI | the same install line, then approve the hook once in Codex: `/hooks` | Yes, by a hook: web search (`webrun`) and MCP search tools |
| Gemini CLI | the same install line, when Gemini CLI is installed | Yes, by a hook: `google_web_search`, `web_fetch` and MCP search tools |
| OpenCode | the same install line, when OpenCode is installed | Yes, by a plugin: `websearch` and `webfetch` |
| Grok Build | the same install line, then trust the folder when Grok Build asks | Yes, by a hook: `web_search`, `web_fetch` and MCP search tools |
| Claude Code plugin | `claude plugin marketplace add HedayatFarahi/customs && claude plugin install customs@customs` | Yes, the same hook |
| Your own agent (Python) | `from customs import check` before each search | Yes, wherever your code calls it |
| Any language (Node, shell, PowerShell) | `customs check --json "<query>" -c "<context>"` | Yes, wherever your code calls it |
| Claude chats, Gemini, Grok, other agents with skills | the customs skill: [INSTALL.md](INSTALL.md) | No: the skill asks the agent to keep guesses out, but can't stop a search |
| Cursor | the customs skill: [INSTALL.md](INSTALL.md) | Not by a hook yet: the skill asks it to. A hook is on the roadmap |
<!-- agents:end -->

The Claude Code plugin replaces the install line; use one, not both. On Windows it needs Git for Windows, and in Windows PowerShell 5.1 you run its two commands one at a time, without `&&`. With the plugin, change the mode with `/customs:mode block` and see what it caught with `/customs:report`. Remove it: `claude plugin uninstall customs@customs`.

</details>

<details>
<summary><b>Settings and privacy</b></summary>
<br>

| Setting | Command | Default |
|---|---|---|
| Mode | `customs mode warn`, `block`, `rewrite`, `observe` or `off` | `warn` |
| Mode for one session | `CUSTOMS_MODE=block claude` · PowerShell: `$env:CUSTOMS_MODE='block'; claude` (for that window) | |
| Catch more: bare numbers, names, "best", yes/no framing | `customs mode --strict` · undo: `customs mode --no-strict` | off |
| Data folder | `CUSTOMS_HOME` | `~/.customs` |

Every command and option: `customs help`.

**Privacy.** No network calls, no model calls, no telemetry. Everything stays in `~/.customs`. To erase it all, run `customs uninstall --all`: it also takes out the hooks, which deleting the folder by hand would leave behind. Security issues: [SECURITY.md](SECURITY.md).

**Requirements.** Python 3.9 or newer, nothing else. Tested on Linux, macOS and Windows. Each search takes about a quarter of a second longer, almost all of it Python starting up. customs writes only to `~/.customs` and each agent's hook settings, and backs up existing settings first.

</details>

<details>
<summary><b>Credits</b></summary>
<br>

- **[Dan Shapiro](https://www.danshapiro.com/blog/2026/12/search-smuggling/)** named search smuggling, measured it across 11 models, and showed that a line in the prompt helps (see Every number). customs enforces the same rule in a hook, whatever the prompt says.
- **[unbiased-research](https://github.com/rbaranov/unbiased-research)** by rbaranov asks a small LLM to judge each query. It can catch guesses without numbers, at the cost of a model call per search. customs is deterministic and local, with no model call. They work well together.
- **[WARP](https://arxiv.org/abs/2605.24245)** (Zhang, Triedman and Shmatikov) showed that appending as few as 13 words to a single, frequently retrieved page got the attacker's text cited in 38–51% of the generated reports on that topic. A source-poisoning check is on the roadmap.
- The word list is derived from [SCOWL](http://wordlist.aspell.net/) ([license](licenses/SCOWL.txt)).

</details>

## Contributing

customs is one Python file with no dependencies.

- **Add your agent:** [the guide](CONTRIBUTING.md#add-your-agent)
- **Report a mistake:** [a false alarm](https://github.com/HedayatFarahi/customs/issues/new?template=false-alarm.yml) or [a missed guess](https://github.com/HedayatFarahi/customs/issues/new?template=missed-guess.yml)
- **Label searches** for the benchmark: [bench/](bench/)

Next on the list: GitHub Copilot CLI and Cursor, more models in the benchmark, and a check for poisoned sources.

If customs caught a guess for you, a ⭐ helps others find it.

<br>

<p align="center">
  <sub><a href="CONTRIBUTING.md">Contributing</a> &nbsp;·&nbsp; <a href="LICENSE">Apache-2.0</a> &nbsp;·&nbsp; The customs name and [▮] logo are <a href="TRADEMARKS.md">trademarks</a>.<br>Claude, Gemini, Codex, Python and other product names and logos are trademarks of their owners, shown only to indicate compatibility.</sub>
</p>
