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
- *-mobile-*.svg are the same two at 44 columns, for phones (max-width: 600px).
- docs/brand/social.svg is the 1280 x 640 social preview.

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


FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
MONO_FILES = {400: "GeistMono-Regular.ttf", 500: "GeistMono-Medium.ttf", 600: "GeistMono-SemiBold.ttf"}


def mono_faces(body):
    """@font-face rules embedding Geist Mono (SIL OFL 1.1), subset to the characters this picture uses,
    so every reader sees the same clean terminal font. Without fontTools, the system monospace is used."""
    try:
        import base64
        import html
        import io
        from fontTools import subset
        from fontTools.ttLib import TTFont
    except ImportError:
        return "", MONO
    used = {}
    for wt, text in re.findall(r'<text class="m"[^>]*?font-weight="(\d+)"[^>]*>(.*?)</text>', body, re.S):
        wt = 400 if int(wt) < 450 else (500 if int(wt) < 550 else 600)
        used.setdefault(wt, set()).update(html.unescape(text))
    rules = []
    for wt, chars in sorted(used.items()):
        font = TTFont(os.path.join(FONTS, MONO_FILES[wt]))
        opts = subset.Options()
        opts.flavor, opts.layout_features, opts.hinting, opts.desubroutinize = "woff", [], False, True
        opts.name_IDs, opts.notdef_outline = [], True
        opts.drop_tables = list(opts.drop_tables) + ["meta"]
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)) + " ")
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff"
        font.save(buf)
        rules.append("@font-face{font-family:'customs-mono';font-weight:%s;src:url(data:font/woff;base64,%s) "
                     "format('woff')}" % ("600 700" if wt == 600 else wt, base64.b64encode(buf.getvalue()).decode()))
    return "".join(rules), ("'customs-mono'," + MONO) if rules else MONO


def svg(w, h, body, title, desc):
    faces, mono_family = mono_faces(body)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'role="img" aria-labelledby="t d" fill="none">\n<title id="t">%s</title><desc id="d">%s</desc>\n'
            '<style>%s.s{font-family:%s}.m{font-family:%s;font-variant-ligatures:none}</style>\n%s\n</svg>\n'
            % (w, h, w, h, escape(title), escape(desc), faces, SANS, mono_family, body))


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
# The terminal frame, shared by every terminal visual: 880 wide, 80 columns at 16.5 px,
# 25 px lines, a 44 px title bar, radius 12, a hairline border.
#
# A line is a list of runs (text, style), or RULE for a full-width hairline.
# Styles: text, bold, dim, red, redtext, green, greentext, ink.
# --------------------------------------------------------------------------

COLS, FS, LH, BAR, PADY = 80, 16.5, 23, 38, 24
ADV = FS * CW
PADX = (W - COLS * ADV) / 2.0      # 44
MOBILE_COLS, MOBILE_PADX = 44, 20  # the session and the demo again, for phones (max-width: 600px)
# README terminals: drawn wider, so GitHub's ~830 px column shrinks the type to about its own code size (13.6 px).
README_COLS, README_PADX = 102, 40
TERM_GREYS = {"light": ("#404040", "#8C8C8C"), "dark": ("#C8C8C8", "#7A7A7A")}  # (output, notes)
RULE = "rule"
GLYPHS = "\u2588\u25cf\u23bf\u276f\u23f5\u2713"   # █ ● ⎿ ❯ ⏵ ✓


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
    if ch == "\u2713":   # ✓ done
        return ('<path d="M%s %sL%s %sL%s %s" stroke="%s" stroke-width="1.8" stroke-linecap="round" '
                'stroke-linejoin="round"/>' % (fmt(x + ADV * 0.12), fmt(mid + FS * 0.02), fmt(x + ADV * 0.4),
                                               fmt(mid + FS * 0.28), fmt(x + ADV * 0.9), fmt(mid - FS * 0.36), fill))
    raise ValueError(ch)


def terminal(t, title, lines, alt_title, desc, cols=COLS, marks=None):
    """Draw lines (already wrapped to `cols` columns) in the shared frame. The narrow
    frame (MOBILE_COLS) is the same terminal on a phone: same type, tighter margins."""
    c = THEMES[t]
    if cols == COLS:
        w = W
    else:
        w = int(round(cols * ADV + 2 * (MOBILE_PADX if cols == MOBILE_COLS else README_PADX)))
    padx = (w - cols * ADV) / 2.0
    gutter = max(0.0, 30.0 - padx) if marks else 0.0  # room for the step numbers on a phone
    w = int(round(w + gutter))
    left = padx + gutter
    H = int(round(BAR + PADY + LH * len(lines) - (LH - FS) + PADY + 4))
    b = [card(0, 0, w, H, c),
         '<path d="M1 %s.5H%d" stroke="%s"/>' % (BAR, w - 1, c["line"])]
    for i in range(3):
        b.append('<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (24 + i * 20, BAR // 2, c["dot"]))
    b.append(mono(w / 2.0, BAR / 2.0 + 5, title, 14, c["muted"], 400, anchor="middle"))
    # Three levels, so a terminal reads like a page: key items in ink, output in a softer grey,
    # notes in a light grey. Red only for the guess and errors.
    soft, note = TERM_GREYS[t]
    paint = {"text": (soft, 400), "ink": (c["ink"], 400), "bold": (c["ink"], 600),
             "dim": (note, 400), "red": (c["red"], 600), "redtext": (c["red"], 400),
             "green": (c["green"], 600), "greentext": (c["green"], 400)}
    y = BAR + PADY + FS * 0.8
    for line in lines:
        if line == RULE:
            b.append('<path d="M%s %sH%s" stroke="%s"/>' % (fmt(left), fmt(y - FS * 0.34), fmt(w - padx), c["line"]))
            y += LH
            continue
        col = 0
        for s, st in line:
            fill, wt = paint[st]
            for m in re.finditer(r"[%s]|[^%s]+" % (GLYPHS, GLYPHS), s):
                part = m.group(0)
                x = left + (col + m.start()) * ADV
                if part in GLYPHS:
                    b.append(glyph(part, x, y, fill))
                    continue
                core = part.strip(" ")
                lead = len(part) - len(part.lstrip(" "))
                if core:
                    b.append(mono(x + lead * ADV, y, core, FS, fill, wt))
            col += len(s)
        y += LH
    for i, n in (marks or {}).items():  # numbered steps, explained in the README under the image
        cy = BAR + PADY + FS * 0.8 + i * LH - FS * 0.33
        r = min(10.0, left / 2.0 - 1)
        b.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (fmt(left / 2.0), fmt(cy), fmt(r), c["ink"]))
        b.append(sans(left / 2.0, cy + r * 0.42, str(n), fmt(r * 1.25), c["paper"], 700, anchor="middle"))
    return svg(w, H, "\n".join(b), alt_title, desc)


