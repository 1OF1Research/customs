---
description: Show the customs search-smuggling report (add --all, --days N, or --last for the latest session's receipt)
allowed-tools: Bash(sh:*)
---
!`sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" report $ARGUMENTS`

Show the Customs output above to the user exactly as printed, inside a code block. Add nothing else.
