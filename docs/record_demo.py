#!/usr/bin/env python3
"""Make the demo asciicast (v2) for docs/demo.gif.

Two ways, both with nothing scripted but the typing:

1. Replay a recorded session (the default for docs/demo.gif; works on every OS, no network):

    python3 docs/record_demo.py --replay docs/readme/session.json --out docs/demo.cast
    python3 docs/cast_to_gif.py docs/demo.cast docs/demo.gif

   Scene 1 is the real Claude Code session in docs/readme/session.json, word for word, in the
   same layout as the README (docs/brand/visuals.py), revealed step by step in the order it
   happened. Scene 2 is the real output of `customs demo`, produced live by customs.py.
   Only the timing is chosen: searches that were not part of the catch stay collapsed into
   the same dim "... N more searches" line as in the README.

2. Record a live interactive session (macOS/Linux; needs pyte):

    python3 docs/record_demo.py --out demo.cast -- claude --model opus "question"

   Steps (--then) are sent once the screen has been idle for --idle seconds,
   for example --then "/customs:report" --then "/exit".
"""

import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# The SGR codes the cast uses; docs/cast_to_gif.py maps them to the brand palette.
RED, GREEN = "38;2;255;77;61", "38;2;34;197;94"
SGR = {"text": "", "ink": "97", "bold": "1", "dim": "38;5;242",
       "red": "1;" + RED, "redtext": RED, "green": "1;" + GREEN, "greentext": GREEN}


def ansi(runs):
    """[(text, style)] from docs/brand/visuals.py -> one ANSI line."""
    out = []
    for s, st in runs:
        code = SGR[st]
        out.append(("\033[%sm%s\033[0m" % (code, s)) if code else s)
    return "".join(out)


class Cast:
    def __init__(self):
        self.t, self.events = 0.0, []

    def wait(self, s):
        self.t += s

    def out(self, data):
        self.events.append([round(self.t, 3), "o", data])

    def marker(self, label):
        self.events.append([round(self.t, 3), "m", label])

    def type(self, prefix, text, per=0.028, chunk=2):
        self.out(prefix)
        for i in range(0, len(text), chunk):
            self.wait(per * chunk)
            self.out(text[i:i + chunk])


def blocks(lines, plain, rule):
    """Group drawn lines into what appears at once: a call with its wrapped lines, each
    hook result with its continuation lines, the answer, the input box."""
    groups, cur = [], []
    for i, ln in enumerate(lines):
        if ln == rule:              # the input box closes the session: one group
            if cur:
                groups.append(cur)
            groups.append(lines[i:])
            return groups
        p = plain(ln)
        if cur and (not p.strip() or p.startswith(("\u276f", "\u25cf", "  \u23bf", "  \u2026"))):
            groups.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        groups.append(cur)
    return groups


