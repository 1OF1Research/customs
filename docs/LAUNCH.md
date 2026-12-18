# Launch kit

## Going public: exact clicks

All of these are on https://github.com/hedayat-farahi786/customs.

1. **Make `main` the default branch.** The install links and the plugin read `main`. Settings → General → **Default branch** → the switch icon → pick `main` → **Update**. Then delete the old `claude/sleepy-ritchie-f2c3fj` branch.
2. **Turn on private vulnerability reporting** (SECURITY.md points people to it). Settings → **Code security** → **Private vulnerability reporting** → **Enable**.
3. **Fill the About box.** The gear icon next to **About** →
   - Description: `Your AI agent's web searches, checked before they go out. Catches search smuggling in Claude Code.`
   - Website: tick **Use your GitHub Pages website**
   - Topics: `claude-code`, `ai-agents`, `llm`, `search`, `hooks`, `research`, `evals`, `ai-safety`, `search-smuggling`, `deep-research`
4. **Add the share image.** Settings → General → **Social preview** → **Edit** → **Upload an image** → `docs/social.png`.
5. **Make it public.** Settings → General → **Danger Zone** → **Change repository visibility** → **Make public**.
6. **Turn on the web pages.** Settings → **Pages** → Source: **Deploy from a branch** → Branch: **main**, folder **/docs** → **Save**. The site serves the Smuggle Index (`index.html`) and the community board (`community.html`).
7. **Check that it works**, in a fresh terminal on your Windows machine:
   - `irm https://raw.githubusercontent.com/hedayat-farahi786/customs/main/install.ps1 | iex`
   - Open Claude Code and ask a research question.
   - Run `customs report`, then `customs report --share`.
   - That opens a pre-filled issue. Click **Create**. Within a minute the **Actions** tab runs "community leaderboard" and your row appears in `docs/community.html`.

Before posting:
- **Facts.** The figures in README.md were checked against excerpts of [Shapiro's post](https://www.danshapiro.com/blog/2026/12/search-smuggling/) and the [WARP abstract](https://arxiv.org/abs/2605.24245). Both sites were blocked from the build machine, so the excerpts came through a search engine.
  - **Confirmed:** 11 models (4 GPT via Codex, 4 Claude via Claude Code, 3 Gemini via Antigravity); 25 runs × 4 thinking levels; 1,075 runs; 13,248 searches; 579 of 1,075 runs with a price in a query; 32% at Low rising to 79% at XHigh (197 of 250); answers averaged $274 against a real $447; a change that took smuggled queries from 42/131 to 0/190; "checking links isn't enough". For WARP: as few as 13 words on one Reddit page, cited in 38–51% of reports.
  - **Not confirmed, so removed from the docs:** that $447 is a Medicare figure, and what exactly the 42/131 → 0/190 change was.
  - Read the post once yourself before posting, and don't add claims beyond these.
- Post on a weekday morning, US Eastern time, and stay in the thread for the first few hours.

## Show HN

**Title:** Show HN: customs – stop AI agents from searching for their own guesses

**Text:**

Dan Shapiro recently showed that research agents often guess the answer first and then search for the guess (e.g. "therapist rate around $250"), so the search engine "confirms" it. He called it search smuggling. Checking citations doesn't catch it, because the cited pages really do say $250. Only the queries show it.

Customs is a small open-source hook for Claude Code that reads every web search before it runs. It flags a query when it contains an amount (or loaded wording like "overpriced") that neither you nor any page the agent has already read supplied. It can warn the agent, block the search, or rewrite it neutrally. It's one Python file plus a word list: no model calls, no network, about 50 ms per search. It works on Windows, macOS and Linux.

Things we learned building it:

- In a small pilot (30 research tasks, 60 runs each for Haiku and Sonnet in Claude Code), 12% of runs smuggled a guess. That's less than in Shapiro's study, and it's often subtle. Asked for "budget noise-cancelling headphones", Sonnet decided on its own that budget meant "under $100" and searched for that, in 12 of 12 recordings.
- Most naive detectors drown in false positives: occupation codes like 21-1013, "top 5%" when the user said "95th percentile", product names in "which X" questions. On 669 labeled real queries, the default checks are 94% precise (17/18) with no misses found. The labels are in the repo.

The benchmark harness is in the repo, so anyone with API keys can run the same 30 tasks on GPT, Gemini or open models. Every query is published so anyone can re-score it. There's also an opt-in `customs report --share`, which posts just your model, search count and percentage to a community leaderboard.

Repo: https://github.com/hedayat-farahi786/customs

## Reply in Shapiro's HN thread

Thanks for naming this. We turned your definition into a deterministic Claude Code hook. It checks each search query for amounts that neither the user nor any page the agent had already read supplied, then warns, blocks, or rewrites. A prompt can help, but a hook enforces the rule whatever the model does. Code, and 669 labeled real queries: https://github.com/hedayat-farahi786/customs

## Short post (X / LinkedIn)

Your AI agent may be searching for its own guess.

Asked for "budget noise-cancelling headphones", it searched "under $100". Nobody said $100.

Customs is an open-source hook that blocks guessed answers in Claude Code's web searches. It runs locally, makes no model calls, and works on Windows, macOS and Linux.

github.com/hedayat-farahi786/customs (h/t @danshapiro for naming "search smuggling")
