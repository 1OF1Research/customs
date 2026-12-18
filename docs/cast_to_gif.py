#!/usr/bin/env python3
"""Render an asciicast (v2) as a GIF in the customs style.

    python3 docs/cast_to_gif.py docs/demo.cast docs/demo.gif

Needs Pillow (and fontTools, optional, for symbols the monospace font lacks). No ffmpeg.
Handles what our demo prints: text, newlines, carriage returns, clear-screen and SGR
colours (bold, dim, 38;5;n, 38;2;r;g;b, 31/32/97). Not a full terminal.

The look follows docs/brand/visuals.py: black and white, red only for caught, green only
for cleared. The terminal symbols fonts disagree on (the cursor block, the tool dot, the
result elbow, the prompt chevron, rules) are drawn as shapes. A marker event "title:..."
sets the window title from that point on.
"""

import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

# Dark theme of docs/brand/visuals.py.
OUTER = (0, 0, 0)
PAPER = (10, 10, 10)
LINE = (38, 38, 38)
INK = (255, 255, 255)
TEXT = (237, 237, 237)
MUTED = (163, 163, 163)
RED = (255, 77, 61)
GREEN = (34, 197, 94)
DOT = (51, 51, 51)

SIZE = 21          # px at 1x
LH = 1.5           # line height, in em
SCALE = 2          # draw at 2x, then downsample, for smooth text
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/noto", "/Library/Fonts",
             "/System/Library/Fonts", "C:/Windows/Fonts", os.path.expanduser("~/Library/Fonts")]
