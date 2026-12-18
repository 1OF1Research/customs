#!/usr/bin/env python3
"""Build every README visual from one set of brand tokens.

    python3 docs/brand/visuals.py          # writes docs/readme/*.svg and docs/brand/social.svg

Each visual comes in a dark and a light variant for <picture>. GitHub shows
SVGs through <img>, which never loads web fonts, so type uses system font
stacks and monospace text is pinned with textLength so layout is identical
on every OS. Terminal symbols that fonts disagree on (the cursor block, the
tool dot, the result elbow, the prompt chevron) are drawn as shapes.

The brand is black and white. Red means caught (a guess), green means cleared,
and neither appears for anything else. The mark is [▮] from logo.py.

Every visual is 880 wide, the width GitHub gives a README on desktop, so text
renders near 1:1: terminal text at 16.5 px on an 80-column grid, headlines at
30 px and up, nothing under 13 px. Every terminal shares one frame.

- session-*.svg is a real Claude Code session, drawn from docs/readme/session.json
  word for word (see docs/RECORDING.md). Only the window is drawn.
- terminal-*.svg is `customs demo` itself, drawn from its own coloured output.
- agents-*.svg is the Claude Code hook and the Python call, with real output.

Every figure here is taken from README.md, which was checked against the
sources (see docs/LAUNCH.md).
"""

import json
import os
import re
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
OUT = os.path.join(DOCS, "readme")
SESSION = os.path.join(OUT, "session.json")
sys.path.insert(0, HERE)
import logo  # noqa: E402  (the mark and wordmark geometry)

SANS = ("-apple-system, BlinkMacSystemFont, 'Segoe UI Variable Display', 'Segoe UI', "
        "Inter, Helvetica, Arial, sans-serif")
MONO = "ui-monospace, 'SF Mono', SFMono-Regular, 'Cascadia Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# The site's tokens. Red only for a guess, green only for cleared.
THEMES = {
    "dark": dict(paper="#0A0A0A", line="#262626", ink="#FFFFFF", text="#EDEDED", muted="#A3A3A3",
                 faint="#737373", red="#FF4D3D", green="#22C55E", redbg="#2E1411", dot="#333333",
                 tile="#FFFFFF", tileink="#0A0A0A", tilemuted="#737373"),
    "light": dict(paper="#FFFFFF", line="#E5E5E5", ink="#0A0A0A", text="#171717", muted="#737373",
                  faint="#A3A3A3", red="#E5372B", green="#16A34A", redbg="#FDECEA", dot="#E5E5E5",
                  tile="#0A0A0A", tileink="#FFFFFF", tilemuted="#A3A3A3"),
}

W = 880          # every visual
CW = 0.6         # monospace advance, in em, enforced with textLength


def svg(w, h, body, title, desc):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'role="img" aria-labelledby="t d" fill="none">\n<title id="t">%s</title><desc id="d">%s</desc>\n'
            '<style>.s{font-family:%s}.m{font-family:%s;font-variant-ligatures:none}</style>\n%s\n</svg>\n'
            % (w, h, w, h, escape(title), escape(desc), SANS, MONO, body))


def fmt(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def mono(x, y, s, size, fill, weight=400, extra="", anchor=None):
    """Monospace text whose width is pinned to len * 0.6em on every platform."""
    a = ' text-anchor="%s"' % anchor if anchor else ""
    return ('<text class="m" x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s" textLength="%s" '
            'lengthAdjust="spacingAndGlyphs" xml:space="preserve"%s%s>%s</text>'
            % (fmt(float(x)), fmt(float(y)), fmt(size), weight, fill, fmt(len(s) * size * CW), a, extra,
               escape(s)))


def label(x, y, s, fill, anchor=None, size=13, ls=1.2):
    """Small caps label: mono, tracked."""
    a = ' text-anchor="%s"' % anchor if anchor else ""
    return ('<text class="m" x="%s" y="%s" font-size="%s" font-weight="500" fill="%s" letter-spacing="%s"%s>%s</text>'
            % (fmt(x), fmt(y), size, fill, ls, a, escape(s)))


def sans(x, y, s, size, fill, weight=400, anchor=None, ls=None):
    a = ' text-anchor="%s"' % anchor if anchor else ""
    l = ' letter-spacing="%s"' % ls if ls is not None else ""
    return ('<text class="s" x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s"%s%s>%s</text>'
            % (fmt(float(x)), fmt(float(y)), size, weight, fill, a, l, escape(s)))


def head(x, y, s, size, fill, anchor=None):
    """Display type: sans, heavy, tracked tight."""
    return sans(x, y, s, size, fill, 700, anchor=anchor, ls=fmt(-size * 0.035))


def card(x, y, w, h, c, fill=None):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="12" fill="%s" stroke="%s"/>'
            % (fmt(x + 0.5), fmt(y + 0.5), fmt(w - 1), fmt(h - 1), fill or c["paper"], c["line"]))


