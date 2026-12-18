#!/usr/bin/env python3
"""Record a real interactive Claude Code session as an asciicast (v2).

Nothing is scripted except the keystrokes a person would type: the agent's
searches and the verdicts of customs are live. Render to GIF with docs/cast_to_gif.py:

    python3 docs/record_demo.py --out demo.cast -- claude --model opus "question"
    python3 docs/cast_to_gif.py demo.cast docs/demo.gif

Steps (--then) are sent once the screen has been idle for --idle seconds,
for example --then "/customs:report" --then "/exit".
"""

import argparse
import fcntl
import json
import os
import pty
import select
import struct
import sys
import termios
import time

import pyte


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=100)
    ap.add_argument("--rows", type=int, default=32)
    ap.add_argument("--idle", type=float, default=12.0, help="seconds of no output = step done")
    ap.add_argument("--max", type=float, default=600.0)
    ap.add_argument("--then", action="append", default=[], help="text to type after idle")
    ap.add_argument("--accept", action="append", default=[],
                    help="screen text that should be answered with Enter (e.g. a trust prompt)")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd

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


if __name__ == "__main__":
    main()
