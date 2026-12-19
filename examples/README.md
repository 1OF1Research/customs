# Using customs with any agent

Claude Code, Codex CLI, Gemini CLI and OpenCode get customs automatically ([the install line](../README.md#install)).
Any other agent that makes its own search calls can check each query first with a few lines of code. These
are integration patterns, not hooks: your code calls customs, then decides what to send.
Agents that run search entirely on the provider's side can't be checked this way.

| File | For | What it shows |
| --- | --- | --- |
| [`python_guard.py`](python_guard.py) | Python agents | `guarded_search(query, context, search_fn, mode)` with `from customs import check` |
| [`tool_loop.py`](tool_loop.py) | any LLM tool-calling loop | a caught `web_search` call returns the `instruction` as the tool result, so the model retries with the neutral query |
| [`node_guard.mjs`](node_guard.mjs) | Node / TypeScript | spawns `customs.py check --json`, no npm packages |
| [`cli_guard.sh`](cli_guard.sh) | any language, POSIX shell | `customs check --json` exit codes and fields |
| [`cli_guard.ps1`](cli_guard.ps1) | any language, PowerShell 5.1+ | the same, with `ConvertFrom-Json` |

Every example runs offline with a fake search that prints what would be searched:

```
python3 examples/python_guard.py
python3 examples/tool_loop.py
node examples/node_guard.mjs
sh examples/cli_guard.sh
powershell -File examples/cli_guard.ps1
```

On Windows, run the Python ones with `py -3` (a plain `python` can be the Microsoft Store stub):

```powershell
py -3 examples/python_guard.py
py -3 examples/tool_loop.py
```

## The contract

`customs check --json "QUERY" -c "CONTEXT"` exits 0 when the search is cleared and 1 when
it is caught (anything else means customs could not run). It prints one JSON object:

- `verdict`: `"held"` (caught) or `"clear"`
- `display`: one plain line to show, for example `[█] customs: "$800" is an amount nobody gave. Search instead: best laptop`
- `instruction`: what to tell the model when caught (`null` when cleared)
- `neutral`: the query without the guess
- `guesses`, `grounded`, `notes`: the details

`CONTEXT` is everything the agent was given: the user's messages and any pages or tool
output it has read. A value found there was given, so it stays.

## Modes

The examples use the same names as the hook:

- `warn`: search as written and show the catch
- `block`: send nothing; give the model the `instruction` so it can search again
- `rewrite`: send `neutral` instead (falls back to block when less than two words are left)