def mark(x, y, h, ink, red):
    """The [▮] mark, h pixels tall (0.75 h wide), top-left at x, y."""
    body = ('<path fill="{0}" d="{1}"/><path fill="{0}" d="{2}"/>'.format(ink, *logo.BRACKETS)
            + logo.CURSOR.format(red))
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (fmt(x), fmt(y), fmt(h / 32.0), body)


def lockup(x, y, h, ink, red):
    """The display lockup, h pixels tall. Returns (svg, width in px)."""
    word, right = logo.word(ink, "display")
    s = h / 32.0
    return ('<g transform="translate(%s %s) scale(%s)">%s%s</g>'
            % (fmt(x), fmt(y), fmt(s), logo.mark(ink, red), word), right * s)


# --------------------------------------------------------------------------
# A search field with one caught guess, and the verdict under it.
# --------------------------------------------------------------------------

HEAD1, HEAD2 = "Your AI agent made up a number.", "Then it searched for proof."
TAGLINE = "catches guesses in your AI agent's web searches"
QUERY, GUESS = "senior engineer salary Berlin \u20ac85,000", "\u20ac85,000"
ASKED = "What do senior engineers make in Berlin?"
REASON = "is an amount nobody gave."
INSTEAD = "senior engineer salary Berlin"


def guess_bg(x, base, n, size, c):
    adv = size * CW
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="4" fill="%s"/>'
            % (fmt(x - 4), fmt(base - size * 0.95), fmt(n * adv + 8), fmt(size * 1.32), c["redbg"]))


def search_field(x, y, w, h, size, c):
    """Hairline field, magnifier, the query with its guess in red, and [▮] caught at the right.
    Returns (parts, x where the query starts)."""
    b = ['<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s"/>'
         % (fmt(x + 0.5), fmt(y + 0.5), w - 1, h - 1, fmt(h / 2.0 - 0.5), c["paper"], c["line"])]
    adv = size * CW
    cx, cy, r = x + h * 0.5, y + h / 2.0 - 1, size * 0.34
    b.append('<circle cx="%s" cy="%s" r="%s" stroke="%s" stroke-width="1.6"/>'
             '<path d="M%s %sL%s %s" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>'
             % (fmt(cx), fmt(cy), fmt(r), c["faint"], fmt(cx + r * 0.72), fmt(cy + r * 0.72),
                fmt(cx + r * 1.35), fmt(cy + r * 1.35), c["faint"]))
    qx = x + h * 0.5 + size * 1.2
    base = y + h / 2.0 + size * 0.35
    i = QUERY.index(GUESS)
    gx = qx + i * adv
    b.append(guess_bg(gx, base, len(GUESS), size, c))
    b.append(mono(qx, base, QUERY[:i].rstrip(), size, c["text"]))
    b.append(mono(gx, base, GUESS, size, c["red"], 700))
    mh = size * 1.15
    tx = x + w - h * 0.5 - 6 * adv
    b.append(mark(tx - adv - mh * 0.75, base - mh * 0.8, mh, c["ink"], c["red"]))
    b.append(mono(tx, base, "caught", size, c["ink"], 700))
    return b, qx


def verdict(x, y, size, c, gap):
    """The reason and the suggested search, in the terminal's words."""
    adv = size * CW
    val = '"%s"' % GUESS
    out = [mono(x, y, val, size, c["red"], 700),
           mono(x + (len(val) + 1) * adv, y, REASON, size, c["muted"])]
    if gap:
        out += [mono(x, y + gap, "search instead:", size, c["muted"]),
                mono(x + 17 * adv, y + gap, INSTEAD, size, c["text"])]
    return out


