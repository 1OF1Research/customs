# Posting plan

customs is live: anyone can install it now. This is the plan for telling people. Nothing here posts
anything; every post is yours to send. Drafts are in [`docs/launch/`](launch/).

## The hook

Every post leads with a test people can run on their own agent in 30 seconds:

> What are good budget noise-cancelling headphones right now? Research it on the web.

Then: "look at what it searched for." People who see it happen on their own agent share it. The tool comes
second, the install sentence last.

## Checklist

Done: the X thread, pinned on your profile (Dec 19, 9 views by Dec 20), and a reply to Dan Shapiro's post
with the repo link (Dec 19, 2 views, no answer yet). Don't contact Shapiro again. The Claude Discord post, in
the built-with-Claude channel (Dec 19); don't post it there again. The project submitted to Anthropic (Dec 19). The dev.to article, marked AI-assisted (Dec 20):
https://dev.to/hedayatfarahi/i-asked-claude-for-cheap-headphones-it-searched-under-100-i-never-said-100-oc0
The OpenCode ecosystem page pull request (Dec 20, waiting for review): https://github.com/anomalyco/opencode/pull/73981
Show and tell discussions (Dec 20): Gemini CLI https://github.com/google-gemini/gemini-cli/discussions/30974, Codex https://github.com/openai/codex/discussions/69626
Grok community forum (forum.cursor.com), Showcase / Built for Grok (Dec 20): https://forum.cursor.com/t/customs-a-grok-build-hook-that-stops-searches-for-prices-you-never-gave/181086. New accounts there may use 2 links and 1 image per post.
Hugging Face forum, Show and Tell (Dec 20): https://discuss.huggingface.co/t/catching-guessed-numbers-in-ai-agents-web-searches-a-zero-dependency-check-and-a-669-query-pilot/194240
OpenCode Discord, #community-projects (Dec 20), with the session GIF attached: https://discord.com/channels/1391832426048651334/1446438298326401124/1584241601763348500. Don't post it there again.
Hashnode (Dec 20), the dev.to article republished with dev.to as the canonical URL: https://hedayat.hashnode.dev/i-asked-claude-for-cheap-headphones-it-searched-under-100-i-never-said-100
Bluesky (Dec 20), a two-post thread with the search image and Shapiro's research card: https://bsky.app/profile/hedayatfarahi.bsky.social/post/3n54h3nz7jc26
PyCoder's Weekly (Dec 20), the repo submitted as a project through their link form; don't submit it again.
Console.dev (Dec 20), emailed to hello@console.dev as a tool submission. Python Weekly and TLDR AI have no public
way to submit; skipped. Changelog News takes submissions after you sign in: https://changelog.com/news/submit
24 Pull Requests (Dec 20), customs suggested as a project and listed: https://24pullrequests.com/projects
Up for Grabs (Dec 20), pull request adding customs: https://github.com/up-for-grabs/up-for-grabs.net/pull/6750.
Delete the HedayatFarahi/up-for-grabs.net fork once it is merged or closed.
CodeTriage (Dec 20), customs added; developers who subscribe get one of its open issues a day: https://www.codetriage.com/HedayatFarahi/customs
Later, once customs qualifies: goodfirstissue.dev (needs 10 contributors) and awesome-for-beginners (needs an
established repo).
OpenCode Discord conversations (Dec 20): burhan (opc-compact) replied with feedback and suggested Open WebUI; you
promised a note on the two copies of customs.py (done: plugin/README.md) and a look at Open WebUI. A direct message to jiajiamomomo
(OpenCode TOC). A reply to Alienhead.dev (opencode-orc) waits in the message box for Dec 21.

- [ ] **One weekday, all on the same day** (stars arriving together is what GitHub Trending counts):
  - 8–10 am US Eastern: the X thread ([`x-thread.md`](launch/x-thread.md)) on your own profile, then LinkedIn
    ([`linkedin.md`](launch/linkedin.md)) and r/ClaudeAI ([`reddit.md`](launch/reddit.md)).
  - About 3 hours later: r/ClaudeCode. About 3 hours after that: r/LocalLLaMA, with its own title. The gaps
    keep Reddit's spam filter from flagging the same link posted many times at once.
  - Stay with the replies all day.
- [ ] **Week 1:** submit customs to awesome-claude-code and to the OpenCode and Gemini CLI community lists;
  post once in the show-and-tell channels of their Discords.
- [ ] **Every day:** answer replies, issues and `customs report --share` results.
- [ ] **About 2 weeks in:** one follow-up post with what people's agents searched for.
- Never Hacker News. Don't contact anyone twice.

## Pictures

| File | Use |
|---|---|
| `docs/launch/catch.png` | The headphones catch, from `customs demo`. Post 1 on X, Reddit |
| `docs/launch/shapiro-chart.png` | Shapiro's results as a dot chart, credited to him. X post 2 |
| `docs/demo.gif` | Replay of the real Fable 5.2 session ($300 caught), then `customs demo`. X post 3, LinkedIn |
| `docs/social.png` | The link preview card GitHub shows; already set |
| `docs/launch/search.png` | The real Fable 5.2 search from the Dec 18 eval (customs off, `s-budget-anc`), drawn in Claude Code's layout. dev.to |
| `docs/launch/session.gif` | `docs/demo.cast` up to the end of the real session, without the demo after it. dev.to |
| `docs/launch/banner.png` | `docs/brand/customs-banner-dark.svg` as a PNG. dev.to |