def replay(session_path, out_path, cols):
    sys.path.insert(0, os.path.join(HERE, "brand"))
    sys.path.insert(0, ROOT)
    import visuals as V

    with open(session_path, encoding="utf-8") as f:
        sess = json.load(f)
    lines = V.session_lines(sess, cols)

    # Scene 2: the real coloured output of `customs demo`, as the README's one-liner prints it.
    import customs as C
    C.cli_name = lambda: "python3 customs.py"
    C.hook_installed = lambda: False
    os.environ.pop("CUSTOMS_THEME", None)
    raw = C.render_demo(color=True).split("\n")
    while raw and not raw[-1].strip():
        raw.pop()
    while raw and not raw[0].strip():
        raw.pop(0)
    demo = []
    for ln in raw:
        demo += V.wrap(V.ansi_runs(ln), cols, 19)

    rows = max(len(lines), len(demo) + 2) + 1
    cast = Cast()
    clear = "\033[H\033[2J\033[3J"
    rule = "\033[38;5;242m" + "\u2500" * cols + "\033[0m"

    def show(ln):
        cast.out((rule if ln == V.RULE else ansi(ln)) + "\r\n")

    # Scene 1. The prompt is typed; then each step appears in the order it happened.
    d = datetime.date.fromisoformat(sess["date"])
    cast.marker("title:claude \u00b7 %s \u00b7 customs in %s mode \u00b7 replay of a real session, %s %d, %d"
                % (sess["model_name"], sess["mode"], d.strftime("%b"), d.day, d.year))
    cast.out(clear)
    groups = blocks(lines, V.plain, V.RULE)
    prompt = groups.pop(0)
    first = V.plain(prompt[0])
    cast.type("\033[38;5;242m\u276f\033[0m ", first[2:])
    for ln in prompt[1:]:
        cast.out("\r\n")
        cast.type("", V.plain(ln))
    cast.out("\r\n")
    cast.wait(0.8)
    after_error = False
    for g in groups:
        p = "" if g[0] == V.RULE else V.plain(g[0])
        if not p.strip() and g[0] != V.RULE:
            show(g[0])
            continue
        if after_error:
            cast.wait(2.6)      # let the catch sink in
            after_error = False
        if "more search" in p:
            cast.wait(1.0)
        elif p.startswith("\u25cf Web Search"):
            cast.wait(0.9)
        elif "PreToolUse:WebSearch says" in p:
            cast.wait(0.7)
        elif p.startswith("  \u23bf  Error"):
            cast.wait(0.6)
            after_error = True
        elif p.startswith("\u25cf"):
            cast.wait(1.6)      # the answer
        elif p.startswith("  "):
            cast.wait(0.5)
        else:
            cast.wait(0.3)
        for ln in g:
            show(ln)
    cast.wait(4.5)

    # Scene 2.
    cast.marker("title:python3 customs.py demo")
    cast.out(clear)
    cast.wait(0.4)
    cast.type("\033[38;5;242m$\033[0m ", "python3 customs.py demo", per=0.04, chunk=1)
    cast.wait(0.5)
    cast.out("\r\n\r\n")
    for ln in demo:
        show(ln)
    cast.wait(5.0)
    cast.out("")      # held for 2 s more by cast_to_gif

    header = {"version": 2, "width": cols, "height": rows, "timestamp": int(time.time()),
              "title": "customs: a real catch, replayed from docs/readme/session.json",
              "env": {"TERM": "xterm-256color"}}
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(header) + "\n")
        for e in cast.events:
            f.write(json.dumps(e) + "\n")
    print("replayed %.1fs, %d events, %dx%d -> %s" % (cast.t, len(cast.events), cols, rows, out_path),
          file=sys.stderr)


def record(a, cmd):
    import fcntl
    import pty
    import select
    import struct
    import termios

    import pyte

    screen = pyte.Screen(a.cols, a.rows)
    stream = pyte.ByteStream(screen)
    pid, fd = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "xterm-256color"
        os.environ["COLUMNS"], os.environ["LINES"] = str(a.cols), str(a.rows)
        os.execvp(cmd[0], cmd)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", a.rows, a.cols, 0, 0))

    start = time.time()
    last_out = time.time()
    events = []
    steps = list(a.then)
    accepted = set()

    def send(text):
        for ch in text:
            os.write(fd, ch.encode())
            events.append([round(time.time() - start, 3), "i", ch])
            time.sleep(0.06)  # human-ish typing, visible in the recording

    alive = True
    while alive and time.time() - start < a.max:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            events.append([round(time.time() - start, 3), "o", data.decode("utf-8", "replace")])
            stream.feed(data)
            last_out = time.time()
            text = "\n".join(screen.display)
            for pat in a.accept:
                if pat in text and pat not in accepted:
                    accepted.add(pat)
                    time.sleep(0.5)
                    send("\r")
            continue
        if time.time() - last_out > a.idle:
            if not steps:
                break
            send(steps.pop(0))
            time.sleep(0.3)
            send("\r")
            last_out = time.time()
        try:
            wpid, _ = os.waitpid(pid, os.WNOHANG)
            alive = wpid == 0
        except ChildProcessError:
            alive = False

    try:
        os.kill(pid, 9)
    except OSError:
        pass
    header = {"version": 2, "width": a.cols, "height": a.rows, "timestamp": int(start),
              "env": {"TERM": "xterm-256color"}}
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(header) + "\n")
        for e in events:
            if e[1] == "o":
                f.write(json.dumps(e) + "\n")
    print("\n".join(screen.display), file=sys.stderr)
    print("recorded %.0fs, %d events -> %s" % (time.time() - start, len(events), a.out), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--replay", metavar="SESSION_JSON", help="replay a recorded session (docs/readme/session.json)")
    ap.add_argument("--cols", type=int, default=None)
    ap.add_argument("--rows", type=int, default=32)
    ap.add_argument("--idle", type=float, default=12.0, help="seconds of no output = step done")
    ap.add_argument("--max", type=float, default=600.0)
    ap.add_argument("--then", action="append", default=[], help="text to type after idle")
    ap.add_argument("--accept", action="append", default=[],
                    help="screen text that should be answered with Enter (e.g. a trust prompt)")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.replay:
        replay(a.replay, a.out, a.cols or 64)
        return
    a.cols = a.cols or 100
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("give --replay SESSION_JSON, or a command to record after --")
    record(a, cmd)


if __name__ == "__main__":
    main()
