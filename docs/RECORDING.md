# Recording the demo

`docs/demo.gif` is a real `claude -p` run with Blindfold in block mode, rendered
from Claude Code's event stream by `docs/render_stream.py`. Only the typing of
the two commands is simulated. To record a new take:

```bash
BLINDFOLD_HOME=/tmp/bf-demo python3 docs/record_demo.py --out demo.cast --cols 112 --rows 33 -- bash docs/demo.sh
agg --idle-time-limit 2 --last-frame-duration 8 --font-size 15 --theme monokai demo.cast docs/demo.gif
```

`DEMO_PROMPT` and `DEMO_MODEL` change the question and model. Agents don't
smuggle on every run, so record a few takes and keep one with a catch.

To record the interactive Claude Code UI on your own machine instead:

```bash
asciinema rec demo.cast   # then run claude, ask the question, exit
agg demo.cast docs/demo.gif
```