# --------------------------------------------------------------------------
# A real Claude Code session, word for word, from docs/readme/session.json.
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
    marks = {}

    def add(runs_, indent):
        L.extend(wrap(runs_, cols, indent))

    add([("\u276f ", "dim"), (" ".join(sess["prompt"].split()), "text")], 2)
    for st in session_steps(sess):
        kind = st.get("type")
        L.append([])
        if kind == "search":
            caught = st.get("outcome") == "caught"
            if caught:
                marks[len(L)] = 1          # 1: the agent's own guess goes into a search
            elif "suggested" in (st.get("note") or ""):
                marks[len(L)] = 3          # 3: it searches again, without the guess
            add([("\u25cf ", "redtext" if caught else "greentext"), ("Web Search", "bold"),
                 ('("%s")' % st["query"], "text")], 2)
            msg = st.get("customs_message_ansi") or st.get("customs_message_plain")
            if msg:
                marks[len(L)] = 2          # 2: customs stops it and says what to search instead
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
            marks[len(L)] = 4              # 4: the answer comes from the sources, and says so
            add([("  " + st["excerpt_credit"], "text")], 2)
    # The empty input box closes the frame; no status line, since none was recorded for this run.
    L += [[], RULE, [("\u276f ", "dim")], RULE]
    return L, marks


def session_caption(sess):
    import datetime
    d = datetime.date.fromisoformat(sess["date"])
    return "Real Claude Code session \u00b7 Claude (%s) \u00b7 %s %d, %d" % (
        sess["model_name"], d.strftime("%b"), d.day, d.year)


def session(t, sess, cols=COLS):
    lines, marks = session_lines(sess, cols)
    cap = session_caption(sess) + " \u00b7 customs in %s mode" % sess["mode"]
    body = " / ".join(plain(ln).strip() for ln in lines if ln != RULE and plain(ln).strip())
    return terminal(t, "Claude (%s)" % sess["model_name"], lines, cap, cap + ". " + body, cols, marks)


# --------------------------------------------------------------------------
# `customs demo`, drawn from its own coloured output.
# --------------------------------------------------------------------------

def demo_raw(t):
    """What a first run of the README's one-liner prints: no hook yet, run as a script.
    The closing install hint is left out: the README shows one install line, under Install."""
    sys.path.insert(0, os.path.dirname(DOCS))
    import customs as _c
    _c.cli_name = lambda: "python3 customs.py"
    _c.hook_installed = lambda: False
    if t == "light":
        os.environ["CUSTOMS_THEME"] = "light"
    else:
        os.environ.pop("CUSTOMS_THEME", None)
    raw = _c.render_demo(color=True).split("\n")
    os.environ.pop("CUSTOMS_THEME", None)
    raw = [ln for ln in raw if not SGR.sub("", ln).strip().startswith("Use it in")]
    while raw and not raw[-1].strip():
        raw.pop()
    while raw and not raw[0].strip():
        raw.pop(0)
    return raw


def cut(runs_, a, b=None):
    """The columns a..b of a styled line."""
    out, col = [], 0
    for s, st in runs_:
        lo, hi = max(a - col, 0), len(s) if b is None else min(b - col, len(s))
        if lo < hi:
            out.append((s[lo:hi], st))
        col += len(s)
    return out


DEMO_CMD = [("$ ", "dim"), ("python3 customs.py demo", "text")]
LABEL_COLS = 19   # render_check puts every value at column 19


def terminal_demo(t):
    raw = demo_raw(t)
    lines = [DEMO_CMD, []]
    for ln in raw:
        lines += wrap(ansi_runs(ln), COLS, LABEL_COLS)
    return terminal(t, "python3 customs.py demo", lines, "customs demo",
                    "Output of python3 customs.py demo: "
                    + " / ".join(SGR.sub("", ln).strip() for ln in raw if ln.strip()))


def terminal_demo_mobile(t):
    """The same output on a phone: the last two searches (one query, caught when nobody gave
    the amount, cleared when you did), each value on its own line under its label."""
    raw = demo_raw(t)
    blocks, cur = [], []
    for ln in raw + [""]:
        if ln.strip():
            cur.append(ln)
        elif cur:
            blocks.append(cur)
            cur = []
    head_, examples, rest = blocks[0], blocks[1:5], blocks[5:]
    lines = [DEMO_CMD, []]
    for ln in head_:
        lines += wrap(ansi_runs(ln), MOBILE_COLS, 2)
    lines += [[], [("  \u2026 2 more searches", "dim")]]
    for ex in examples[2:]:
        lines.append([])
        for ln in ex:
            r = ansi_runs(ln)
            label_ = cut(r, 0, LABEL_COLS)
            if "".join(s for s, _ in label_).strip():
                lines.append(label_)
            lines += wrap([("    ", "text")] + cut(r, LABEL_COLS), MOBILE_COLS, 4)
    for blk in rest:
        lines.append([])
        for ln in blk:
            lines += wrap(ansi_runs(ln), MOBILE_COLS, 2)
    return terminal(t, "python3 customs.py demo", lines, "customs demo",
                    "The last two searches of python3 customs.py demo: "
                    + " / ".join(" ".join(SGR.sub("", ln).split()) for blk in examples[2:] for ln in blk), MOBILE_COLS)


