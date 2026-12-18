# Recording the demo

The README's first terminal, `docs/readme/session-light.svg` and `session-dark.svg`, is a real
Claude Code session (Claude Code 2.1.352, Fable 5.2, customs in block mode, recorded on
December 18, 2026 with `bench/run_claude_code.py --model fable --customs-mode block`, task
`s-seattle-therapist`, run 1). Its prompt, searches, the customs message, the hook error line and
the answer excerpts are copied word for word from `docs/readme/session.json`. Searches that were not
part of the catch are collapsed, in place, into a dim "… N more searches" line; nothing is
reordered. Only the window is drawn, by `docs/brand/visuals.py`, in Claude Code's own layout
(`❯` prompt, `●` tool calls, `⎿` results, the input box and the idle status line, copied from a
real Claude Code 2.1.352 screen; the status line can be set per session with `"status_line"`).
`session-mobile-*.svg` is the same session wrapped at 44 columns for phones. A step can carry a
`"result_line"` (for example Claude Code's "Did 1 search in 5s") and it will be drawn under the call.

Every terminal shares one frame: 880 wide (GitHub's README width), 80 columns of 16.5 px
monospace on 25 px lines, a 44 px title bar, radius 12, a 1 px hairline. `terminal-*.svg` is
`customs demo` drawn from its own coloured output; `agents-*.svg` shows the Claude Code hook and
the Python call with its real output. To rebuild everything, including `docs/brand/social.svg`:

```bash
python3 docs/brand/visuals.py
```

`docs/social.png` is `docs/brand/social.svg` rendered at 1280x640 in a headless
browser. Keep everything inside the 80px safe border GitHub recommends.

## The recorded take

`docs/demo.gif` is a real `claude -p` run with Customs in block mode, rendered
from Claude Code's event stream by `docs/render_stream.py`. Only the typing of
the two commands is simulated. The current take was recorded under the customs name
with Sonnet; it is one of three takes, all of which caught the same guess. To record
a new take:

```bash
CUSTOMS_HOME=/tmp/bf-demo python3 docs/record_demo.py --out demo.cast --cols 112 --rows 38 -- bash docs/demo.sh
python3 docs/cast_to_gif.py demo.cast docs/demo.gif   # needs Pillow and ffmpeg; fonttools for symbols
```

`DEMO_PROMPT` and `DEMO_MODEL` change the question and model. Agents don't
smuggle on every run, so record a few takes and keep one with a catch.

To record the interactive Claude Code UI on your own machine instead:

```bash
asciinema rec demo.cast   # then run claude, ask the question, exit
python3 docs/cast_to_gif.py demo.cast docs/demo.gif
```
