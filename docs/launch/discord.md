# Claude Discord post (ready to post)

Post it once, in the server's project-sharing channel (read that channel's pinned rules first). Discord
shows the `code` line as code, and the links as clickable.

---

Built a Claude Code hook for search smuggling (Dan Shapiro's term): the agent guesses an answer, then searches for its own guess, and the guess comes back with real citations.

Try it: ask Claude Code "What are good budget noise-cancelling headphones right now? Research it on the web." and check its searches. We ran it 8 times on Haiku and Sonnet: all 8 searched "under $100". Nobody said $100.

customs checks every web search before it goes out. An amount nobody gave, or loaded wording like "overpriced", is caught, and Claude searches again without it. A number you gave stays. Runs locally, no dependencies, open source.

To install, paste this into Claude Code:
`Install customs by following https://github.com/HedayatFarahi/customs/blob/main/INSTALL.md`

It's a pilot and evals so far are Claude-only, so misses and false alarms are the most useful feedback.
Shapiro's post: https://www.danshapiro.com/blog/2026/12/search-smuggling/
