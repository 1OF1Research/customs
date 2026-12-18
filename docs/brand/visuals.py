#!/usr/bin/env python3
"""Build every README visual from one set of brand tokens.

    python3 docs/brand/visuals.py          # writes docs/readme/*.svg and docs/brand/social.svg

Each visual comes in a dark and a light variant for <picture>. GitHub shows
SVGs through <img>, which never loads web fonts, so type uses system font
stacks and monospace text is pinned with textLength so layout is identical
on every OS.

The brand is black and white. Red means caught (a guess), green means cleared,
and neither appears for anything else. The mark is [▮] from logo.py: brackets
in ink, the cursor red when something is caught.

Both terminal visuals share one frame: 960 px wide, an 80-column grid at
18 px, 48 px padding, a hairline border and a plain title bar.

- session-*.svg is a real Claude Code session, drawn from docs/readme/session.json
  word for word (see docs/RECORDING.md).
- terminal-*.svg is `customs demo` itself, drawn from its own coloured output.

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

# Ink and paper, neutral greys. Red only for a guess, green only for cleared.
THEMES = {
    "dark": dict(paper="#0A0A0A", card="#0A0A0A", line="#262626", ink="#FFFFFF", text="#EDEDED",
                 muted="#A3A3A3", faint="#737373", red="#FF4D3D", redbg="#2E1411", track="#262626",
                 tile="#FFFFFF", tileink="#0A0A0A", tilemuted="#737373", tileline="#E5E5E5"),
    "light": dict(paper="#FFFFFF", card="#FFFFFF", line="#E5E5E5", ink="#0A0A0A", text="#171717",
                  muted="#737373", faint="#A3A3A3", red="#E5372B", redbg="#FDECEA", track="#E5E5E5",
                  tile="#0A0A0A", tileink="#FFFFFF", tilemuted="#A3A3A3", tileline="#262626"),
}

# Terminal colours: the same as customs.py prints (CUSTOMS_THEME=light for the light variant).
TERM = {
    "dark": dict(bg="#0C0C0C", rule="#262626", text="#D4D4D4", bright="#FFFFFF", dim="#737373",
                 red="#FF4D3D", green="#22C55E", dot="#2A2A2A"),
    "light": dict(bg="#FFFFFF", rule="#E5E5E5", text="#171717", bright="#0A0A0A", dim="#737373",
                  red="#E5372B", green="#16A34A", dot="#E5E5E5"),
}

CW = 0.6  # monospace advance, in em, enforced with textLength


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
            % (fmt(float(x)), fmt(float(y)), size, weight, fill, fmt(len(s) * size * CW), a, extra, escape(s)))


def sans(x, y, s, size, fill, weight=400, extra="", anchor=None, ls=None):
    a = ' text-anchor="%s"' % anchor if anchor else ""
    l = ' letter-spacing="%s"' % ls if ls is not None else ""
    return ('<text class="s" x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s"%s%s%s>%s</text>'
            % (fmt(float(x)), fmt(float(y)), size, weight, fill, a, l, extra, escape(s)))


def head(x, y, s, size, fill, anchor=None):
    """Display type: sans, heavy, tracked tight."""
    return sans(x, y, s, size, fill, 700, anchor=anchor, ls=fmt(-size * 0.035))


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
REASON = "is an amount nobody gave."
INSTEAD = "senior engineer salary Berlin"


def search_field(x, y, w, h, size, c):
    """Hairline field, magnifier, the query with its guess in red, and [▮] caught at the right.
    Returns (parts, x where the query starts, baseline)."""
    b = ['<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s"/>'
         % (fmt(x + 0.5), fmt(y + 0.5), w - 1, h - 1, fmt(h / 2.0 - 0.5), c["card"], c["line"])]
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
    gw = len(GUESS) * adv
    b.append('<rect x="%s" y="%s" width="%s" height="%s" rx="4" fill="%s"/>'
             % (fmt(gx - 4), fmt(base - size * 0.95), fmt(gw + 8), fmt(size * 1.32), c["redbg"]))
    b.append(mono(qx, base, QUERY[:i].rstrip(), size, c["text"]))
    b.append(mono(gx, base, GUESS, size, c["red"], 700))
    # [▮] caught: the mark one cap-height tall, a space, the word in bold, as the terminal prints it
    mh = size * 1.15
    word_w = 6 * adv
    tx = x + w - h * 0.5 - word_w
    mx = tx - adv - mh * 0.75
    b.append(mark(mx, base - mh * 0.8, mh, c["ink"], c["red"]))
    b.append(mono(tx, base, "caught", size, c["ink"], 700))
    return b, qx, base


def verdict(x, y, size, c, gap):
    """The reason and the suggested search, in the terminal's words."""
    adv = size * CW
    val = '"%s"' % GUESS
    out = [mono(x, y, val, size, c["red"], 700),
           mono(x + (len(val) + 1) * adv, y, REASON, size, c["muted"])]
    if gap:
        out += [mono(x, y + gap, "search instead:", size, c["faint"]),
                mono(x + 17 * adv, y + gap, INSTEAD, size, c["text"])]
    return out