# --------------------------------------------------------------------------
# Social preview (1280 x 640). Everything stays inside the 80 px safe border.
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Results, with their sources
# --------------------------------------------------------------------------

SHAPIRO_URL = "danshapiro.com/blog/2026/12/search-smuggling"


# Every figure below is from Dan Shapiro's post (Dec 8, 2026) and its run scorecard; see docs/LAUNCH.md.
SHAPIRO_MODELS = [  # (model family, the agent CLI it ran in, logo, [(model, runs that put a price in a search, runs)])
    ("GPT", "via Codex CLI 0.170.0", "OpenAI", [("Luna 6", 57, 100), ("Terra 6.1", 45, 100), ("Sol 6.2", 98, 100), ("Astra 6.2", 69, 100)]),
    ("Claude", "via Claude Code 2.1.326", "Claude Code", [("Haiku 5.5", 2, 100), ("Sonnet 5.5", 40, 100), ("Opus 5.5", 19, 100),
                                               ("Fable 5.2", 75, 100)]),
    ("Gemini", "via Antigravity CLI 1.5.17", "Gemini CLI", [("Hydrogen", 38, 100), ("Neon", 68, 100), ("Carbon", 68, 75)]),
]
SHAPIRO_THINKING = [  # (level, runs that put a price in a search, runs, searches per run)
    ("Low", 88, 275, 3.4), ("Medium", 115, 275, 5.4), ("High", 179, 275, 15.7), ("XHigh", 197, 250, 26.1)]
SHAPIRO_SOURCE = "RESEARCH \u00b7 DAN SHAPIRO, \u201cSEARCH SMUGGLING\u201d \u00b7 DEC 8, 2026"
assert sum(n for _, _, _, ms in SHAPIRO_MODELS for _, n, _ in ms) == 579
assert sum(r for _, _, _, ms in SHAPIRO_MODELS for _, _, r in ms) == 1075


def _phone(mobile):
    return (480, 24) if mobile else (W, 40)


def _source(b, c, w, pad, y, mobile):
    """The research label every Shapiro card starts with."""
    b.append(label(pad, y, "RESEARCH \u00b7 DAN SHAPIRO" if mobile else SHAPIRO_SOURCE, c["muted"], size=12, ls=1.0))
    if mobile:
        b.append(label(w - pad, y, "DEC 8, 2026", c["muted"], anchor="end", size=12, ls=1.0))