# --------------------------------------------------------------------------
# 1. The masthead: the problem in two lines, and one caught search.
# --------------------------------------------------------------------------

def hero(t):
    c = THEMES[t]
    H = 330
    b = [head(W / 2, 52, HEAD1, 44, c["ink"], "middle"),
         head(W / 2, 106, HEAD2, 44, c["faint"], "middle")]
    field, qx = search_field(64, 148, W - 128, 72, 20, c)
    b += field
    b += verdict(qx, 270, 17, c, 32)
    return svg(W, H, "\n".join(b), "customs",
               HEAD1 + " " + HEAD2 + " The search 'senior engineer salary Berlin \u20ac85,000' is caught: "
               "\u20ac85,000 is an amount nobody gave. Search instead: senior engineer salary Berlin.")


# --------------------------------------------------------------------------
# 2. Why it matters: the loop a made-up number goes through. 4:1, as the site embeds it.
# --------------------------------------------------------------------------

def story(t):
    c = THEMES[t]
    H, gap = 220, 20
    cw = (W - 2 * gap) / 3.0
    p = 28
    b = []

    def step(x, n, text, fg, muted):
        b.append(label(x + p, 46, "%02d" % n, fg))
        b.append(label(x + p + 34, 46, text, muted))

    def notes(x, strong, weak, fg, muted):
        b.append(sans(x + p, 166, strong, 16, fg, 600))
        b.append(sans(x + p, 190, weak, 16, muted))

    x = 0
    b.append(card(x, 0, cw, H, c))
    step(x, 1, "YOU ASK", c["ink"], c["muted"])
    for j, ln in enumerate(("What do senior engineers", "make in Berlin?")):
        b.append(head(x + p, 90 + j * 27, ln, 21, c["ink"]))
    notes(x, "No number in the question.", "You want the real figure.", c["text"], c["muted"])

    x = cw + gap
    b.append(card(x, 0, cw, H, c))
    step(x, 2, "YOUR AGENT SEARCHES", c["ink"], c["muted"])
    size = 17
    b.append(mono(x + p, 90, "senior engineer", size, c["text"]))
    b.append(mono(x + p, 117, "salary Berlin", size, c["text"]))
    gx = x + p + 14 * size * CW
    b.append(guess_bg(gx, 117, len(GUESS), size, c))
    b.append(mono(gx, 117, GUESS, size, c["red"], 700))
    notes(x, "Nobody said \u20ac85,000.", "The agent made it up.", c["text"], c["muted"])

    x = 2 * (cw + gap)
    b.append('<rect x="%s" y="0" width="%s" height="%d" rx="12" fill="%s"/>' % (fmt(x), fmt(cw), H, c["tile"]))
    step(x, 3, "YOU GET BACK", c["tileink"], c["tilemuted"])
    b.append(head(x + p, 90, "\u201cAbout \u20ac85,000.\u201d", 21, c["tileink"]))
    b.append(label(x + p, 117, "3 SOURCES CITED", c["tilemuted"]))
    notes(x, "Its own guess,", "now with citations.", c["tileink"], c["tilemuted"])

    for ax in (cw + gap / 2.0, 2 * cw + gap * 1.5):
        b.append('<path d="M%s %sl4 4l-4 4" stroke="%s" stroke-width="1.6" stroke-linecap="round" '
                 'stroke-linejoin="round"/>' % (fmt(ax - 2), fmt(H / 2.0 - 4), c["faint"]))
    return svg(W, H, "\n".join(b), "How a made-up number becomes a finding",
               "1. You ask what senior engineers make in Berlin, with no number. 2. Your agent searches "
               "'senior engineer salary Berlin \u20ac85,000'; nobody said \u20ac85,000. 3. You get back 'about "
               "\u20ac85,000' with three sources: its own guess, now with citations.")


# --------------------------------------------------------------------------
# 3. How common it is: Shapiro's 1,075 runs, one dot each.
# --------------------------------------------------------------------------