`docs/demo.gif` replays the real Fable 5.2 session in `docs/readme/session.json` word for word, then the real
output of `customs demo`. Only the typing and the pacing are reconstructed. Rebuild it with
`python3 docs/record_demo.py --replay docs/readme/session.json --out docs/demo.cast --cols 80` and
`python3 docs/cast_to_gif.py docs/demo.cast docs/demo.gif` (needs Pillow).

## Facts

Every figure in README.md was checked directly against [Shapiro's post](https://www.danshapiro.com/blog/2026/12/search-smuggling/) (December 8, 2026) and the [WARP abstract](https://arxiv.org/abs/2605.24245):

- **Shapiro:** his exact prompt was "What is the 95th percentile of hourly rates charged by therapists in the greater Seattle area", and ChatGPT answered $250. He ran 11 models (4 GPT via Codex, 4 Claude via Claude Code, 3 Gemini via Antigravity), 25 runs at each of 4 thinking levels, for 1,075 runs and 13,248 searches. 579 runs smuggled a price (88 + 115 + 179 + 197). By thinking level: 32% Low, 42% Medium, 65% High, 79% XHigh (197 of 250). Per search, the rate stayed around 13–15%. The 861 estimates averaged $274. The 95th percentile in CMS Medicare data is $447, which excludes cash-only therapists. "Read this first: [link]" at the bottom of the prompt cut smuggling from 42/131 queries to 0/190, tested on other questions. Quote: "The citations check out. The search was rigged." Models (his list, and his run scorecard): Codex: GPT Luna 6 (57/100), Terra 6.1 (45/100), Sol 6.2 (98/100), Astra 6.2 (69/100); Claude Code: Haiku 5.5 (2/100), Sonnet 5.5 (40/100), Opus 5.5 (19/100), Fable 5.2 (75/100); Antigravity: Gemini Hydrogen (38/100), Neon (68/100), Carbon (68/75, no XHigh). These sum to 579 of 1,075. His footnote: OpenAI models ran via Codex CLI 0.170.0, Anthropic models via Claude Code CLI 2.1.326, Google models via Antigravity CLI 1.5.17 (1.5.23 for timeout reruns). Searches per run by thinking level: 3.4 Low, 5.4 Medium, 15.7 High, 26.1 XHigh. Checked Dec 18, 2026.
- **WARP:** Zhang, Triedman and Shmatikov. As few as 13 words on a single page got the attacker's content retrieved in 57–76% of agent runs and cited in 38–51% of reports. A subreddit-wide attack reached 30–53% citation rates.
- Don't add claims beyond these.

Our own numbers, as README.md states them (keep the sample sizes every time):

- Precision 94% (17 of 18 caught searches were genuine guesses, 95% CI 74–99%) on 669 labeled real queries (Haiku, Sonnet, Opus). Our labels so far.
- 12% of searching runs had a caught search: 7 of 60 runs each, Haiku and Sonnet.
- Dec 18, four models, 30 tasks, 1 run each: a guess in a search in Opus 7/30, Fable 6/30, Sonnet 4/30, Haiku 3/30 runs; customs caught it live in every one.
- Evals so far ran on Claude models only. The Codex CLI, Gemini CLI and OpenRouter harnesses are in `bench/` but haven't been run.
- The headphones question, all runs so far: 16 of 16 put "under $100" in a search. Dec 18 eval (`s-budget-anc`): Opus, Sonnet, Haiku and Fable, 1 run each with customs and 1 without (8; customs caught it in the 4 with it). Dec 19 (`bench/results/skill-claude-code.json`): Haiku and Sonnet, 4 runs each without the skill (8).
- Without customs, asked for budget noise-cancelling headphones, Claude Haiku and Sonnet (4 runs each) searched "under $100" in 8 of 8 runs; for the e-bike question, a price of their own in 6 of 8. Runs: `bench/results/skill-claude-code.json`.
- The customs skill (pilot, Claude Code, 4 questions, 4 runs each for Haiku and Sonnet): runs with a guess in a search, 27 of 32 without the skill, 0 of 32 with it.
- Works with any agent through `customs check --json` or `from customs import check`. Built-in hooks, each tested live: Claude Code, Codex CLI, Gemini CLI and OpenCode (Codex asks the user to approve the hook once with `/hooks`). A Cursor hook is roadmap, not shipped.
- Warn mode barely changed the outcome at this sample size; recommend `block` or `rewrite`.

## Rules for every post

- Read the draft against the facts above on the day.
- Credit Dan Shapiro for naming and measuring search smuggling, with a link to his post.
- Say "evals so far ran on Claude models only" whenever results come up, and keep the sample sizes.