# --------------------------------------------------------------------------
# 1. The masthead: the problem in two lines, and one caught search.
# --------------------------------------------------------------------------

def hero(t):
    c = THEMES[t]
    W, H = 960, 336
    b = [head(W / 2, 48, HEAD1, 48, c["ink"], "middle"),
         head(W / 2, 104, HEAD2, 48, c["faint"], "middle")]
    field, qx, _ = search_field(128, 152, 704, 72, 20, c)
    b += field
    b += verdict(qx, 272, 16, c, 32)
    return svg(W, H, "\n".join(b), "customs",
               HEAD1 + " " + HEAD2 + " The search 'senior engineer salary Berlin \u20ac85,000' is caught: "
               "\u20ac85,000 is an amount nobody gave. Search instead: senior engineer salary Berlin.")


# --------------------------------------------------------------------------
# 2. Why it matters: the loop a made-up number goes through.
# --------------------------------------------------------------------------

def story(t):
    c = THEMES[t]
    W, H, cw, gap = 960, 240, 296, 36
    b = []

    def step(x, n, label, fg, muted):
        b.append(mono(x + 32, 48, "%02d" % n, 12, fg, 600, ' letter-spacing="0.5"'))
        b.append(mono(x + 64, 48, label, 12, muted, 500, ' letter-spacing="1"'))

    def notes(x, strong, weak, fg, muted):
        b.append(sans(x + 32, 184, strong, 15, fg, 600))
        b.append(sans(x + 32, 208, weak, 15, muted))

    x = 0
    b.append('<rect x="0.5" y="0.5" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>' % (cw - 1, H - 1, c["card"], c["line"]))
    step(x, 1, "YOU ASK", c["ink"], c["muted"])
    for j, ln in enumerate(("What do senior engineers", "make in Berlin?")):
        b.append(head(x + 32, 100 + j * 28, ln, 21, c["ink"]))
    notes(x, "No number in the question.", "You want the real figure.", c["text"], c["muted"])

    x = cw + gap
    b.append('<rect x="%s" y="0.5" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>' % (fmt(x + 0.5), cw - 1, H - 1, c["card"], c["line"]))
    step(x, 2, "YOUR AGENT SEARCHES", c["ink"], c["muted"])
    size = 17
    adv = size * CW
    b.append(mono(x + 32, 100, "senior engineer", size, c["text"]))
    b.append(mono(x + 32, 128, "salary Berlin", size, c["text"]))
    gx = x + 32 + 14 * adv
    b.append('<rect x="%s" y="%s" width="%s" height="%s" rx="4" fill="%s"/>'
             % (fmt(gx - 4), fmt(128 - size * 0.95), fmt(7 * adv + 8), fmt(size * 1.32), c["redbg"]))
    b.append(mono(gx, 128, GUESS, size, c["red"], 700))
    notes(x, "Nobody said \u20ac85,000.", "The agent made it up.", c["text"], c["muted"])

    x = 2 * (cw + gap)
    b.append('<rect x="%d" y="0" width="%d" height="%d" rx="12" fill="%s"/>' % (x, cw, H, c["tile"]))
    step(x, 3, "YOU GET BACK", c["tileink"], c["tilemuted"])
    b.append(head(x + 32, 100, "\u201cAbout \u20ac85,000.\u201d", 21, c["tileink"]))
    b.append(mono(x + 32, 128, "3 SOURCES CITED", 12, c["tilemuted"], 500, ' letter-spacing="1"'))
    notes(x, "Its own guess,", "now with citations.", c["tileink"], c["tilemuted"])

    for ax in (cw + gap / 2.0, 2 * cw + gap * 1.5):
        b.append('<path d="M%s %dh12m-4 -4l4 4l-4 4" stroke="%s" stroke-width="1.5" stroke-linecap="round" '
                 'stroke-linejoin="round"/>' % (fmt(ax - 6), H / 2, c["faint"]))
    return svg(W, H, "\n".join(b), "How a made-up number becomes a finding",
               "1. You ask what senior engineers make in Berlin, with no number. 2. Your agent searches "
               "'senior engineer salary Berlin \u20ac85,000'; nobody said \u20ac85,000. 3. You get back 'about "
               "\u20ac85,000' with three sources: its own guess, now with citations.")