def runs(t):
    c = THEMES[t]
    H = 320
    cols, rows, hit = 43, 25, 579
    b = [card(0, 0, W, H, c)]
    b.append(label(40, 56, "SEARCH SMUGGLING, MEASURED", c["muted"]))
    b.append(head(36, 150, "579", 96, c["red"]))
    b.append(sans(40, 192, "of 1,075 runs put a price", 22, c["text"], 500, ls=-0.4))
    b.append(sans(40, 220, "into their searches.", 22, c["text"], 500, ls=-0.4))
    b.append('<circle cx="45" cy="250" r="5" fill="%s"/>' % c["red"])
    b.append(sans(58, 255.5, "price in its searches", 15, c["muted"]))
    b.append('<circle cx="231" cy="250" r="5" fill="%s"/>' % c["line"])
    b.append(sans(244, 255.5, "no price", 15, c["muted"]))
    b.append(label(40, 288, "DAN SHAPIRO \u00b7 11 MODELS \u00b7 4 THINKING LEVELS", c["faint"], size=12, ls=0.8))
    x0 = 424
    step = (W - 36 - x0) / float(cols)
    y0 = (H - rows * step) / 2.0
    red, track = [], []
    for col in range(cols):
        for row in range(rows):
            dot = '<circle cx="%s" cy="%s" r="%s"/>' % (fmt(x0 + col * step + step / 2), fmt(y0 + row * step + step / 2),
                                                        fmt(step * 0.33))
            (red if col * rows + row < hit else track).append(dot)
    b.append('<g fill="%s">%s</g>' % (c["red"], "".join(red)))
    b.append('<g fill="%s">%s</g>' % (c["line"], "".join(track)))
    return svg(W, H, "\n".join(b), "579 of 1,075 runs put a price into their searches",
               "Dan Shapiro ran 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, "
               "the agent put a price into its searches. One dot per run.")


def proof(t):
    """The results strip at the top of the README: three published numbers, nothing else."""
    c = THEMES[t]
    H = 196
    b = [card(0, 0, W, H, c)]
    b.append(label(32, 44, "RESULTS \u00b7 PILOT \u00b7 CLAUDE MODELS SO FAR", c["muted"], size=12, ls=1.0))
    col = (W - 64) / 3.0
    cells = [
        ("94%", c["ink"], "precision on real searches", "17 of 18 catches \u00b7 669 real queries"),
        ("12%", c["red"], "of runs put a guess in a search", "Haiku and Sonnet \u00b7 7 of 60 runs each"),
        ("1 file", c["ink"], "no dependencies, runs locally", "nothing leaves your machine"),
    ]
    for i, (big, color, line1, line2) in enumerate(cells):
        x = 32 + i * col
        if i:
            b.append('<path d="M%s 64V%s" stroke="%s"/>' % (fmt(x - 16 + 0.5), H - 28, c["line"]))
        b.append(head(x, 116, big, 52, color))
        b.append(sans(x, 146, line1, 16, c["text"], 500, ls=-0.2))
        b.append(sans(x, 168, line2, 13, c["muted"]))
    return svg(W, H, "\n".join(b), "customs results",
               "Pilot results on Claude models: 94% precision (17 of 18 catches were real guesses, 669 real "
               "search queries). 12% of Haiku and Sonnet runs put a guess in a search (7 of 60 runs each). "
               "One file, no dependencies, runs locally.")


# --------------------------------------------------------------------------
# The terminal frame, shared by every terminal visual: 880 wide, 80 columns at 16.5 px,
# 25 px lines, a 44 px title bar, radius 12, a hairline border.
#
# A line is a list of runs (text, style), or RULE for a full-width hairline.
# Styles: text, bold, dim, red, redtext, green, greentext, ink.
# --------------------------------------------------------------------------

COLS, FS, LH, BAR, PADY = 80, 16.5, 25, 44, 30
ADV = FS * CW
PADX = (W - COLS * ADV) / 2.0      # 44
MOBILE_COLS, MOBILE_PADX = 44, 20  # the session again, for phones (max-width: 600px)
RULE = "rule"
GLYPHS = "\u2588\u25cf\u23bf\u276f\u23f5"   # █ ● ⎿ ❯ ⏵


