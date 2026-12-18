#!/usr/bin/env python3
"""Render an asciinema v2 cast as a GIF in the customs style.

    python3 docs/cast_to_gif.py docs/demo.cast docs/demo.gif

Needs Pillow and ffmpeg. Handles what our demo prints: text, newlines,
carriage returns, clear-screen and SGR colors. Not a full terminal.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

BG = (10, 10, 10)          # Night
WINDOW = (17, 17, 17)
FG = (217, 217, 214)       # Fog
BRIGHT = (245, 245, 243)   # Paper
DIM = (110, 110, 110)      # Steel
GREEN = (126, 204, 150)
RED = (240, 128, 120)
COLORS = {31: RED, 32: GREEN, 33: (230, 200, 120), 36: (130, 200, 220)}

FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/noto",
             "/Library/Fonts", "C:/Windows/Fonts"]
SIZE = 15
SCALE = 2  # draw at 2x, then downsample, for smooth text


def find_font(names):
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    raise SystemExit("font not found: %s" % names)


REG = ImageFont.truetype(find_font(["DejaVuSansMono.ttf"]), SIZE * SCALE)
BOLD = ImageFont.truetype(find_font(["DejaVuSansMono-Bold.ttf"]), SIZE * SCALE)
FALLBACK_PATHS = [find_font(["DejaVuSans.ttf"])]
for _extra in ("/usr/share/fonts/truetype/freefont/FreeSans.ttf",):
    if os.path.exists(_extra):
        FALLBACK_PATHS.append(_extra)
FALLBACKS = [ImageFont.truetype(p, SIZE * SCALE) for p in FALLBACK_PATHS]
try:
    from fontTools.ttLib import TTFont

    def _cmap(path):
        return set(TTFont(path, fontNumber=0).getBestCmap())

    MONO_CMAP = _cmap(find_font(["DejaVuSansMono.ttf"]))
    FALLBACK_CMAPS = [_cmap(p) for p in FALLBACK_PATHS]
except ImportError:  # fontTools is optional; without it, symbols may show as boxes
    MONO_CMAP, FALLBACK_CMAPS = None, []
    sys.stderr.write("note: fontTools is not installed, so symbols the monospace font lacks (such as the "
                     "hand in 'held this search') will render as boxes. pip install fonttools\n")


def font_for(c, bold):
    if MONO_CMAP is None or ord(c) in MONO_CMAP:
        return BOLD if bold else REG
    for f, cm in zip(FALLBACKS, FALLBACK_CMAPS):
        if ord(c) in cm:
            return f
    return REG


class Term:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.clear()
        self.fg, self.bold, self.dim = None, False, False

    def clear(self):
        self.grid = [[(" ", None, False, False)] * self.cols for _ in range(self.rows)]
        self.x = self.y = 0

    def newline(self):
        self.y += 1
        if self.y >= self.rows:
            self.grid.pop(0)
            self.grid.append([(" ", None, False, False)] * self.cols)
            self.y = self.rows - 1

    def sgr(self, params):
        for p in (params or [0]):
            if p == 0:
                self.fg, self.bold, self.dim = None, False, False
            elif p == 1:
                self.bold = True
            elif p == 2:
                self.dim = True
            elif p in COLORS:
                self.fg = p

    def feed(self, data):
        i = 0
        while i < len(data):
            c = data[i]
            if c == "\x1b":
                m = re.match(r"\x1b\[([0-9;]*)([A-Za-z])", data[i:])
                if m:
                    params = [int(x) for x in m.group(1).split(";") if x]
                    if m.group(2) == "m":
                        self.sgr(params)
                    elif m.group(2) == "J" and (params or [0])[0] in (2, 3):
                        self.clear()
                    elif m.group(2) == "H":
                        self.x = self.y = 0
                    i += len(m.group(0))
                    continue
            elif c == "\n":
                self.newline()
            elif c == "\r":
                self.x = 0
            else:
                if self.x >= self.cols:
                    self.x = 0
                    self.newline()
                self.grid[self.y][self.x] = (c, self.fg, self.bold, self.dim)
                self.x += 1
            i += 1


def draw(term, cw, ch, pad, bar):
    W = term.cols * cw + pad * 2
    H = term.rows * ch + pad * 2 + bar
    img = Image.new("RGB", (W + 2 * pad, H + 2 * pad), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad, pad, pad + W, pad + H], radius=14 * SCALE, fill=WINDOW,
                        outline=(34, 34, 34), width=SCALE)
    for k in range(3):
        cx = pad + 22 * SCALE + k * 20 * SCALE
        cy = pad + bar // 2 + 2 * SCALE
        r = 6 * SCALE
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(48, 48, 48))
    ox, oy = pad * 2, pad + bar + pad
    for y, row in enumerate(term.grid):
        for x, (c, fg, bold, dim) in enumerate(row):
            if c == " ":
                continue
            px, py = ox + x * cw, oy + y * ch
            color = DIM if dim else COLORS.get(fg, BRIGHT if bold else FG)
            if c in "█▀▄░":
                if c == "█":
                    d.rectangle([px, py, px + cw - 1, py + ch - 1], fill=color)
                elif c == "▀":
                    d.rectangle([px, py, px + cw - 1, py + ch // 2 - 1], fill=color)
                elif c == "▄":
                    d.rectangle([px, py + ch // 2, px + cw - 1, py + ch - 1], fill=color)
                else:
                    d.rectangle([px + 1, py + ch // 4, px + cw - 2, py + ch * 3 // 4], fill=(40, 40, 40))
                continue
            lw = max(1, SCALE)
            mx, my = px + cw // 2, py + ch // 2
            if c in "│─╭╮╰╯⎿":
                if c == "│":
                    d.line([mx, py, mx, py + ch], fill=color, width=lw)
                elif c == "─":
                    d.line([px, my, px + cw, my], fill=color, width=lw)
                elif c == "⎿":
                    d.line([mx, py, mx, my], fill=color, width=lw)
                    d.line([mx, my, px + cw, my], fill=color, width=lw)
                else:
                    r = cw // 2
                    box = {"╭": ([mx, my, mx + 2 * r, my + 2 * r], 180, 270, [mx + r, my, px + cw, my], [mx, my + r, mx, py + ch]),
                           "╮": ([mx - 2 * r, my, mx, my + 2 * r], 270, 360, [px, my, mx - r, my], [mx, my + r, mx, py + ch]),
                           "╰": ([mx, my - 2 * r, mx + 2 * r, my], 90, 180, [mx + r, my, px + cw, my], [mx, py, mx, my - r]),
                           "╯": ([mx - 2 * r, my - 2 * r, mx, my], 0, 90, [px, my, mx - r, my], [mx, py, mx, my - r])}[c]
                    d.arc(box[0], box[1], box[2], fill=color, width=lw)
                    d.line(box[3], fill=color, width=lw)
                    d.line(box[4], fill=color, width=lw)
                continue
            font = font_for(c, bold)
            d.text((px, py + 2 * SCALE), c, font=font, fill=color)
    return img.resize((img.width // SCALE, img.height // SCALE), Image.LANCZOS)


def main(src, dst, idle=2.0, last=8.0):
    lines = open(src, encoding="utf-8").read().splitlines()
    head = json.loads(lines[0])
    events = [json.loads(l) for l in lines[1:] if l.strip()]
    term = Term(head["width"], head["height"])
    left, top, right, bottom = REG.getbbox("M")
    cw = int(REG.getlength("M"))
    ch = int(SIZE * SCALE * 1.45)
    pad, bar = 14 * SCALE, 30 * SCALE
    tmp = tempfile.mkdtemp()
    frames, t_prev, n = [], 0.0, 0
    for i, (t, kind, data) in enumerate(events):
        if kind != "o":
            continue
        term.feed(data)
        t_next = events[i + 1][0] if i + 1 < len(events) else t + last
        dur = min(t_next - t, idle) if i + 1 < len(events) else last
        if dur < 0.02 and i + 1 < len(events):
            continue  # merge very fast events (typing) into the next frame
        path = os.path.join(tmp, "f%04d.png" % n)
        draw(term, cw, ch, pad, bar).save(path)
        frames.append((path, max(dur, 0.02)))
        n += 1
    listing = os.path.join(tmp, "list.txt")
    with open(listing, "w") as f:
        for p, dur in frames:
            f.write("file '%s'\nduration %.3f\n" % (p, dur))
        f.write("file '%s'\n" % frames[-1][0])
    subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                           "-i", listing, "-vf",
                           "split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];"
                           "[b][p]paletteuse=dither=none", "-loop", "0", dst])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
