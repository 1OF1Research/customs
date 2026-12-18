# Recording the demo

The README's first terminal, `docs/readme/session-light.svg` and `session-dark.svg`, is a real
Claude Code session (Fable 5.2, customs in block mode, recorded with
`bench/run_claude_code.py --model fable --customs-mode block`). Its prompt, searches, the customs
message and the answer excerpts are copied word for word from `docs/readme/session.json`; only the
window and the layout are drawn, by `docs/brand/visuals.py` (with every other README visual and
`docs/brand/social.svg`). `terminal-*.svg` is `customs demo` drawn from its own coloured output.
To rebuild:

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