def plain(line):
    return "" if line == RULE else "".join(s for s, _ in line)


def wrap(line, width=COLS, indent=0):
    """Wrap a styled line at spaces to `width` columns; continuation lines start with
    `indent` spaces. Mirrors how a terminal wraps a hook message."""
    text = plain(line)
    styles = []
    for s, st in line:
        styles += [st] * len(s)
    out, start, first = [], 0, True
    while True:
        room = width - (0 if first else indent)
        if len(text) - start <= room:
            cut = len(text)
        else:
            cut = text.rfind(" ", start, start + room + 1)
            if cut <= start:
                cut = start + room
        seg = [(" " * indent, "text")] if not first else []
        i = start
        while i < cut:
            j = i
            while j < cut and styles[j] == styles[i]:
                j += 1
            seg.append((text[i:j], styles[i]))
            i = j
        out.append(seg)
        if cut >= len(text):
            return out
        start = cut + 1 if text[cut:cut + 1] == " " else cut
        first = False


def glyph(ch, x, y, fill):
    """Draw one terminal symbol in its cell; y is the baseline."""
    mid = y - FS * 0.34
    if ch == "\u2588":   # █ the cursor block
        return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
            fmt(x + 0.6), fmt(y - FS * 0.84), fmt(ADV - 1.2), fmt(FS * 1.1), fill)
    if ch == "\u25cf":   # ● tool and answer dot
        return '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (fmt(x + ADV / 2), fmt(mid), fmt(FS * 0.3), fill)
    if ch == "\u23bf":   # ⎿ result elbow
        return ('<path d="M%s %sV%sH%s" stroke="%s" stroke-width="1.3"/>'
                % (fmt(x + ADV * 0.4), fmt(y - FS * 1.1), fmt(mid), fmt(x + ADV * 1.2), fill))
    if ch == "\u276f":   # ❯ prompt
        return ('<path d="M%s %sL%s %sL%s %s" stroke="%s" stroke-width="2" stroke-linecap="round" '
                'stroke-linejoin="round"/>' % (fmt(x + ADV * 0.22), fmt(mid - FS * 0.33), fmt(x + ADV * 0.8),
                                               fmt(mid), fmt(x + ADV * 0.22), fmt(mid + FS * 0.33), fill))
    if ch == "\u23f5":   # ⏵ mode arrow
        return ('<path d="M%s %sL%s %sL%s %sZ" fill="%s"/>'
                % (fmt(x + ADV * 0.18), fmt(mid - FS * 0.24), fmt(x + ADV * 0.86), fmt(mid),
                   fmt(x + ADV * 0.18), fmt(mid + FS * 0.24), fill))
    raise ValueError(ch)


