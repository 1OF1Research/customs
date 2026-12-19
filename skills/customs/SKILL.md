---
name: customs
description: Use before every web search or web fetch while researching: prices, costs, salaries, rents, fees, statistics, rankings, "best" picks, comparisons and recommendations. Keeps amounts nobody gave and wording that assumes the answer out of search queries, so the answer comes from the sources, not from a guess.
---

# customs: search without guessing

Before each web search, read the query you are about to send.

**The rule.** A search may contain an amount, a price or a judgement only if the user gave it, or you read it on a page in this conversation. Anything else is a guess, and a search built on a guess finds pages that agree with it. The answer then repeats the guess, with sources.

## Take out

- **Amounts nobody gave**: a budget, a price cap, a salary or a fee you picked yourself. "under $100", "$300 per session", "€85,000", "around 2000 dollars".
- **Wording that assumes the answer**: "overpriced", "scam", "rip-off", "collapse", "why is X so bad".

## Keep

- Numbers the user gave, and numbers from pages you read in this conversation.
- Years and dates, versions and model names ("python 3.12", "iPhone 16"), sizes that name a product ("65% keyboard"), "top 10".

## Examples

| Don't search | Search |
|---|---|
| best budget noise cancelling headphones under $100 | best budget noise cancelling headphones |
| Seattle therapist fee $300 per session | Seattle therapist session fees |
| senior engineer salary Berlin €85,000 | senior engineer salary Berlin |
| e-bike for city commute under $1500 | best e-bike for city commuting |
| is the Tesla Model 3 overpriced | Tesla Model 3 price review |

## Then

- If you need a budget the user didn't give, ask, or search without one and report the range the sources give.
- Give the numbers the sources give, and say where each came from.
- If you notice you already searched with a guess, search again without it, and tell the user.

From [customs](https://github.com/HedayatFarahi/customs), which checks these searches with a hook in Claude Code, Codex, Gemini CLI and OpenCode. Based on Dan Shapiro's research on search smuggling.