def shapiro(t, mobile=False):
    """Shapiro's 1,075 runs as 11 small squares, one per model, one dot per run: red when the run put a
    price into a search. Labelled as his research, with the setup underneath."""
    c = THEMES[t]
    w, pad = _phone(mobile)
    b = []
    _source(b, c, w, pad, 44, mobile)
    if mobile:
        b.append(head(pad - 2, 112, "579", 52, c["red"]))
        b.append(sans(pad, 142, "of 1,075 runs, the agent searched", 18, c["ink"], 600, ls=-0.3))
        b.append(sans(pad, 166, "with a price it guessed.", 18, c["ink"], 600, ls=-0.3))
        ly, y, slot, x0, pitch = 198, 232, (w - 2 * pad) / 4.0, pad, 8.6
    else:
        b.append(head(pad - 3, 132, "579", 64, c["red"]))
        b.append(sans(pad + 128, 106, "of 1,075 runs, the agent searched", 22, c["ink"], 600, ls=-0.4))
        b.append(sans(pad + 128, 134, "with a price it guessed.", 22, c["ink"], 600, ls=-0.4))
        ly, y, slot, x0, pitch = 168, 204, 150.0, 220, 7.4
    for i, (col, txt) in enumerate(((c["red"], "a run that searched with a guessed price"), (c["line"], "a run that didn't"))):
        lx = pad + (0 if mobile else 128) + i * (262 if mobile else 300)
        b.append('<circle cx="%s" cy="%s" r="4" fill="%s"/>' % (fmt(lx + 4), fmt(ly - 4), col))
        b.append(sans(lx + 14, ly, txt, 13, c["muted"]))
    for family, via, logo_name, ms in SHAPIRO_MODELS:
        if mobile:
            b.append(agent_logo(logo_name, pad, y + 2, 18, c))
            b.append(sans(pad + 26, y + 16, family, 16, c["ink"], 700))
            b.append(sans(w - pad, y + 16, via, 12, c["muted"], anchor="end"))
            y += 34
        else:
            b.append(agent_logo(logo_name, pad, y + 2, 20, c))
            b.append(sans(pad + 30, y + 18, family, 18, c["ink"], 700))
            b.append(sans(pad, y + 42, via[4:], 13, c["muted"]))
        for i, (name, n, runs) in enumerate(ms):
            sx = x0 + i * slot
            red, rest = [], []
            for k in range(runs):
                cx, cy = sx + (k % 10) * pitch + pitch / 2, y + (k // 10) * pitch + pitch / 2
                (red if k < n else rest).append('<circle cx="%s" cy="%s" r="%s"/>' % (fmt(cx), fmt(cy), fmt(pitch * 0.34)))
            b.append('<g fill="%s">%s</g><g fill="%s">%s</g>' % (c["red"], "".join(red), c["line"], "".join(rest)))
            b.append(sans(sx, y + 10 * pitch + 20, name, 14, c["ink"], 600))
            b.append(sans(sx, y + 10 * pitch + 37, "%d of %d" % (n, runs), 13, c["muted"]))
        last = y + 10 * pitch + 37   # baseline of this row's "n of N"
        y += 10 * pitch + 56
    # The footer: a hairline 22 px below the last labels, then the setup line 24 px below that.
    y = last + 22
    b.append('<path d="M%s %s.5H%s" stroke="%s"/>' % (fmt(pad), int(y), fmt(w - pad), c["line"]))
    y += 24
    setup = "11 MODELS \u00b7 25 RUNS AT EACH OF 4 THINKING LEVELS \u00b7 13,248 SEARCHES"
    if mobile:
        b.append(label(pad, y, "11 MODELS \u00b7 25 RUNS \u00d7 4 THINKING LEVELS", c["faint"], size=11, ls=0.8))
        b.append(label(pad, y + 20, "13,248 SEARCHES \u00b7 SEATTLE THERAPIST RATES", c["faint"], size=11, ls=0.8))
        H = int(y + 36)
    else:
        b.append(label(pad, y, setup, c["faint"], size=11, ls=0.8))
        b.append(label(w - pad, y, "THE QUESTION: SEATTLE THERAPIST RATES", c["faint"], size=11, ls=0.8, anchor="end"))
        H = int(y + 28)
    b.insert(0, card(0, 0, w, H, c))
    per = "; ".join("%s (%s): %s" % (f, v[4:], ", ".join("%s %d of %d" % (m, n, r) for m, n, r in ms))
                    for f, v, _, ms in SHAPIRO_MODELS)
    return svg(w, H, "\n".join(b), "Research by Dan Shapiro: in 579 of 1,075 runs, the agent searched with a price it guessed",
               "Dan Shapiro, Search Smuggling, Dec 8, 2026. 11 models, 25 runs at each of 4 thinking levels, 13,248 "
               "searches, one Seattle price question. 579 of 1,075 runs put a price into their own searches. One dot "
               "per run. " + per + ".")


def shapiro_cost(t, mobile=False):
    """Shapiro's two other findings, side by side: more thinking, more guessing; and the answers came out too low."""
    c = THEMES[t]
    w, pad = _phone(mobile)
    b = []
    pw = (w - 2 * pad) if mobile else (w / 2.0 - pad - 24)

    def thinking(x, y):
        b.append(sans(x, y, "More thinking, more guessing", 19, c["ink"], 700, ls=-0.3))
        b.append(sans(x, y + 24, "Runs that searched with a guessed price", 14, c["muted"]))
        top, bot = y + 66, y + 178
        xs = [x + 22 + i * (pw - 44) / 3.0 for i in range(4)]
        b.append('<path d="M%s %sH%s" stroke="%s"/>' % (fmt(x), fmt(bot), fmt(x + pw), c["line"]))
        pts = [(px, bot - n / float(r) * (bot - top)) for (_, n, r, _), px in zip(SHAPIRO_THINKING, xs)]
        b.append('<path d="M%s" stroke="%s" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
                 % (" L".join("%s %s" % (fmt(px), fmt(py)) for px, py in pts), c["red"]))
        for (level, n, r, _), (px, py) in zip(SHAPIRO_THINKING, pts):
            b.append('<circle cx="%s" cy="%s" r="5" fill="%s" stroke="%s" stroke-width="2"/>' % (fmt(px), fmt(py), c["red"], c["paper"]))
            b.append(sans(px, py - 13, "%d%%" % round(100.0 * n / r), 15, c["ink"], 700, anchor="middle"))
            b.append(sans(px, bot + 22, level, 13, c["muted"], anchor="middle"))
        return bot + 22

    def answers(x, y):
        b.append(sans(x, y, "The answers came out too low", 19, c["ink"], 700, ls=-0.3))
        b.append(sans(x, y + 24, "Average of 861 answers vs. the real answer", 14, c["muted"]))
        lo, hi = 150.0, 500.0
        x0, x1 = x + 10, x + pw - 10
        X = lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)  # noqa: E731
        ly = y + 140
        b.append('<path d="M%s %sH%s" stroke="%s" stroke-width="2"/>' % (fmt(x0), fmt(ly), fmt(x1), c["line"]))
        for v in (200, 300, 400, 500):
            b.append(sans(X(v), ly + 38, "$%d" % v, 13, c["faint"], anchor="middle"))
        b.append('<path d="M%s %sH%s" stroke="%s" stroke-width="4" stroke-linecap="round"/>' % (fmt(X(274)), fmt(ly), fmt(X(447)), c["red"]))
        for v, col, sub in ((274, c["red"], "average answer"), (447, c["ink"], "real answer")):
            b.append('<circle cx="%s" cy="%s" r="7" fill="%s"/>' % (fmt(X(v)), fmt(ly), col))
            b.append(head(X(v), ly - 36, "$%d" % v, 26, col, anchor="middle"))
            b.append(sans(X(v), ly - 16, sub, 13, c["muted"], anchor="middle"))
        return ly + 38

    if mobile:
        e = thinking(pad, 52)
        b.append('<path d="M%s %sH%s" stroke="%s"/>' % (fmt(pad), fmt(e + 30), fmt(w - pad), c["line"]))
        e = answers(pad, e + 78)
    else:
        e = max(thinking(pad, 56), answers(w / 2.0 + 24, 56))
        b.append('<path d="M%s 36V%s" stroke="%s"/>' % (fmt(w / 2.0 + 0.5), fmt(e + 4), c["line"]))
    H = int(e + 30)
    b.insert(0, card(0, 0, w, H, c))
    think = ", ".join("%s %d%%" % (n, round(100.0 * k / r)) for n, k, r, _ in SHAPIRO_THINKING)
    return svg(w, H, "\n".join(b), "Research by Dan Shapiro: more thinking, more guessing; the answers came out too low",
               "Dan Shapiro, Search Smuggling, Dec 8, 2026. Runs that put a price in a search, by thinking level: " + think +
               ". The 861 answers averaged $274; the real 95th percentile, in Medicare data, is $447.")