# --------------------------------------------------------------------------
# 3. How common it is: Shapiro's 1,075 runs, one dot each.
# --------------------------------------------------------------------------

def runs(t):
    c = THEMES[t]
    W, H = 960, 336
    cols, rows, hit = 43, 25, 579
    b = ['<rect x="0.5" y="0.5" width="959" height="%d" rx="12" fill="%s" stroke="%s"/>' % (H - 1, c["card"], c["line"])]
    b.append(mono(40, 64, "SEARCH SMUGGLING, MEASURED", 12, c["muted"], 500, ' letter-spacing="1"'))
    b.append(head(36, 168, "579", 104, c["red"]))
    b.append(sans(40, 208, "of 1,075 runs put a price", 22, c["text"], 500, ls=-0.4))
    b.append(sans(40, 238, "into their searches.", 22, c["text"], 500, ls=-0.4))
    b.append('<circle cx="44" cy="267" r="4" fill="%s"/>' % c["red"])
    b.append(sans(56, 271.5, "price in its searches", 13, c["muted"]))
    b.append('<circle cx="212" cy="267" r="4" fill="%s"/>' % c["track"])
    b.append(sans(224, 271.5, "no price", 13, c["muted"]))
    b.append(mono(40, 304, "DAN SHAPIRO, DEC 2026 \u00b7 11 MODELS \u00b7 4 THINKING LEVELS", 11, c["faint"], 500,
                  ' letter-spacing="0.5"'))
    x0, y0 = 432, 32
    step = (W - 40 - x0) / float(cols)
    red, track = [], []
    for col in range(cols):
        for row in range(rows):
            dot = '<circle cx="%s" cy="%s" r="%s"/>' % (fmt(x0 + col * step + step / 2), fmt(y0 + row * step + step / 2),
                                                        fmt(step * 0.32))
            (red if col * rows + row < hit else track).append(dot)
    b.append('<g fill="%s">%s</g>' % (c["red"], "".join(red)))
    b.append('<g fill="%s">%s</g>' % (c["track"], "".join(track)))
    return svg(W, H, "\n".join(b), "579 of 1,075 runs put a price into their searches",
               "Dan Shapiro ran 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, "
               "the agent put a price into its searches. One dot per run.")


# --------------------------------------------------------------------------
# The terminal frame, shared by every terminal visual.
#
# A line is a list of runs (text, style). Styles: text, bright, bold, dim, red, green,
# block-red, block-green (the full-block cursor of [█], drawn as a cell).
# --------------------------------------------------------------------------

COLS, FS, LH, PAD, BAR = 80, 18, 28, 48, 40
ADV = FS * CW
TW = int(round(COLS * ADV + 2 * PAD))   # 960


def plain(line):
    return "".join(s for s, _ in line)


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


def cell(x, y, fill):
    """One full terminal cell (█)."""
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
        fmt(x + 0.6), fmt(y - FS * 0.84), fmt(ADV - 1.2), fmt(FS * 1.1), fill)


