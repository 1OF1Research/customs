# OpenCode lists

## 1. OpenCode's ecosystem page (now)

The page says: "Want to add your OpenCode related project to this list? Submit a PR." Docs PRs need no linked
issue. Their CONTRIBUTING asks for a short description in your own words.

- Repo: anomalyco/opencode, base branch `dev`
- File: `services/site/src/docs/v1/content/ecosystem.mdx`, at the end of the Plugins table
- Row:

```text
| [customs](https://github.com/HedayatFarahi/customs) | Catch guessed prices and loaded wording in websearch and webfetch queries before they are sent |
```

- Commit and PR title: `docs: add customs to ecosystem plugins`
- PR description: `Adds customs, an OpenCode plugin that checks websearch and webfetch queries for amounts or loaded wording nobody gave, before they are sent. Setup for OpenCode is in the README.`

## 2. awesome-opencode (from about January 17, 2027)

Rules: 25 stars and a repo at least 30 days old (first commit December 18, 2026). One YAML file in
`data/plugins/customs.yaml`:

```yaml
name: customs
repo: https://github.com/HedayatFarahi/customs
tagline: Catches guessed prices and loaded wording in web searches before they are sent
description: A plugin that checks each websearch and webfetch query against what the user said and what the agent has read. Amounts nobody gave and loaded wording are caught, and the agent searches again without them. Runs locally, no dependencies. OpenCode V1.
```