# What each agent said in its own answer, after customs stopped its guess (live runs, Dec 18, 2026).
LIVE = [
    ("Claude Code", "v2.1.352 \u00b7 Fable 5.2", "customs stopped the $300 I added to one search query, so I searched without it."),
    ("Codex CLI", "v0.179.0 \u00b7 gpt-6-luna", "Customs stopped the first web search because I included a guessed dollar amount."),
    ("Gemini CLI", "v0.74.1", "Customs stopped the $100 price cap I added, so I searched without it\u2026"),
    ("OpenCode", "v1.19.6 \u00b7 free model", "Customs stopped my first search because I guessed a $100 price cap you didn\u2019t specify\u2026"),
]


def _wrap_words(text, n):
    out, line = [], ""
    for wd in text.split():
        if line and len(line) + len(wd) + 1 > n:
            out.append(line)
            line = wd
        else:
            line = (line + " " + wd).strip()
    return out + [line]


def results(t, mobile=False):
    """customs' own results: precision on real searches, and four agents tested live, in their own words."""
    c = THEMES[t]
    w, pad = _phone(mobile)
    b = [label(pad, 48, "CUSTOMS, MEASURED", c["muted"])]
    if mobile:
        b.append(head(pad - 3, 112, "17 of 18", 56, c["ink"]))
        b.append(sans(pad, 144, "searches it flagged really had a", 17, c["text"], 500))
        b.append(sans(pad, 168, "guess in them. It missed none.", 17, c["text"], 500))
        x, y, qw, wrapn = pad, 222, w - 2 * pad, 44
        b.append('<path d="M%s 196H%s" stroke="%s"/>' % (fmt(pad), fmt(w - pad), c["line"]))
    else:
        b.append(head(pad - 4, 132, "17 of 18", 64, c["ink"]))
        b.append(sans(pad, 170, "searches it flagged really", 20, c["text"], 500, ls=-0.3))
        b.append(sans(pad, 196, "had a guess in them (94%).", 20, c["text"], 500, ls=-0.3))
        b.append(sans(pad, 232, "It missed none of the 17 real", 15, c["muted"]))
        b.append(sans(pad, 252, "guesses, in 669 agent searches.", 15, c["muted"]))
        b.append(sans(pad, 272, "A pilot; labels made with Claude.", 15, c["muted"]))
        x, y, qw, wrapn = 370, 92, w - 370 - pad, 52
        b.append(label(x, 48, "TESTED IN 4 AGENTS \u00b7 WHAT EACH ONE SAID", c["muted"]))
    if mobile:
        b.append(label(pad, y, "TESTED IN 4 AGENTS \u00b7 WHAT EACH SAID", c["muted"]))
        y += 40
    top = y
    for name, who, quote in LIVE:
        b.append(agent_logo(name, x, y - 17, 22, c))
        b.append(sans(x + 32, y, name, 17, c["ink"], 700, ls=-0.2))
        b.append(sans(x + qw, y, who, 13, c["muted"], anchor="end"))
        lines = _wrap_words(quote, wrapn)
        for i, ln in enumerate(lines):
            b.append(sans(x, y + 26 + i * 21, ("\u201c" if i == 0 else "") + ln + ("\u201d" if i == len(lines) - 1 else ""),
                          15, c["text"]))
        y += 26 + 21 * len(lines) + 24
    if not mobile:
        b.append('<path d="M%s 40V%s" stroke="%s"/>' % (fmt(x - 28.5), fmt(y - 24), c["line"]))
    H = int(y + 6)
    b.insert(0, card(0, 0, w, H, c))
    return svg(w, H, "\n".join(b), "customs results",
               "17 of 18 searches customs flagged really had a guess in them (94%), and it missed none of the 17 real "
               "guesses, in 669 agent searches (a pilot; labels made with Claude). "
               "Tested live on Dec 18, 2026: " + " ".join("%s (%s): \"%s\"" % (n, v, q) for n, v, q in LIVE))