def terminal(t, title, lines, alt_title, desc):
    """Draw lines (already wrapped to 80 columns) in the shared frame."""
    T = TERM[t]
    H = BAR + PAD + LH * len(lines) + PAD - (LH - FS)
    b = ['<rect x="0.5" y="0.5" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>' % (TW - 1, H - 1, T["bg"], T["rule"]),
         '<path d="M1 %s.5H%d" stroke="%s"/>' % (BAR, TW - 1, T["rule"])]
    for i in range(3):
        b.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (24 + i * 18, BAR // 2, T["dot"]))
    b.append(mono(TW / 2.0, BAR / 2.0 + 4.5, title, 13, T["dim"], 400, anchor="middle"))
    paint = {"text": (T["text"], 400), "bright": (T["bright"], 400), "bold": (T["bright"], 700),
             "dim": (T["dim"], 400), "red": (T["red"], 700), "redtext": (T["red"], 400),
             "green": (T["green"], 700)}
    y = BAR + PAD + FS * 0.8
    for line in lines:
        col = 0
        for s, st in line:
            if st.startswith("block-"):
                for k in range(len(s)):
                    b.append(cell(PAD + (col + k) * ADV, y, T[st[6:]]))
            else:
                core = s.strip(" ")
                lead = len(s) - len(s.lstrip(" "))
                if core:
                    fill, wt = paint[st]
                    b.append(mono(PAD + (col + lead) * ADV, y, core, FS, fill, wt))
            col += len(s)
        y += LH
    return svg(TW, H, "\n".join(b), alt_title, desc)


# --------------------------------------------------------------------------
# 4. A real Claude Code session, word for word, from docs/readme/session.json.
# --------------------------------------------------------------------------

SGR = re.compile(r"\033\[([0-9;]*)m")


def ansi_runs(s, default="text"):
    """SGR-coloured text -> [(text, style)]. Bold is kept; 2/242 is dim; truecolour red/green."""
    bold, color, out, pos = False, None, [], 0

    def style():
        if color in ("red", "green"):
            return color if bold else ("redtext" if color == "red" else "green")
        if color == "dim":
            return "dim"
        return "bold" if bold else default

    def emit(txt):
        if not txt:
            return
        st = style()
        for k, part in enumerate(txt.split("\u2588")):
            if k:
                out.append(("\u2588", "block-" + (color if color in ("red", "green") else "red")))
            if part:
                out.append((part, st))

    for m in SGR.finditer(s):
        emit(s[pos:m.start()])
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
    emit(s[pos:])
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
            out += [("[", "bold"), ("\u2588", "block-red"), ("]", "bold")]
        elif tok == "customs":
            out.append((tok, "bold"))
        elif tok.startswith('"'):
            out.append((tok, "redtext"))
        else:
            out.append((tok, "text"))
    return out


def session_lines(sess):
    """Claude Code's transcript layout: '> prompt', '● Web Search(...)', then the hook's message under
    '  ⎿  PreToolUse:WebSearch says: ', wrapped at 80 columns with a 5-space hanging indent.
    Every word comes from the session file; only the layout is drawn."""
    L = []

    def add(runs_, indent):
        L.extend(wrap(runs_, COLS, indent))

    add([("> ", "dim"), (" ".join(sess["prompt"].split()), "text")], 2)
    for st in sess["steps"]:
        kind = st.get("type")
        if kind == "search":
            L.append([])
            add([("\u25cf ", "text"), ("Web Search", "bold"), ('("%s")' % st["query"], "dim")], 2)
            msg = st.get("customs_message_ansi") or st.get("customs_message_plain")
            if msg:
                for k, ln in enumerate(msg.split("\n")):
                    runs_ = customs_runs(ln)
                    lead = [("  \u23bf  ", "dim"), ("PreToolUse:WebSearch says: ", "dim")] if k == 0 else [("     ", "text")]
                    add(lead + runs_, 5)
        elif kind == "omitted":
            L.append([])
            add([("  \u2026 " + st["text"], "dim")], 4)
        elif kind == "answer":
            L.append([])
            add([("\u25cf ", "bright"), (st["excerpt_first"], "text")], 2)
            add([("  \u2026 ", "dim"), (st["excerpt_credit"], "text")], 4)
    return L


def session_caption(sess):
    import datetime
    d = datetime.date.fromisoformat(sess["date"])
    return "Real Claude Code session \u00b7 %s \u00b7 customs in %s mode \u00b7 %s %d, %d" % (
        sess["model_name"], sess["mode"], d.strftime("%b"), d.day, d.year)


def session(t, sess):
    lines = session_lines(sess)
    cap = session_caption(sess)
    return terminal(t, cap, lines, cap,
                    cap + ". " + " / ".join(plain(ln).strip() for ln in lines if plain(ln).strip()))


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
# 6. Social preview (1280 x 640). Everything stays inside the 80 px safe border.
# --------------------------------------------------------------------------

def social():
    W, H = 1280, 640
    c = THEMES["light"]
    lk, lw = lockup(80, 80, 40, c["ink"], c["red"])
    b = ['<rect width="%d" height="%d" fill="%s"/>' % (W, H, c["paper"]),
         lk,
         mono(1200, 108, "OPEN SOURCE  \u00b7  FOR AI AGENTS", 14, c["muted"], 500, anchor="end"),
         head(76, 224, HEAD1, 64, c["ink"]),
         head(76, 296, HEAD2, 64, c["faint"])]
    field, qx, _ = search_field(80, 336, 1120, 88, 26, c)
    b += field
    b += verdict(qx, 480, 20, c, 0)
    b.append(mono(80, 560, "github.com/HedayatFarahi/customs", 15, c["muted"], 500))
    b.append(mono(1200, 560, TAGLINE, 15, c["muted"], 500, anchor="end"))
    return svg(W, H, "\n".join(b), "customs", "customs: " + TAGLINE + ". " + HEAD1 + " " + HEAD2)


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
        files["terminal-%s.svg" % t] = terminal_demo(t)
        if sess:
            files["session-%s.svg" % t] = session(t, sess)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    with open(os.path.join(HERE, "social.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(social())
    print("wrote %d files to %s%s" % (len(files), OUT, "" if sess else " (no session.json: session-*.svg skipped)"))


if __name__ == "__main__":
    main()
