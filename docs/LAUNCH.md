# Launch kit

## Going public: exact clicks

All of these are on https://github.com/Hedayat-Farahi786/Blindfold.

1. **Rename the branch to `main`.** The install links and the plugin read `main`. Today the only branch is `claude/sleepy-ritchie-f2c3fj`, and it is already the default.
   Settings → General → **Default branch** → the pencil icon (Rename branch) → type `main` → **Rename branch**.
2. **Make it public.** Settings → General → scroll to **Danger Zone** → **Change repository visibility** → **Change visibility** → **Make public** → confirm each prompt and type the repository name.
3. **Turn on the web pages.** Settings → **Pages** → Build and deployment → Source: **Deploy from a branch** → Branch: **main**, folder **/docs** → **Save**. After a minute the page shows the site URL. That URL serves the pilot leaderboard (`index.html`) and the community board (`community.html`).
4. **Fill the About box.** Go to the repo's front page → the gear icon next to **About** → Description: `Stop your AI agent from searching for its own guess` → Website: tick **Use your GitHub Pages website** → Topics: `claude-code`, `ai-agents`, `llm`, `search`, `hooks`, `research`, `evals` → **Save changes**.
5. **Add the share image.** Settings → General → **Social preview** → **Edit** → **Upload an image** → `docs/social.png` from the repo.
6. **Check that it works**, in a fresh terminal on your Windows machine:
   - `irm https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.ps1 | iex`
   - Open Claude Code and ask a research question.
   - Run `blindfold report`, then `blindfold report --share`.
   - That opens a pre-filled issue. Click **Create**. Within a minute the **Actions** tab runs "community leaderboard" and your row appears in `docs/community.html`.

Before posting:
- Check these facts against [Shapiro's post](https://www.danshapiro.com/blog/2026/12/search-smuggling/), since it couldn't be reached from the build machine: the Seattle therapist question, $447 vs $274, 1,075 runs, 11 models, 79% at the highest setting, and his prompt fix (42/131 → 0/190).
- Post on a weekday morning, US Eastern time, and stay in the thread for the first few hours.

## Show HN

**Title:** Show HN: Blindfold – stop AI agents from searching for their own guesses

**Text:**

Dan Shapiro recently showed that research agents often guess the answer first and then search for the guess (e.g. "therapist rate around $250"), so the search engine "confirms" it. He called it search smuggling. Checking citations doesn't catch it, because the cited pages really do say $250. Only the queries show it.

Blindfold is a small open-source hook for Claude Code that reads every web search before it runs. It flags a query when it contains an amount (or loaded wording like "overpriced") that neither you nor any page the agent has already read supplied. It can warn the agent, block the search, or rewrite it neutrally. It's one Python file plus a word list: no model calls, no network, about 50 ms per search. It works on Windows, macOS and Linux.

Things we learned building it:

- In a small pilot (30 research tasks, 60 runs each for Haiku and Sonnet in Claude Code), 12% of runs smuggled a guess. That's less than in Shapiro's study, and it's often subtle. Asked for "budget noise-cancelling headphones", Sonnet decided on its own that budget meant "under $100" and searched for that, in 9 of 9 recordings.
- Most naive detectors drown in false positives: occupation codes like 21-1013, "top 5%" when the user said "95th percentile", product names in "which X" questions. On 669 labeled real queries, the default checks are 94% precise (17/18) with no misses found. The labels are in the repo.

The benchmark harness is in the repo, so anyone with API keys can run the same 30 tasks on GPT, Gemini or open models. Every query is published so anyone can re-score it. There's also an opt-in `blindfold report --share`, which posts just your model, search count and percentage to a community leaderboard.

Repo: https://github.com/hedayat-farahi786/blindfold

## Reply in Shapiro's HN thread

Thanks for naming this. We turned your definition into a deterministic Claude Code hook. It checks each search query for amounts that neither the user nor any page the agent had already read supplied, then warns, blocks, or rewrites. A prompt line helps, but a hook enforces the rule whatever the model does. Code, and 669 labeled real queries: https://github.com/hedayat-farahi786/blindfold

## Short post (X / LinkedIn)

Your AI agent may be searching for its own guess.

Asked for "budget noise-cancelling headphones", it searched "under $100". Nobody said $100.

Blindfold is an open-source hook that blocks guessed answers in Claude Code's web searches. It runs locally, makes no model calls, and works on Windows, macOS and Linux.

github.com/hedayat-farahi786/blindfold (h/t @danshapiro for naming "search smuggling")