# Agent logos from Simple Icons (CC0 icon data) and, for Codex and OpenAI, LobeHub Icons (MIT); the logos are
# trademarks of their owners, shown for compatibility only. A colour of None takes the theme's ink.
AGENT_LOGOS = {
    "Claude Code": [
        "#D97757",
        "m4.7144 15.9555 4.7174-2.6471.079-.2307-.079-.1275h-.2307l-.7893-.0486-2.6956-.0729-2.3375-.0971-2.2646-.1214-.5707-.1215-.5343-.7042.0546-.3522.4797-.3218.686.0608 1.5179.1032 2.2767.1578 1.6514.0972 2.4468.255h.3886l.0546-.1579-.1336-.0971-.1032-.0972L6.973 9.8356l-2.55-1.6879-1.3356-.9714-.7225-.4918-.3643-.4614-.1578-1.0078.6557-.7225.8803.0607.2246.0607.8925.686 1.9064 1.4754 2.4893 1.8336.3643.3035.1457-.1032.0182-.0728-.164-.2733-1.3539-2.4467-1.445-2.4893-.6435-1.032-.17-.6194c-.0607-.255-.1032-.4674-.1032-.7285L6.287.1335 6.6997 0l.9957.1336.419.3642.6192 1.4147 1.0018 2.2282 1.5543 3.0296.4553.8985.2429.8318.091.255h.1579v-.1457l.1275-1.706.2368-2.0947.2307-2.6957.0789-.7589.3764-.9107.7468-.4918.5828.2793.4797.686-.0668.4433-.2853 1.8517-.5586 2.9021-.3643 1.9429h.2125l.2429-.2429.9835-1.3053 1.6514-2.0643.7286-.8196.85-.9046.5464-.4311h1.0321l.759 1.1293-.34 1.1657-1.0625 1.3478-.8804 1.1414-1.2628 1.7-.7893 1.36.0729.1093.1882-.0183 2.8535-.607 1.5421-.2794 1.8396-.3157.8318.3886.091.3946-.3278.8075-1.967.4857-2.3072.4614-3.4364.8136-.0425.0304.0486.0607 1.5482.1457.6618.0364h1.621l3.0175.2247.7892.522.4736.6376-.079.4857-1.2142.6193-1.6393-.3886-3.825-.9107-1.3113-.3279h-.1822v.1093l1.0929 1.0686 2.0035 1.8092 2.5075 2.3314.1275.5768-.3218.4554-.34-.0486-2.2039-1.6575-.85-.7468-1.9246-1.621h-.1275v.17l.4432.6496 2.3436 3.5214.1214 1.0807-.17.3521-.6071.2125-.6679-.1214-1.3721-1.9246L14.38 17.959l-1.1414-1.9428-.1397.079-.674 7.2552-.3156.3703-.7286.2793-.6071-.4614-.3218-.7468.3218-1.4753.3886-1.9246.3157-1.53.2853-1.9004.17-.6314-.0121-.0425-.1397.0182-1.4328 1.9672-2.1796 2.9446-1.7243 1.8456-.4128.164-.7164-.3704.0667-.6618.4008-.5889 2.386-3.0357 1.4389-1.882.929-1.0868-.0062-.1579h-.0546l-6.3385 4.1164-1.1293.1457-.4857-.4554.0608-.7467.2307-.2429 1.9064-1.3114Z"
    ],
    "Gemini CLI": [
        "#8E75B2",
        "M11.04 19.32Q12 21.51 12 24q0-2.49.93-4.68.96-2.19 2.58-3.81t3.81-2.55Q21.51 12 24 12q-2.49 0-4.68-.93a12.3 12.3 0 0 1-3.81-2.58 12.3 12.3 0 0 1-2.58-3.81Q12 2.49 12 0q0 2.49-.96 4.68-.93 2.19-2.55 3.81a12.3 12.3 0 0 1-3.81 2.58Q2.49 12 0 12q2.49 0 4.68.96 2.19.93 3.81 2.55t2.55 3.81"
    ],
    "OpenCode": [
        None,
        "M22 24H2V0h20zM17 4.8H7v14.4h10z"
    ],
    "Codex CLI": [
        None,
        "M8.086.457a6.105 6.105 0 013.046-.415c1.333.153 2.521.72 3.564 1.7a.117.117 0 00.107.029c1.408-.346 2.762-.224 4.061.366l.063.03.154.076c1.357.703 2.33 1.77 2.918 3.198.278.679.418 1.388.421 2.126a5.655 5.655 0 01-.18 1.631.167.167 0 00.04.155 5.982 5.982 0 011.578 2.891c.385 1.901-.01 3.615-1.183 5.14l-.182.22a6.063 6.063 0 01-2.934 1.851.162.162 0 00-.108.102c-.255.736-.511 1.364-.987 1.992-1.199 1.582-2.962 2.462-4.948 2.451-1.583-.008-2.986-.587-4.21-1.736a.145.145 0 00-.14-.032c-.518.167-1.04.191-1.604.185a5.924 5.924 0 01-2.595-.622 6.058 6.058 0 01-2.146-1.781c-.203-.269-.404-.522-.551-.821a7.74 7.74 0 01-.495-1.283 6.11 6.11 0 01-.017-3.064.166.166 0 00.008-.074.115.115 0 00-.037-.064 5.958 5.958 0 01-1.38-2.202 5.196 5.196 0 01-.333-1.589 6.915 6.915 0 01.188-2.132c.45-1.484 1.309-2.648 2.577-3.493.282-.188.55-.334.802-.438.286-.12.573-.22.861-.304a.129.129 0 00.087-.087A6.016 6.016 0 015.635 2.31C6.315 1.464 7.132.846 8.086.457zm-.804 7.85a.848.848 0 00-1.473.842l1.694 2.965-1.688 2.848a.849.849 0 001.46.864l1.94-3.272a.849.849 0 00.007-.854l-1.94-3.393zm5.446 6.24a.849.849 0 000 1.695h4.848a.849.849 0 000-1.696h-4.848z"
    ],
    "OpenAI": [
        None,
        "M9.205 8.658v-2.26c0-.19.072-.333.238-.428l4.543-2.616c.619-.357 1.356-.523 2.117-.523 2.854 0 4.662 2.212 4.662 4.566 0 .167 0 .357-.024.547l-4.71-2.759a.797.797 0 00-.856 0l-5.97 3.473zm10.609 8.8V12.06c0-.333-.143-.57-.429-.737l-5.97-3.473 1.95-1.118a.433.433 0 01.476 0l4.543 2.617c1.309.76 2.189 2.378 2.189 3.948 0 1.808-1.07 3.473-2.76 4.163zM7.802 12.703l-1.95-1.142c-.167-.095-.239-.238-.239-.428V5.899c0-2.545 1.95-4.472 4.591-4.472 1 0 1.927.333 2.712.928L8.23 5.067c-.285.166-.428.404-.428.737v6.898zM12 15.128l-2.795-1.57v-3.33L12 8.658l2.795 1.57v3.33L12 15.128zm1.796 7.23c-1 0-1.927-.332-2.712-.927l4.686-2.712c.285-.166.428-.404.428-.737v-6.898l1.974 1.142c.167.095.238.238.238.428v5.233c0 2.545-1.974 4.472-4.614 4.472zm-5.637-5.303l-4.544-2.617c-1.308-.761-2.188-2.378-2.188-3.948A4.482 4.482 0 014.21 6.327v5.423c0 .333.143.571.428.738l5.947 3.449-1.95 1.118a.432.432 0 01-.476 0zm-.262 3.9c-2.688 0-4.662-2.021-4.662-4.519 0-.19.024-.38.047-.57l4.686 2.71c.286.167.571.167.856 0l5.97-3.448v2.26c0 .19-.07.333-.237.428l-4.543 2.616c-.619.357-1.356.523-2.117.523zm5.899 2.83a5.947 5.947 0 005.827-4.756C22.287 18.339 24 15.84 24 13.296c0-1.665-.713-3.282-1.998-4.448.119-.5.19-.999.19-1.498 0-3.401-2.759-5.947-5.946-5.947-.642 0-1.26.095-1.88.31A5.962 5.962 0 0010.205 0a5.947 5.947 0 00-5.827 4.757C1.713 5.447 0 7.945 0 10.49c0 1.666.713 3.283 1.998 4.448-.119.5-.19 1-.19 1.499 0 3.401 2.759 5.946 5.946 5.946.642 0 1.26-.095 1.88-.309a5.96 5.96 0 004.162 1.713z"
    ]
}