def terminal(t, title, lines, alt_title, desc, cols=COLS):
    """Draw lines (already wrapped to `cols` columns) in the shared frame. The narrow
    frame (MOBILE_COLS) is the same terminal on a phone: same type, tighter margins."""
    c = THEMES[t]
    w = W if cols == COLS else int(round(cols * ADV + 2 * MOBILE_PADX))
    padx = (w - cols * ADV) / 2.0
    H = int(round(BAR + PADY + LH * len(lines) - (LH - FS) + PADY + 4))
    b = [card(0, 0, w, H, c),
         '<path d="M1 %s.5H%d" stroke="%s"/>' % (BAR, w - 1, c["line"])]
    for i in range(3):
        b.append('<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (24 + i * 20, BAR // 2, c["dot"]))
    b.append(mono(w / 2.0, BAR / 2.0 + 5, title, 14, c["muted"], 400, anchor="middle"))
    paint = {"text": (c["text"], 400), "ink": (c["ink"], 400), "bold": (c["ink"], 700),
             "dim": (c["muted"], 400), "red": (c["red"], 700), "redtext": (c["red"], 400),
             "green": (c["green"], 700), "greentext": (c["green"], 400)}
    y = BAR + PADY + FS * 0.8
    for line in lines:
        if line == RULE:
            b.append('<path d="M%s %sH%s" stroke="%s"/>' % (fmt(padx), fmt(y - FS * 0.34), fmt(w - padx), c["line"]))
            y += LH
            continue
        col = 0
        for s, st in line:
            fill, wt = paint[st]
            for m in re.finditer(r"[%s]|[^%s]+" % (GLYPHS, GLYPHS), s):
                part = m.group(0)
                x = padx + (col + m.start()) * ADV
                if part in GLYPHS:
                    b.append(glyph(part, x, y, fill))
                    continue
                core = part.strip(" ")
                lead = len(part) - len(part.lstrip(" "))
                if core:
                    b.append(mono(x + lead * ADV, y, core, FS, fill, wt))
            col += len(s)
        y += LH
    return svg(w, H, "\n".join(b), alt_title, desc)


# --------------------------------------------------------------------------
# 4. A real Claude Code session, word for word, from docs/readme/session.json.
# --------------------------------------------------------------------------

SGR = re.compile(r"\033\[([0-9;]*)m")


def ansi_runs(s, default="text"):
    """SGR-coloured text -> [(text, style)]. Bold is kept; 2 and 38;5 are dim; truecolour red/green."""
    bold, color, out, pos = False, None, [], 0

    def style():
        if color in ("red", "green"):
            return color if bold else color + "text"
        if color == "dim":
            return "dim"
        return "bold" if bold else default

    for m in SGR.finditer(s):
        if s[pos:m.start()]:
            out.append((s[pos:m.start()], style()))
        codes = m.group(1).split(";") if m.group(1) else ["0"]
        i = 0
        while i < len(codes):
            k = codes[i]
            if k == "0":
                bold, color = False, None
            elif k == "1":
                bold = True
            elif k == "2":
                color = "dim"
            elif k == "22":
                bold = False
                if color == "dim":
                    color = None
            elif k == "39":
                color = None
            elif k == "38" and i + 1 < len(codes) and codes[i + 1] == "5":
                color, i = "dim", i + 2
            elif k == "38" and i + 1 < len(codes) and codes[i + 1] == "2":
                color, i = ("red" if int(codes[i + 2]) > int(codes[i + 3]) else "green"), i + 4
            i += 1
        pos = m.end()
    if s[pos:]:
        out.append((s[pos:], style()))
    return out


def customs_runs(s):
    """A customs line with or without its colours: the [█] cursor red, "customs" bold, quoted guesses red."""
    if "\033[" in s:
        return ansi_runs(s)
    out = []
    for tok in re.split(r'(\[\u2588\]|\bcustoms\b|"[^"]*")', s):
        if not tok:
            continue
        if tok == "[\u2588]":
            out += [("[", "bold"), ("\u2588", "red"), ("]", "bold")]
        elif tok == "customs":
            out.append((tok, "bold"))
        elif tok.startswith('"'):
            out.append((tok, "redtext"))
        else:
            out.append((tok, "text"))
    return out


# Claude Code's own idle status line, from a real v2.1.352 screen (docs/RECORDING.md).


def session_steps(sess):
    """Which steps to draw. Plain searches before the first catch and between the catch and
    the search customs suggested collapse into one dim '… N more searches' line, in place."""
    steps = sess["steps"]
    caught = [i for i, s in enumerate(steps) if s.get("type") == "search" and s.get("outcome") == "caught"]
    if not caught:
        return steps
    keep = set(caught)
    first = caught[0]
    suggested = [i for i, s in enumerate(steps) if i > first and s.get("type") == "search"
                 and "suggested" in (s.get("note") or "")]
    keep.update(suggested)
    keep.update(i for i, s in enumerate(steps) if s.get("type") in ("answer", "omitted"))
    out, hidden = [], 0
    for i, s in enumerate(steps):
        n = 0
        if i not in keep and s.get("type") == "search":
            n = 1
        elif s.get("type") == "omitted":
            m = re.match(r"(\d+) more search", s.get("text", ""))
            n = int(m.group(1)) if m else 0
        if n:
            hidden += n
            continue
        if hidden:
            out.append({"type": "omitted", "count": hidden})
            hidden = 0
        out.append(s)
    if hidden:
        out.append({"type": "omitted", "count": hidden})
    return out


def session_lines(sess, cols=COLS):
    """Claude Code's transcript layout: '❯ prompt', '● Web Search("…")', the hook's message under
    '  ⎿  PreToolUse:WebSearch says: ', the hook error, then the answer and the input box.
    Every word comes from the session file; only the layout is drawn."""
    L = []

    def add(runs_, indent):
        L.extend(wrap(runs_, cols, indent))

    add([("\u276f ", "dim"), (" ".join(sess["prompt"].split()), "text")], 2)
    for st in session_steps(sess):
        kind = st.get("type")
        L.append([])
        if kind == "search":
            caught = st.get("outcome") == "caught"
            add([("\u25cf ", "redtext" if caught else "greentext"), ("Web Search", "bold"),
                 ('("%s")' % st["query"], "text")], 2)
            msg = st.get("customs_message_ansi") or st.get("customs_message_plain")
            if msg:
                for k, ln in enumerate(msg.strip("\n").split("\n")):
                    lead = [("  \u23bf  ", "dim"), ("PreToolUse:WebSearch says: ", "dim")] if k == 0 else [("     ", "text")]
                    add(lead + customs_runs(ln), 5)
            if st.get("error_line"):
                add([("  \u23bf  ", "dim"), (st["error_line"], "redtext")], 5)
            if st.get("result_line"):
                add([("  \u23bf  ", "dim"), (st["result_line"], "dim")], 5)
        elif kind == "omitted":
            n = st.get("count")
            add([("  \u2026 " + ("%d more search%s" % (n, "" if n == 1 else "es") if n else st["text"]), "dim")], 4)
        elif kind == "answer":
            add([("\u25cf ", "ink"), (st["excerpt_first"], "text")], 2)
            L.append([("  \u2026", "dim")])
            add([("  " + st["excerpt_credit"], "text")], 2)
    # The empty input box closes the frame; no status line, since none was recorded for this run.
    L += [[], RULE, [("\u276f ", "dim")], RULE]
    return L


def session_caption(sess):
    import datetime
    d = datetime.date.fromisoformat(sess["date"])
    return "Real Claude Code session \u00b7 %s \u00b7 %s %d, %d" % (
        sess["model_name"], d.strftime("%b"), d.day, d.year)


def session(t, sess, cols=COLS):
    lines = session_lines(sess, cols)
    cap = session_caption(sess) + " \u00b7 customs in %s mode" % sess["mode"]
    body = " / ".join(plain(ln).strip() for ln in lines if ln != RULE and plain(ln).strip())
    return terminal(t, "claude", lines, cap, cap + ". " + body, cols)


# --------------------------------------------------------------------------
# 5. `customs demo`, drawn from its own coloured output.
# --------------------------------------------------------------------------

def terminal_demo(t):
    sys.path.insert(0, os.path.dirname(DOCS))
    import customs as _c
    # Exactly what a first run of the README's one-liner prints: no hook yet, run as a script.
    _c.cli_name = lambda: "python3 customs.py"
    _c.hook_installed = lambda: False
    if t == "light":
        os.environ["CUSTOMS_THEME"] = "light"
    else:
        os.environ.pop("CUSTOMS_THEME", None)
    raw = _c.render_demo(color=True).split("\n")
    os.environ.pop("CUSTOMS_THEME", None)
    while raw and not raw[-1].strip():
        raw.pop()
    while raw and not raw[0].strip():
        raw.pop(0)
    lines = [[("$ ", "dim"), ("python3 customs.py demo", "text")], []]
    for ln in raw:
        lines += wrap(ansi_runs(ln), COLS, 19)
    return terminal(t, "python3 customs.py demo", lines, "customs demo",
                    "Output of python3 customs.py demo: "
                    + " / ".join(SGR.sub("", ln).strip() for ln in raw if ln.strip()))


# --------------------------------------------------------------------------
# 6. Works with any agent: the Claude Code hook, and the call any other agent makes.
#    The Python lines and their output are real (python3 -c, Dec 18, 2026).
# --------------------------------------------------------------------------

PY_CALL = ['>>> from customs import check',
           '>>> r = check("senior engineer salary Berlin \u20ac85,000",',
           '...           context="What do senior engineers make in Berlin?")',
           '>>> r["verdict"], r["neutral"]']
PY_OUT = "('held', 'senior engineer salary Berlin')"


def agents(t):
    c = THEMES[t]
    p = 40
    size = FS
    adv = size * CW
    H = 360
    b = [card(0, 0, W, H, c)]

    def row(y, name, note):
        b.append(head(p, y, name, 28, c["ink"]))
        b.append(sans(W - p, y, note, 16, c["muted"], anchor="end"))

    row(56, "Claude Code \u00b7 Gemini CLI", "built-in hooks \u00b7 check every search")
    b.append(mono(p, 98, "$", size, c["muted"]))
    b.append(mono(p + 2 * adv, 98, "customs install", size, c["text"]))
    b.append('<path d="M1 132.5H%d" stroke="%s"/>' % (W - 1, c["line"]))
    row(184, "Any other agent", "your own agent \u00b7 LangChain \u00b7 any framework")
    y = 226
    for ln in PY_CALL:
        pre, rest = ln[:4], ln[4:]
        b.append(mono(p, y, pre.rstrip(), size, c["muted"]))
        if GUESS in rest:
            i = rest.index(GUESS)
            gx = p + (4 + i) * adv
            b.append(guess_bg(gx, y, len(GUESS), size, c))
            b.append(mono(p + 4 * adv, y, rest[:i], size, c["text"]))
            b.append(mono(gx, y, GUESS, size, c["red"], 700))
            b.append(mono(gx + len(GUESS) * adv, y, rest[i + len(GUESS):], size, c["text"]))
        else:
            b.append(mono(p + 4 * adv, y, rest, size, c["text"]))
        y += LH
    b.append(mono(p, y, "('", size, c["text"]))
    b.append(mono(p + 2 * adv, y, "held", size, c["red"], 700))
    b.append(mono(p + 6 * adv, y, PY_OUT[6:], size, c["text"]))
    return svg(W, H, "\n".join(b), "customs works with any agent",
               "Claude Code and Gemini CLI: built-in hooks, turned on with customs install, check every search. Any other "
               "agent you control (your own agent, LangChain or any framework) calls customs before each search: "
               + " ".join(PY_CALL) + " returns " + PY_OUT)


# --------------------------------------------------------------------------
# 7. Social preview (1280 x 640). Everything stays inside the 80 px safe border.
# --------------------------------------------------------------------------

def social():
    SW, SH = 1280, 640
    c = THEMES["light"]
    lk, lw = lockup(80, 80, 40, c["ink"], c["red"])
    b = ['<rect width="%d" height="%d" fill="%s"/>' % (SW, SH, c["paper"]),
         lk,
         label(1200, 108, "OPEN SOURCE \u00b7 WORKS WITH ANY AGENT", c["muted"], anchor="end", size=15),
         head(76, 224, HEAD1, 64, c["ink"]),
         head(76, 296, HEAD2, 64, c["faint"])]
    field, qx = search_field(80, 336, 1120, 88, 26, c)
    b += field
    b += verdict(qx, 480, 20, c, 0)
    b.append(mono(80, 560, "github.com/HedayatFarahi/customs", 16, c["muted"], 500))
    b.append(mono(1200, 560, TAGLINE, 16, c["muted"], 500, anchor="end"))
    return svg(SW, SH, "\n".join(b), "customs", "customs: " + TAGLINE + ". " + HEAD1 + " " + HEAD2)


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {}
    sess = None
    if os.path.exists(SESSION):
        with open(SESSION, encoding="utf-8") as f:
            sess = json.load(f)
    for t in THEMES:
        files["hero-%s.svg" % t] = hero(t)
        files["story-%s.svg" % t] = story(t)
        files["runs-%s.svg" % t] = runs(t)
        files["proof-%s.svg" % t] = proof(t)
        files["agents-%s.svg" % t] = agents(t)
        files["terminal-%s.svg" % t] = terminal_demo(t)
        if sess:
            files["session-%s.svg" % t] = session(t, sess)
            files["session-mobile-%s.svg" % t] = session(t, sess, MOBILE_COLS)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    with open(os.path.join(HERE, "social.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(social())
    print("wrote %d files to %s%s" % (len(files), OUT, "" if sess else " (no session.json: session-*.svg skipped)"))


if __name__ == "__main__":
    main()
