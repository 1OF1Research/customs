# Changelog

All notable changes to customs. Versions follow [Semantic Versioning](https://semver.org/).

## 0.4.0 — 2026-12-19

- Codex CLI, Gemini CLI and OpenCode: tested live. `customs install` sets them up when they're installed
  (Codex asks you to approve the hook once with `/hooks`).
- Detection: "budget 800 1000" is now caught; a size like "price 13 inch" is no longer read as a price.
- Detection: false alarms on 1,029 replayed real searches went from 14 to 0, with every real guess still caught.
  New: more currencies and decimal commas, and a bare number right after price words ("sell for 500").
- Claude Code block mode shows one short line; the instruction reaches the model as context.
- Sturdier: long queries and large transcripts can no longer stall the hook.
- Onboarding: a home screen, `install --dry-run`, a clean uninstall, and clear next steps after installing.
- `customs doctor` checks every agent: it sends a test search through each installed hook and says how to fix anything off.
- The Claude Code plugin lives in `plugin/`.
- Installers download from the latest GitHub release, so downloads are counted by GitHub, not by customs.
- `examples/` for agents you build yourself.

## 0.3.0 — 2026-12-18

- Renamed from Blindfold to customs. Apache-2.0 license.
- Claude Code hook with warn, block, rewrite and observe modes; `customs check`, `demo` and `report`.
- The Smuggle Index pilot and the opt-in community leaderboard.