def agent_logo(name, x, y, size, c):
    fill, d = AGENT_LOGOS[name]
    return ('<path transform="translate(%s %s) scale(%s)" fill="%s" fill-rule="evenodd" d="%s"/>'
            % (fmt(x), fmt(y), fmt(size / 24.0), fill or c["ink"], d))


INSTALL_CMD = [("$ ", "dim"), ("curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh", "text")]


def install_raw():
    """The real output of `customs install` in an empty home with Claude Code, Codex, Gemini CLI and OpenCode found."""
    import contextlib
    import io
    import shutil
    import tempfile
    sys.path.insert(0, os.path.dirname(DOCS))
    import customs as _c
    home = tempfile.mkdtemp()
    os.makedirs(os.path.join(home, ".claude"))
    os.makedirs(os.path.join(home, ".customs"))
    script = os.path.join(home, ".customs", "customs.py")
    shutil.copy(_c.__file__, script)
    keep = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "XDG_CONFIG_HOME", "CUSTOMS_HOME", "CODEX_HOME",
                                           "FORCE_COLOR", "NO_COLOR")}
    os.environ.update(HOME=home, USERPROFILE=home, XDG_CONFIG_HOME=os.path.join(home, ".config"),
                      CODEX_HOME=os.path.join(home, ".codex"),
                      CUSTOMS_HOME=os.path.join(home, ".customs"), FORCE_COLOR="1")
    os.environ.pop("NO_COLOR", None)
    found = _c.agent_found
    _c.agent_found = lambda a: a["id"] in ("claude-code", "gemini", "opencode", "codex")
    _c.cli_name = lambda: "customs"
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            _c.install(script=script)
    finally:
        _c.agent_found = found
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(home, ignore_errors=True)
    raw = buf.getvalue().split("\n")
    while raw and not raw[-1].strip():
        raw.pop()
    while raw and not raw[0].strip():
        raw.pop(0)
    return raw


PROMPT_AGENTS = [("Claude Code", "Claude Code"), ("Codex CLI", "Codex"), ("Gemini CLI", "Gemini CLI"), ("OpenCode", "OpenCode")]


def agent_prompt(t, mobile=False):
    """Install by asking your agent: the four agents to paste the line into (the line itself is a code block
    under the picture, so it can be copied)."""
    c = THEMES[t]
    soft, note = TERM_GREYS[t]
    cols = MOBILE_COLS if mobile else README_COLS
    padx = MOBILE_PADX if mobile else README_PADX
    w = int(round(cols * ADV + 2 * padx))
    b = []
    # The four agents, centred: one row, or on a phone two rows of two. Sized to read clearly once
    # GitHub scales the picture down to the page (about 0.8 on a desktop, 0.75 on a phone).
    size, fs, gap = (28, 20, 34) if mobile else (32, 22, 60)
    name_w = lambda n: len(n) * fs * 0.56
    item = lambda n: size + 10 + name_w(n)
    rows = [PROMPT_AGENTS[:2], PROMPT_AGENTS[2:]] if mobile else [PROMPT_AGENTS]
    pad, step = 30, size + 20
    y = pad + size / 2.0 + fs * 0.35  # text baseline, with the logo centred on the text
    for row in rows:
        total = sum(item(n) for _, n in row) + gap * (len(row) - 1)
        x = (w - total) / 2.0
        for key, n in row:
            b.append(agent_logo(key, x, y - fs * 0.35 - size / 2.0, size, c))
            b.append(sans(x + size + 10, y, n, fs, c["text"], 600))
            x += item(n) + gap
        y += step
    y = y - step + (size / 2.0 - fs * 0.35) + pad - 6
    H = int(round(y + 6))
    body = card(0, 0, w, H, c) + "\n" + "\n".join(b)
    return svg(w, H, body, "Works in Claude Code, Codex, Gemini CLI and OpenCode",
               "Paste the line below into Claude Code, Codex, Gemini CLI or OpenCode.")


def install_term(t):
    raw = install_raw()
    lines = wrap(INSTALL_CMD, README_COLS, 2) + [[]] + [ansi_runs(ln) for ln in raw]
    return terminal(t, "install", lines, "customs install",
                    "One line installs customs: " + " / ".join(SGR.sub("", ln).strip() for ln in raw if ln.strip()),
                    README_COLS)



# --------------------------------------------------------------------------
# Try it: the three modes, and a real `customs report`.
# --------------------------------------------------------------------------


MODE_QUERY, MODE_GUESS = "best laptop under $800", "$800"


def mode_messages():
    """customs' real message for the example search in each mode, from running its hook."""
    import subprocess
    import tempfile
    import shutil
    script = os.path.join(os.path.dirname(DOCS), "customs.py")
    out = {}
    for mode in ("warn", "block", "rewrite"):
        home = tempfile.mkdtemp()
        env = dict(os.environ, CUSTOMS_HOME=home, CUSTOMS_MODE=mode, PYTHONIOENCODING="utf-8")
        env.pop("NO_COLOR", None)
        ev = {"hook_event_name": "PreToolUse", "session_id": "modes", "tool_name": "WebSearch",
              "tool_input": {"query": MODE_QUERY}}
        try:
            r = subprocess.run([sys.executable, script, "hook"], input=json.dumps(ev), text=True, encoding="utf-8",
                               env=env, capture_output=True, check=True)
        finally:
            shutil.rmtree(home, ignore_errors=True)
        out[mode] = json.loads(r.stdout)["systemMessage"].strip("\n").split("\n")
    return out