FONTS = [("CascadiaMono.ttf", "CascadiaMono.ttf"), ("consola.ttf", "consolab.ttf"),
         ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf"), ("Menlo.ttc", "Menlo.ttc")]
FALLBACK = ["seguisym.ttf", "DejaVuSans.ttf", "Symbola.ttf"]


def find(name):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def load_fonts():
    for reg, bold in FONTS:
        r, b = find(reg), find(bold)
        if r and b:
            px = SIZE * SCALE
            return (ImageFont.truetype(r, px), ImageFont.truetype(b, px, index=1 if b == r and b.endswith(".ttc") else 0),
                    [ImageFont.truetype(p, px) for p in filter(None, map(find, FALLBACK))], r)
    raise SystemExit("no monospace font found (tried %s)" % ", ".join(r for r, _ in FONTS))


REG, BOLD, FALLBACKS, REG_PATH = load_fonts()
try:
    from fontTools.ttLib import TTFont

    MONO_CMAP = set(TTFont(REG_PATH, fontNumber=0).getBestCmap())
except ImportError:
    MONO_CMAP = None
SHAPES = "\u2588\u25cf\u23bf\u276f\u2500\u2502\u256d\u256e\u2570\u256f"


def font_for(c, bold):
    if MONO_CMAP is None or ord(c) in MONO_CMAP or not FALLBACKS:
        return BOLD if bold else REG
    return FALLBACKS[0]


class Term:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.fg, self.bold = None, False
        self.clear()

    def blank(self):
        return [(" ", None, False)] * self.cols

    def clear(self):
        self.grid = [self.blank() for _ in range(self.rows)]
        self.x = self.y = 0

    def newline(self):
        self.y += 1
        if self.y >= self.rows:
            self.grid.pop(0)
            self.grid.append(self.blank())
            self.y = self.rows - 1

    def sgr(self, codes):
        codes = codes or [0]
        i = 0
        while i < len(codes):
            k = codes[i]
            if k == 0:
                self.fg, self.bold = None, False
            elif k == 1:
                self.bold = True
            elif k == 2:
                self.fg = "dim"
            elif k == 22:
                self.bold = False
                if self.fg == "dim":
                    self.fg = None
            elif k == 39:
                self.fg = None
            elif k == 31:
                self.fg = "red"
            elif k == 32:
                self.fg = "green"
            elif k == 97:
                self.fg = "ink"
            elif k == 38 and codes[i + 1:i + 2] == [5]:
                self.fg, i = "dim", i + 2
            elif k == 38 and codes[i + 1:i + 2] == [2] and len(codes) >= i + 5:
                r, g = codes[i + 2], codes[i + 3]
                self.fg, i = ("red" if r > g else "green"), i + 4
            i += 1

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
                self.grid[self.y][self.x] = (c, self.fg, self.bold)
                self.x += 1
            i += 1


def color_of(fg, bold):
    return {"red": RED, "green": GREEN, "dim": MUTED, "ink": INK}.get(fg, INK if bold else TEXT)


def shape(d, c, px, py, cw, ch, color, s):
    lw = max(1, round(1.3 * s))
    mid = py + ch * 0.5
    if c == "\u2588":      # cursor block
        h = SIZE * s * 1.1
        d.rectangle([px + 0.6 * s, mid - h / 2, px + cw - 0.6 * s, mid + h / 2], fill=color)
    elif c == "\u25cf":    # tool / answer dot
        r = SIZE * s * 0.3
        d.ellipse([px + cw / 2 - r, mid - r, px + cw / 2 + r, mid + r], fill=color)
    elif c == "\u23bf":    # result elbow
        x = px + cw * 0.4
        d.line([(x, py), (x, mid), (px + cw * 1.2, mid)], fill=color, width=lw, joint="curve")
    elif c == "\u276f":    # prompt chevron
        a = SIZE * s * 0.33
        d.line([(px + cw * 0.22, mid - a), (px + cw * 0.8, mid), (px + cw * 0.22, mid + a)],
               fill=color, width=round(2 * s), joint="curve")
    elif c == "\u2500":
        d.line([(px, mid), (px + cw, mid)], fill=LINE, width=s)
    elif c == "\u2502":
        d.line([(px + cw / 2, py), (px + cw / 2, py + ch)], fill=color, width=lw)
    else:                  # rounded box corners
        mx, r = px + cw / 2, cw / 2
        box = {"\u256d": ([mx, mid, mx + 2 * r, mid + 2 * r], 180, 270, [mx + r, mid, px + cw, mid], [mx, mid + r, mx, py + ch]),
               "\u256e": ([mx - 2 * r, mid, mx, mid + 2 * r], 270, 360, [px, mid, mx - r, mid], [mx, mid + r, mx, py + ch]),
               "\u2570": ([mx, mid - 2 * r, mx + 2 * r, mid], 90, 180, [mx + r, mid, px + cw, mid], [mx, py, mx, mid - r]),
               "\u256f": ([mx - 2 * r, mid - 2 * r, mx, mid], 0, 90, [px, mid, mx - r, mid], [mx, py, mx, mid - r])}[c]
        d.arc(box[0], box[1], box[2], fill=color, width=lw)
        d.line(box[3], fill=color, width=lw)
        d.line(box[4], fill=color, width=lw)


def draw(term, title, geo):
    s = SCALE
    cw, ch, padx, pady, bar, margin = geo
    W = int(round(term.cols * cw + 2 * padx))
    H = bar + pady + term.rows * ch + pady
    W += (W + 2 * margin) % (2 * s)  # even size at 1x
    img = Image.new("RGB", (W + 2 * margin, H + 2 * margin), OUTER)
    d = ImageDraw.Draw(img)
    x0, y0 = margin, margin
    d.rounded_rectangle([x0, y0, x0 + W, y0 + H], radius=12 * s, fill=PAPER, outline=LINE, width=s)
    d.line([(x0 + s, y0 + bar), (x0 + W - s, y0 + bar)], fill=LINE, width=s)
    for k in range(3):
        cx, cy, r = x0 + (24 + k * 20) * s, y0 + bar / 2, 6 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DOT)
    if title:
        tf = ImageFont.truetype(REG_PATH, int(14.5 * s))
        tw = tf.getlength(title)
        d.text((x0 + (W - tw) / 2, y0 + bar / 2), title, font=tf, fill=MUTED, anchor="lm")
    ox, oy = x0 + padx, y0 + bar + pady
    for y, row in enumerate(term.grid):
        for x, (c, fg, bold) in enumerate(row):
            if c == " ":
                continue
            px, py = ox + x * cw, oy + y * ch
            color = color_of(fg, bold)
            if c in SHAPES:
                shape(d, c, px, py, cw, ch, color, s)
                continue
            d.text((px, py + ch / 2), c, font=font_for(c, bold), fill=color, anchor="lm")
    return img.resize((img.width // s, img.height // s), Image.LANCZOS)


def write_gif(frames, dst):
    """frames: [(PIL image, seconds)] -> an animated GIF on one fixed palette."""
    # One fixed palette for every frame: each brand colour, and the anti-aliasing ramp from the
    # paper to it, so red and green never get merged into grey.
    cols = []
    for c in (INK, TEXT, MUTED, RED, GREEN, LINE, DOT):
        for k in range(1, 21):
            cols.append(tuple(round(PAPER[j] + (c[j] - PAPER[j]) * k / 20.0) for j in range(3)))
    cols = [OUTER, PAPER] + [c for c in dict.fromkeys(cols) if c not in (OUTER, PAPER)]
    pal = Image.new("P", (1, 1))
    flat = [v for c in cols[:256] for v in c]
    pal.putpalette(flat + [0] * (768 - len(flat)))
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im, _ in frames]
    q[0].save(dst, save_all=True, append_images=q[1:], loop=0, optimize=False, disposal=1,
              duration=[max(20, int(round(dur * 1000))) for _, dur in frames])


def main(src, dst, idle=8.0, last=2.0):
    lines = open(src, encoding="utf-8").read().splitlines()
    head = json.loads(lines[0])
    events = [json.loads(l) for l in lines[1:] if l.strip()]
    term = Term(head["width"], head["height"])
    s = SCALE
    cw = REG.getlength("M")
    ch = round(SIZE * s * LH)
    geo = (cw, ch, 32 * s, 26 * s, 44 * s, 28 * s)
    title = head.get("title", "")
    frames = []
    outs = [i for i, e in enumerate(events) if e[1] == "o"]
    for n, i in enumerate(outs):
        t, _, data = events[i]
        for e in events[:i + 1]:
            if e[1] == "m" and e[2].startswith("title:") and e[0] <= t:
                title = e[2][6:]
        term.feed(data)
        nxt = events[outs[n + 1]][0] if n + 1 < len(outs) else None
        dur = last if nxt is None else min(nxt - t, idle)
        if nxt is not None and dur < 0.02:
            continue  # merge very fast events into the next frame
        frames.append((draw(term, title, geo), dur))
    write_gif(frames, dst)
    total = sum(d for _, d in frames)
    print("%d frames, %.1fs, %dx%d -> %s" % (len(frames), total, frames[0][0].width, frames[0][0].height, dst))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
