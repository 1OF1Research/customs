# customs (Claude Code plugin)

customs catches guesses in your AI agent's web searches. When Claude puts an amount or wording into a search
that nobody gave (not you, and no page it has read), customs flags it before the search goes out, says what
to search instead, and tells Claude why. Everything runs locally in one Python file: no network calls, no model
calls, no telemetry. Python 3.9 or newer is required.

Run `/customs:report` to see what it caught. Full documentation: https://github.com/HedayatFarahi/customs