def modes_term(t, mobile=False):
    """One question, one search with a guess, and what happens in each mode, as Claude Code shows it.
    customs' lines are its real output; the question and search are the example."""
    cols = MOBILE_COLS if mobile else README_COLS
    msgs = mode_messages()
    L = [[("\u276f ", "dim"), ("Which laptop should I buy?", "text")], [],
         [("\u25cf ", "redtext"), ("Web Search", "bold"), ('("best laptop under $800")', "text")]]
    labels = [("warn", "default"), ("block", ""), ("rewrite", "")]
    pad = 0 if mobile else 14
    for mode, tag in labels:
        L.append([])
        head = [(mode.upper(), "bold")] + ([("  " + tag, "dim")] if tag else [])
        body = []
        for k, ln in enumerate(msgs[mode]):
            lead = [("\u23bf  ", "dim")] if k == 0 else [("   ", "text")]
            body.append(lead + customs_runs(ln))
        if mode == "block":
            body.append([("\u23bf  ", "dim"), ("Error: PreToolUse:WebSearch hook error: customs did not send this search.", "redtext")])
        if mode in ("warn", "block"):
            body.append([("\u25cf ", "greentext"), ("Web Search", "bold"), ('("best laptop")', "text")])
        if mobile:
            L.append(head)
            for row in body:
                L.extend(wrap([("  ", "text")] + row, cols, 5))
        else:
            first = True
            for row in body:
                lead = head + [(" " * (pad - sum(len(x) for x, _ in head)), "text")] if first else [(" " * pad, "text")]
                L.extend(wrap(lead + row, cols, pad + 3))
                first = False
    L += [[], RULE, [("change it  ", "dim"), ("customs mode block", "bold")] + ([] if mobile else [("   (or warn, rewrite)", "dim")])]
    desc = ("Claude Code. You ask: Which laptop should I buy? Claude searches 'best laptop under $800'. "
            + " ".join("%s: %s." % (m.upper(), " ".join(SGR.sub("", x) for x in msgs[m])) for m in ("warn", "block", "rewrite"))
            + " In warn and block, Claude then searches 'best laptop'.")
    return terminal(t, "Claude Code \u00b7 one search, three modes", L, "What each mode does", desc, cols)

REPORT_SEARCHES = ["Seattle therapist fee $300 per session", "best laptop under $800", "senior engineer salary Berlin",
                   "used peloton bike price"]


def report_raw():
    """The real, coloured output of `customs report` after four searches by one agent."""
    import subprocess
    import tempfile
    import shutil
    script = os.path.join(os.path.dirname(DOCS), "customs.py")
    home = tempfile.mkdtemp()
    env = dict(os.environ, CUSTOMS_HOME=home, FORCE_COLOR="1", PYTHONIOENCODING="utf-8")
    env.pop("NO_COLOR", None)
    env.pop("CUSTOMS_MODE", None)
    try:
        for q in REPORT_SEARCHES:
            ev = {"hook_event_name": "PreToolUse", "session_id": "readme", "tool_name": "WebSearch",
                  "tool_input": {"query": q}, "model": "claude-fable-5-2"}
            subprocess.run([sys.executable, script, "hook"], input=json.dumps(ev), text=True, env=env,
                           capture_output=True, check=True)
        out = subprocess.run([sys.executable, script, "report"], text=True, encoding="utf-8", env=env,
                             capture_output=True, check=True).stdout
    finally:
        shutil.rmtree(home, ignore_errors=True)
    raw = out.split("\n")
    while raw and not raw[-1].strip():
        raw.pop()
    while raw and not raw[0].strip():
        raw.pop(0)
    return raw


def report_term(t):
    raw = report_raw()
    lines = [[("$ ", "dim"), ("customs report", "text")], []] + [ansi_runs(ln) for ln in raw]
    return terminal(t, "customs report", lines, "customs report",
                    "What customs caught this week: " + " / ".join(SGR.sub("", ln).strip() for ln in raw if ln.strip()),
                    README_COLS)

def social():
    """The link preview (1280 x 640), as minimal as the best repos keep theirs: the logo and one line."""
    SW, SH = 1280, 640
    c = THEMES["light"]
    h = 112
    _, lw = lockup(0, 0, h, c["ink"], c["red"])
    lk, _ = lockup((SW - lw) / 2.0, 214, h, c["ink"], c["red"])
    b = ['<rect width="%d" height="%d" fill="%s"/>' % (SW, SH, c["paper"]), lk,
         sans(SW / 2.0, 430, "Catches guesses in your AI agent\u2019s web searches.", 40, c["muted"], 500,
              anchor="middle", ls=-0.6)]
    return svg(SW, SH, "\n".join(b), "customs", "customs: catches guesses in your AI agent's web searches.")


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {}
    sess = None
    if os.path.exists(SESSION):
        with open(SESSION, encoding="utf-8") as f:
            sess = json.load(f)
    for t in THEMES:
        files["terminal-%s.svg" % t] = terminal_demo(t)
        for name, fn in (("shapiro", shapiro), ("cost", shapiro_cost), ("results", results)):
            files["%s-%s.svg" % (name, t)] = fn(t)
            files["%s-mobile-%s.svg" % (name, t)] = fn(t, mobile=True)
        files["install-%s.svg" % t] = install_term(t)
        files["prompt-%s.svg" % t] = agent_prompt(t)
        files["prompt-mobile-%s.svg" % t] = agent_prompt(t, mobile=True)
        files["report-%s.svg" % t] = report_term(t)
        files["modes-%s.svg" % t] = modes_term(t)
        files["modes-mobile-%s.svg" % t] = modes_term(t, mobile=True)
        files["terminal-mobile-%s.svg" % t] = terminal_demo_mobile(t)
        if sess:
            files["session-%s.svg" % t] = session(t, sess, README_COLS)
            files["session-mobile-%s.svg" % t] = session(t, sess, MOBILE_COLS)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    with open(os.path.join(HERE, "social.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(social())
    print("wrote %d files to %s%s" % (len(files), OUT, "" if sess else " (no session.json: session-*.svg skipped)"))


if __name__ == "__main__":
    main()
