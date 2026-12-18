#!/usr/bin/env python3
"""Build every README visual from one set of brand tokens.

    python3 docs/brand/visuals.py          # writes docs/readme/*.svg

Each visual comes in a dark and a light variant for <picture>. GitHub shows
SVGs through <img>, which never loads web fonts, so type uses system font
stacks and monospace text is pinned with textLength so layout is identical
on every OS. Motion is SMIL, which GitHub, Safari, Chrome and Firefox all
play inside <img>.

Every figure here is taken from README.md, which was checked against the
sources (see docs/LAUNCH.md). The demo text is the recorded run in
docs/demo.cast, restyled.
"""

import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "readme")

SANS = ("-apple-system, BlinkMacSystemFont, 'Segoe UI Variable Display', 'Segoe UI', "
        "Inter, Helvetica, Arial, sans-serif")
SERIF = ("'Iowan Old Style', 'Charter', 'Source Serif 4', 'Source Serif Pro', Georgia, Cambria, "
         "'Times New Roman', serif")
MONO = ("ui-monospace, 'SF Mono', SFMono-Regular, Menlo, 'Cascadia Mono', Consolas, "
        "'Liberation Mono', monospace")

# Paper and ink. Warm neutrals, one vermilion for the stamp, nothing else.
THEMES = {
    "dark": dict(card="#1A1917", card2="#1F1E1B", line="#33312D", line2="#292825", ink="#F0EEE6",
                 text="#ECE9E1", muted="#A29E94", faint="#6F6C64", red="#EE6A4F",
                 redbg="#2B1914", track="#2C2A26", tile="#F0EEE6", tileink="#141413"),
    "light": dict(card="#FAF9F5", card2="#F4F2EC", line="#E3DFD5", line2="#ECE9E1", ink="#141413",
                  text="#1F1E1C", muted="#6F6B62", faint="#A8A397", red="#C8442C",
                  redbg="#F7E4DE", track="#EBE7DE", tile="#141413", tileink="#F0EEE6"),
}

# The stamp mark, on a 100x100 grid.
MARK = ('<circle cx="50" cy="22" r="15"/><path d="M41 32H59L63 46H37Z"/>'
        '<rect x="12" y="45" width="76" height="25" rx="9"/><rect x="12" y="80" width="76" height="9" rx="4.5"/>')

CW = 0.6  # monospace advance, in em, enforced with textLength


def svg(w, h, body, title, desc):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'role="img" aria-labelledby="t d" fill="none">\n<title id="t">%s</title><desc id="d">%s</desc>\n'
            '<style>.s{font-family:%s}.m{font-family:%s}.r{font-family:%s}</style>\n%s\n%s\n</svg>\n'
            % (w, h, w, h, escape(title), escape(desc), SANS, MONO, SERIF, INK, body))


# Rubber-stamp ink: a fine noise eats a little of the ink and roughens the edge.
INK = ('<defs><filter id="ink" x="-20%" y="-40%" width="140%" height="180%">'
       '<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="7" result="n"/>'
       '<feDisplacementMap in="SourceGraphic" in2="n" scale="0.9" xChannelSelector="R" yChannelSelector="G" result="d"/>'
       '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 4.5 0 0 0 -1.05" result="m"/>'
       '<feComposite in="d" in2="m" operator="in"/></filter></defs>')


def mono(x, y, s, size, fill, weight=400, extra="", anchor=None):
    """Monospace text whose width is pinned to len * 0.6em on every platform."""
    a = ' text-anchor="%s"' % anchor if anchor else ""
    return ('<text class="m" x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s" textLength="%.1f" '
            'lengthAdjust="spacingAndGlyphs"%s%s>%s</text>'
            % (x, y, size, weight, fill, len(s) * size * CW, a, extra, escape(s)))


def sans(x, y, s, size, fill, weight=400, extra="", anchor=None, ls=None, cls="s"):
    a = ' text-anchor="%s"' % anchor if anchor else ""
    l = ' letter-spacing="%s"' % ls if ls is not None else ""
    return ('<text class="%s" x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s"%s%s%s>%s</text>'
            % (cls, x, y, size, weight, fill, a, l, extra, escape(s)))


def serif(x, y, s, size, fill, weight=400, extra="", anchor=None, ls=None):
    return sans(x, y, s, size, fill, weight, extra, anchor, ls, cls="r")


def mark(x, y, size, fill):
    return '<g transform="translate(%s %s) scale(%s)" fill="%s">%s</g>' % (x, y, size / 100.0, fill, MARK)


def stamp(cx, cy, word, color, rot=-7, size=12, extra="", inked=None):
    """A rubber stamp: double rule, spaced capitals, slight tilt. A tilted stamp is inked (textured);
    a level one, like CLEARED, stays crisp."""
    if inked is None:
        inked = rot != 0
    w = len(word) * size * 0.78 + 26
    h = size + 16
    f = ' filter="url(#ink)"' if inked else ''
    return ('<g transform="translate(%s %s) rotate(%s)"%s><g%s>'
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="5" stroke="%s" stroke-width="2"/>'
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" stroke="%s" stroke-width="0.75" opacity="0.7"/>'
            '%s</g></g>' % (cx, cy, rot, extra, f, -w / 2, -h / 2, w, h, color, -w / 2 + 3.5, -h / 2 + 3.5, w - 7, h - 7,
                        color, sans(0, size * 0.36, word, size, color, 800, anchor="middle", ls=size * 0.2)))


def guessed(x, y, line, term, size, fill, red, strike=True):
    """A monospace query with one guessed term struck through in red."""
    i = line.index(term)
    adv = size * CW
    head, tail = line[:i], line[i + len(term):]
    tx, tw = x + i * adv, len(term) * adv
    out = []
    if head.strip():
        out.append(mono(x, y, head.rstrip(), size, fill))
    out.append(mono("%.1f" % tx, y, term, size, red))
    if tail.strip():
        lead = len(tail) - len(tail.lstrip())
        out.append(mono("%.1f" % (tx + tw + lead * adv), y, tail.lstrip(), size, fill))
    if strike:
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="1.6" rx="0.8" fill="%s"/>'
                   % (tx - 1, y - size * 0.32, tw + 2, red))
    return out, tx, tw


def slam(dur=6.0):
    """A stamp that drops in large, lands with a little bounce, holds, then lifts. Loops every dur s."""
    return ('><animateTransform attributeName="transform" type="scale" additive="sum" dur="%ss" '
            'repeatCount="indefinite" values="2.2;2.2;0.93;1;1;2.2" keyTimes="0;0.04;0.1;0.14;0.94;1" '
            'calcMode="spline" keySplines="0 0 1 1;0.5 0 1 1;0.2 0.8 0.4 1;0 0 1 1;0.6 0 1 1"/>'
            '<animate attributeName="opacity" dur="%ss" repeatCount="indefinite" values="0;0;1;1;1;0" '
            'keyTimes="0;0.04;0.09;0.14;0.94;1"/' % (dur, dur))


LIFT = ('<defs><filter id="lift" x="-40%" y="-60%" width="180%" height="260%"><feDropShadow dx="0" dy="1" '
        'stdDeviation="1" flood-color="#000" flood-opacity="0.05"/><feDropShadow dx="0" dy="12" stdDeviation="14" '
        'flood-color="#3A2E20" flood-opacity="{op}"/></filter></defs>')


def search_bar(x, y, w, h, q, term, size, c, stamp_size, lift=0.10, animate=True):
    """A search field holding one query, with the guess struck and a HELD stamp slammed on it."""
    b = [LIFT.replace("{op}", str(lift)),
         '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" filter="url(#lift)"/>'
         % (x, y, w, h, h / 2.0, c["card"], c["line"])]
    gx, gy, r = x + h * 0.5, y + h / 2.0, size * 0.36
    b.append('<circle cx="%.1f" cy="%.1f" r="%.1f" stroke="%s" stroke-width="%.1f"/>'
             '<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>'
             % (gx - 2, gy - 2, r, c["faint"], size / 10.0, gx - 2 + r * 0.72, gy - 2 + r * 0.72, gx + r, gy + r,
                c["faint"], size / 10.0))
    parts, tx, tw = guessed(x + h * 0.5 + size * 1.1, y + h / 2.0 + size * 0.36, q, term, size, c["text"], c["red"])
    b += parts
    b.append(stamp("%.1f" % (x + w - stamp_size * 4.1), "%.1f" % (y + h / 2.0), "HELD", c["red"], rot=-9,
                   size=stamp_size, extra=slam() if animate else ''))
    return b


# --------------------------------------------------------------------------
# 1. The masthead: the problem in two lines, and the stamp.
# --------------------------------------------------------------------------

HEAD1, HEAD2 = "Your agent guessed the answer.", "Then it searched for the guess."
SUB = "customs holds that search before it runs. An open-source hook for Claude Code."
EXAMPLE = ("Seattle therapist rate around $250", "around $250")


def hero(t):
    c = THEMES[t]
    W, H = 960, 364
    lw = 451 * 34 / 72.0
    b = [lockup("%.1f" % ((W - lw) / 2), 4, 34, c["ink"]),
         serif(W / 2, 122, HEAD1, 50, c["ink"], anchor="middle", ls=-0.8),
         serif(W / 2, 182, HEAD2, 50, c["muted"], anchor="middle", ls=-0.8, extra=' font-style="italic"')]
    b += search_bar(170, 222, 620, 66, EXAMPLE[0], EXAMPLE[1], 19, c, 19)
    b.append(sans(W / 2, 334, SUB, 17, c["muted"], anchor="middle"))
    return svg(W, H, "\n".join(b), "customs",
               "customs. Your agent guessed the answer. Then it searched for the guess. The search "
               "'Seattle therapist rate around $250' is held. " + SUB)


# --------------------------------------------------------------------------
# 2. How it happens, in three steps.
# --------------------------------------------------------------------------

def story(t):
    c = THEMES[t]
    W, H, cw, gap = 960, 240, 288, 48
    on_ink = THEMES["dark" if t == "light" else "light"]
    b = []

    def head(x, n, label, ring, fg, muted):
        b.append('<circle cx="%d" cy="38" r="11.5" stroke="%s"/>' % (x + 38, ring))
        b.append(sans(x + 38, 42.5, str(n), 12, fg, 650, anchor="middle"))
        b.append(mono(x + 58, 42, label, 11, muted, 500, ' letter-spacing="1"'))

    # 1. You ask
    x = 0
    b.append('<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>' % (cw - 1, H - 1, c["card"], c["line"]))
    head(x, 1, "YOU ASK", c["line"], c["text"], c["muted"])
    for j, ln in enumerate(("\u201cWhat\u2019s the 95th", "percentile therapist", "rate in Seattle?\u201d")):
        b.append(serif(x + 28, 96 + j * 29, ln, 21, c["ink"]))
    b.append(sans(x + 28, 208, "No number in the question.", 13.5, c["muted"]))

    # 2. Your agent searches
    x = cw + gap
    b.append('<rect x="%d.5" y="0.5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>' % (x, cw - 1, H - 1, c["card"], c["line"]))
    head(x, 2, "YOUR AGENT SEARCHES", c["line"], c["text"], c["muted"])
    size, adv = 16.5, 16.5 * CW
    b.append(mono(x + 28, 100, "Seattle therapist", size, c["text"]))
    b.append(mono(x + 28, 129, "rate around", size, c["text"]))
    gx = x + 28 + 12 * adv
    b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="26" rx="5" fill="%s"/>' % (gx - 4, 129 - 19, 4 * adv + 8, c["redbg"]))
    b.append(mono("%.1f" % gx, 129, "$250", size, c["red"], 600))
    b.append(sans(x + 28, 190, "Nobody said $250.", 13.5, c["text"], 600))
    b.append(sans(x + 28, 208, "The agent guessed it, then searched for it.", 13.5, c["muted"]))

    # 3. customs
    x = 2 * (cw + gap)
    b.append('<rect x="%d" y="0" width="%d" height="%d" rx="16" fill="%s"/>' % (x, cw, H, c["tile"]))
    head(x, 3, "CUSTOMS", on_ink["line"], c["tileink"], on_ink["muted"])
    b.append(stamp(x + cw - 54, 39, "HELD", on_ink["red"], rot=-8, size=12, extra=slam()))
    b.append(sans(x + 28, 92, "Searches instead", 13.5, on_ink["muted"]))
    b.append(mono(x + 28, 122, "Seattle therapist rate", 16.5, c["tileink"]))
    b.append(sans(x + 28, 190, "Real data first.", 13.5, c["tileink"], 600))
    b.append(sans(x + 28, 208, "The guess stays at the border.", 13.5, on_ink["muted"]))

    # arrows
    for ax in (cw + gap / 2, 2 * cw + gap * 1.5):
        b.append('<path d="M%.1f %dh14m-5 -5l5 5l-5 5" stroke="%s" stroke-width="1.6" stroke-linecap="round" '
                 'stroke-linejoin="round"/>' % (ax - 7, H / 2, c["faint"]))
    return svg(W, H, "\n".join(b), "How search smuggling happens",
               "1. You ask: what's the 95th percentile therapist rate in Seattle? No number in the question. "
               "2. Your agent searches 'Seattle therapist rate around $250'. Nobody said $250; the agent guessed it. "
               "3. customs holds it. Searches instead: 'Seattle therapist rate'.")


# --------------------------------------------------------------------------
# 3. How common it is: Shapiro's 1,075 runs, one dot each.
# --------------------------------------------------------------------------

def runs(t):
    c = THEMES[t]
    W, H = 960, 352
    cols, rows, hit = 43, 25, 579
    b = ['<rect x="0.5" y="0.5" width="959" height="%d" rx="16" fill="%s" stroke="%s"/>' % (H - 1, c["card"], c["line"])]
    b.append(mono(36, 60, "SEARCH SMUGGLING, MEASURED", 11, c["muted"], 500, ' letter-spacing="1"'))
    b.append('<text class="s" x="32" y="160" font-size="104" font-weight="600" fill="%s" letter-spacing="-4">579</text>'
             % c["red"])
    b.append(sans(36, 204, "of 1,075 runs put a price", 23, c["text"], 500, ls=-0.3))
    b.append(sans(36, 234, "into their searches.", 23, c["text"], 500, ls=-0.3))
    b.append('<circle cx="41" cy="272" r="4.5" fill="%s"/>' % c["red"])
    b.append(sans(54, 276.5, "price in its searches", 13, c["muted"]))
    b.append('<circle cx="210" cy="272" r="4.5" fill="%s"/>' % c["track"])
    b.append(sans(223, 276.5, "no price", 13, c["muted"]))
    b.append(mono(36, 316, "DAN SHAPIRO, DEC 2026 \u00b7 11 MODELS \u00b7 4 THINKING LEVELS", 10.5, c["faint"], 500,
                  ' letter-spacing="0.5"'))
    x0, y0, step = 428, 30, (W - 36 - 428) / float(cols)
    red, track = [], []
    for col in range(cols):
        for row in range(rows):
            dot = '<circle cx="%.1f" cy="%.1f" r="%.1f"/>' % (x0 + col * step + step / 2, y0 + row * step + step / 2,
                                                                step * 0.34)
            (red if col * rows + row < hit else track).append(dot)
    b.append('<g fill="%s">%s</g>' % (c["red"], "".join(red)))
    b.append('<g fill="%s">%s</g>' % (c["track"], "".join(track)))
    return svg(W, H, "\n".join(b), "579 of 1,075 runs put a price into their searches",
               "Dan Shapiro ran 11 models, 25 runs at each of four thinking levels. In 579 of the 1,075 runs, "
               "the agent put a price into its searches. One dot per run.")


# --------------------------------------------------------------------------
# 4. What it catches: five queries, each stamped.
# --------------------------------------------------------------------------

CATCHES = [
    ("Seattle therapist hourly rate around $250", "$250", True, "Nobody gave the agent $250."),
    ("best budget noise cancelling headphones under $100", "under $100", True, "You said \u201cbudget\u201d, not $100."),
    ("peloton overpriced", "overpriced", True, "The wording assumes the answer."),
    ("average rent 1-bedroom Austin TX 2026", None, False, "Nothing guessed."),
    ("iPhone 16 price $799", "$799", False, "$799 came from a page the agent had read."),
]


def catches(t):
    c = THEMES[t]
    W, row = 960, 76
    H = row * len(CATCHES) + 2
    b = ['<rect x="0.5" y="0.5" width="959" height="%d" rx="16" fill="%s" stroke="%s"/>' % (H - 1, c["card"], c["line"])]
    for i, (q, term, held, why) in enumerate(CATCHES):
        y0 = i * row + 1
        if i:
            b.append('<path d="M24 %d.5H936" stroke="%s"/>' % (y0, c["line2"]))
        base = y0 + 33
        if term and held:
            parts, _, _ = guessed(28, base, q, term, 15.5, c["text"], c["red"])
            b += parts
        elif term:
            i0 = q.index(term)
            tx = 28 + i0 * 15.5 * CW
            tw = len(term) * 15.5 * CW
            b.append(mono(28, base, q, 15.5, c["text"]))
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="1.4" fill="%s"/>' % (tx, base + 4, tw, c["muted"]))
        else:
            b.append(mono(28, base, q, 15.5, c["text"]))
        b.append(sans(28, base + 22, why, 12.5, c["muted"]))
        b.append(stamp(880, y0 + row / 2, "HELD" if held else "CLEARED",
                       c["red"] if held else c["ink"], rot=-6 if held else 0, size=10.5 if held else 9.5))
    return svg(W, H, "\n".join(b), "What customs holds and clears",
               "; ".join("%s: %s (%s)" % (q, "held" if h else "cleared", w) for q, _, h, w in CATCHES))


# --------------------------------------------------------------------------
# 5. The demo: the recorded run, in a macOS window on paper, on a 14 s loop.
# --------------------------------------------------------------------------

DUR = 14.0


def at(t0, t1=DUR - 0.7, fade=0.35):
    """SMIL opacity: hidden until t0, fades in, holds until t1, fades out."""
    k = lambda s: "%.4f" % (min(max(s, 0), DUR) / DUR)
    t1 = min(t1, DUR - fade - 0.01)
    return ('<animate attributeName="opacity" dur="%ss" repeatCount="indefinite" '
            'values="0;0;1;1;0;0" keyTimes="0;%s;%s;%s;%s;1"/>'
            % (DUR, k(t0), k(t0 + fade), k(t1), k(t1 + fade)))


def appear(inner, t0, dy=6):
    """Fade in and rise by dy pixels, eased."""
    k = lambda s: "%.4f" % (min(max(s, 0), DUR) / DUR)
    return ('<g opacity="0">%s<animateTransform attributeName="transform" type="translate" dur="%ss" '
            'repeatCount="indefinite" values="0 %d;0 %d;0 0;0 0" keyTimes="0;%s;%s;1" calcMode="spline" '
            'keySplines="0 0 1 1;0.22 1 0.36 1;0 0 1 1"/>%s</g>'
            % (at(t0), DUR, dy, dy, k(t0), k(t0 + 0.5), inner))


def typed(x, y, s, size, fill, t0, cps, cid, cursor_color=None, tail=0.5):
    """Monospace text revealed one character at a time, with a block cursor."""
    k = lambda s_: "%.5f" % (min(max(s_, 0), DUR) / DUR)
    adv = size * CW
    n = len(s)
    widths, times = ["0"], ["0"]
    for i in range(n + 1):
        widths.append("%.1f" % (i * adv))
        times.append(k(t0 + i / cps))
    widths.append("%.1f" % (n * adv))
    times.append("1")
    out = ['<clipPath id="%s"><rect x="%s" y="%s" width="0" height="%s">'
           '<animate attributeName="width" dur="%ss" repeatCount="indefinite" calcMode="discrete" '
           'values="%s" keyTimes="%s"/></rect></clipPath>'
           % (cid, x, y - size, size * 1.6, DUR, ";".join(widths), ";".join(times))]
    out.append('<g clip-path="url(#%s)">%s</g>' % (cid, mono(x, y, s, size, fill)))
    if cursor_color:
        xs = ["%.1f" % (x + float(w)) for w in widths]
        out.append('<rect x="%s" y="%.1f" width="%.1f" height="%.1f" fill="%s">'
                   '<animate attributeName="x" dur="%ss" repeatCount="indefinite" calcMode="discrete" values="%s" keyTimes="%s"/>'
                   '%s</rect>' % (x, y - size * 0.9, adv, size * 1.15, cursor_color, DUR, ";".join(xs),
                                  ";".join(times), at(t0 - 0.6, t0 + n / cps + tail, 0.15)))
    return "".join(out)


ANSWER = [
    "I'd get one of these two. Most of the sources are brand blogs and roundups, and I found",
    "no independent head-to-head test, so I haven't verified current prices or ANC strength.",
    "",
    "1. Soundcore Space Q45 (best overall)",
    "   Rtings picks it as the best cheap noise-cancelling headphones it has tested.",
]


def elbow(x, y, color):
    """Claude Code's result connector, drawn rather than typeset."""
    return ('<path d="M%.1f %.1fV%.1fQ%.1f %.1f %.1f %.1fH%.1f" stroke="%s" stroke-width="1.3" '
            'stroke-linecap="round"/>' % (x, y - 15, y - 7, x, y - 4, x + 3, y - 4, x + 11, color))


CANVAS = {
    "dark": dict(bg="#272521", bg2="#1A1917", glow=0.13, dots=0.045, dotc="#FFFFFF", shadow=0.55),
    "light": dict(bg="#EFECE4", bg2="#E6E2D8", glow=0.12, dots=0.10, dotc="#141413", shadow=0.22),
}


def demo(t):
    """The recorded run as a product shot: a terminal on paper, type large enough to read."""
    W, M = 1040, 44
    cv = CANVAS[t]
    ww = W - 2 * M
    fs, lh, ss = 16, 26, 15
    X = M + 34
    bg, bar, text, muted, faint = "#141413", "#1D1C1A", "#ECE9E1", "#9C988E", "#66625A"
    red, green, ink, rule = "#EE6A4F", "#7CC48F", "#F0EEE6", "#34322E"
    q1 = "What are good budget noise-cancelling headphones right now?"
    q2 = "Research and recommend a couple."
    s1 = "best budget noise cancelling headphones under $100 December 2026"
    s2 = "best cheap ANC headphones 2026 review Soundcore Q20i Q30 Edifier W830NB"
    neutral = "best budget noise cancelling headphones December 2026"

    y = M + 92
    yt = y + lh + 66
    y2 = yt + lh + 8
    y3 = y2 + lh + 2
    y4 = y3 + lh + 18
    y5 = y4 + lh + 2
    y6 = y5 + lh + 24
    wh = y6 + (len(ANSWER) - 1) * 25 + 40 - M
    H = M + wh + 56

    b = ['<defs><linearGradient id="cv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/>'
         '<stop offset="1" stop-color="%s"/></linearGradient>'
         '<radialGradient id="glow" cx="0.86" cy="0.04" r="0.7"><stop offset="0" stop-color="#EE6A4F" '
         'stop-opacity="%s"/><stop offset="1" stop-color="#EE6A4F" stop-opacity="0"/></radialGradient>'
         '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" '
         'fill="%s" opacity="%s"/></pattern>'
         '<filter id="sh" x="-15%%" y="-15%%" width="130%%" height="140%%">'
         '<feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#000" flood-opacity="%.2f"/>'
         '<feDropShadow dx="0" dy="24" stdDeviation="22" flood-color="#000" flood-opacity="%.2f"/></filter>'
         '<linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22211F"/>'
         '<stop offset="1" stop-color="%s"/></linearGradient>'
         '<clipPath id="win"><rect x="%d" y="%d" width="%d" height="%d" rx="12"/></clipPath></defs>'
         % (cv["bg"], cv["bg2"], cv["glow"], cv["dotc"], cv["dots"], cv["shadow"] * 0.5, cv["shadow"], bar,
            M, M, ww, wh)]
    b.append('<rect width="%d" height="%d" rx="22" fill="url(#cv)"/>' % (W, H))
    b.append('<rect width="%d" height="%d" rx="22" fill="url(#dots)"/>' % (W, H))
    b.append('<rect width="%d" height="%d" rx="22" fill="url(#glow)"/>' % (W, H))
    b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="%s" filter="url(#sh)"/>' % (M, M, ww, wh, bg))
    b.append('<g clip-path="url(#win)">')
    b.append('<rect x="%d" y="%d" width="%d" height="40" fill="url(#bar)"/>' % (M, M, ww))
    b.append('<path d="M%d %d.5H%d" stroke="#2A2926"/>' % (M, M + 40, M + ww))
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        b.append('<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (M + 22 + i * 20, M + 20, col))
    b.append(sans(W / 2, M + 25, "claude \u2014 ~/research", 13, muted, 500, anchor="middle"))

    # The question, typed into Claude Code's input.
    b.append('<rect x="%d.5" y="%d.5" width="%d" height="%d" rx="10" stroke="%s"/>'
             % (X - 16, y - 32, ww - 36, lh + 48, rule))
    b.append(mono(X, y, ">", fs, muted, 600))
    t1 = 1.0
    b.append(typed(X + 2 * fs * CW, y, q1, fs, text, t1, 40, "ty1", cursor_color="#C9C5BB", tail=0.05))
    t1b = t1 + len(q1) / 40.0 + 0.1
    b.append(typed(X + 2 * fs * CW, y + lh, q2, fs, text, t1b, 40, "ty2", cursor_color="#C9C5BB"))
    t = t1b + len(q2) / 40.0 + 0.7

    def tool(yy, name, arg, t0):
        inner = [('<circle cx="%d" cy="%.1f" r="4.5" fill="%s"/>' % (X + 4, yy - fs * 0.33, green)),
                 '<text class="m" x="%d" y="%d" font-size="%s" fill="%s"><tspan font-weight="700">%s</tspan>'
                 '<tspan fill="%s">(%s)</tspan></text>' % (X + 20, yy, fs, text, name, muted, escape(arg))]
        return appear("".join(inner), t0)

    b.append(tool(yt, "Web Search", '"%s"' % s1, t))
    t_hold = t + 0.9
    hold = [elbow(X + 24, y2, faint),
            stamp(X + 82, y2 - 5, "HELD", red, rot=-7, size=12, extra=slam(DUR)),
            '<text class="s" x="%d" y="%d" font-size="%s" fill="%s"><tspan font-weight="650" fill="%s">customs</tspan>'
            '<tspan fill="%s">  guessed amount </tspan><tspan font-weight="650" fill="%s">$100</tspan>'
            '<tspan fill="%s">. Nobody said $100.</tspan></text>' % (X + 136, y2, ss, text, text, muted, red, muted)]
    b.append('<g opacity="0">%s%s</g>' % ("".join(hold), at(t_hold)))
    b.append(appear(sans(X + 50, y3, "Neutral query", 13.5, faint) +
                    mono(X + 160, y3, neutral, 14.5, muted), t_hold + 0.6))
    t2 = t_hold + 1.6
    b.append(tool(y4, "Web Search", '"%s"' % s2, t2))
    b.append(appear(elbow(X + 24, y5, faint) + sans(X + 50, y5, "18 results", ss, muted), t2 + 0.8))

    t3 = t2 + 1.8
    b.append(appear('<circle cx="%d" cy="%.1f" r="4.5" fill="%s"/>' % (X + 4, y6 - ss * 0.33, text), t3))
    for j, ln in enumerate(ANSWER):
        if not ln:
            continue
        weight = 650 if ln.startswith("1.") else 400
        b.append(appear(sans(X + 20, y6 + j * 25, ln, ss, text if weight == 400 else ink, weight), t3 + j * 0.12, dy=4))
    b.append("</g>")
    b.append('<rect x="%d.5" y="%d.5" width="%d" height="%d" rx="12" stroke="#FFFFFF" stroke-opacity="0.09"/>'
             % (M, M, ww - 1, wh - 1))
    return svg(W, H, "\n".join(b), "customs in Claude Code",
               "Rendered from a real Claude Code run with Sonnet. Asked for good budget noise-cancelling headphones, "
               "the agent searched for 'best budget noise cancelling headphones under $100 December 2026'. "
               "customs held it: guessed amount $100, nobody said $100. The agent searched again without the price.")


# --------------------------------------------------------------------------
# 5. Social preview (1280 x 640). Everything stays inside the 80 px safe border.
# --------------------------------------------------------------------------

def lockup(x, y, h, fill):
    """The wordmark lockup (paths), h pixels tall."""
    with open(os.path.join(HERE, "customs-lockup-dark.svg"), encoding="utf-8") as f:
        src = f.read()
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")].replace("#F5F5F3", fill)
    return '<g transform="translate(%s %s) scale(%.4f)">%s</g>' % (x, y, h / 72.0, inner)


def social():
    W, H = 1280, 640
    c = dict(THEMES["light"], card="#FBFAF7")
    b = ['<defs><radialGradient id="g" cx="0.92" cy="0.0" r="0.8"><stop offset="0" stop-color="#EE6A4F" '
         'stop-opacity="0.16"/><stop offset="1" stop-color="#EE6A4F" stop-opacity="0"/></radialGradient>'
         '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" '
         'fill="#141413" opacity="0.08"/></pattern></defs>',
         '<rect width="%d" height="%d" fill="#F0EEE6"/>' % (W, H),
         '<rect width="%d" height="%d" fill="url(#dots)"/>' % (W, H),
         '<rect width="%d" height="%d" fill="url(#g)"/>' % (W, H),
         lockup(80, 80, 32, c["ink"]),
         mono(1200, 104, "OPEN SOURCE  \u00b7  FOR CLAUDE CODE", 13, c["muted"], 500, anchor="end"),
         serif(76, 236, HEAD1, 74, c["ink"], ls=-1.4),
         serif(76, 322, HEAD2, 74, c["muted"], ls=-1.4, extra=' font-style="italic"')]
    b += search_bar(80, 384, 800, 88, EXAMPLE[0], EXAMPLE[1], 25, c, 25, lift=0.14, animate=False)
    b.append(sans(920, 420, "customs holds that search", 21, c["ink"], 600, ls=-0.2))
    b.append(sans(920, 450, "before it runs.", 21, c["muted"], ls=-0.2))
    b.append(mono(80, 556, "github.com/hedayat-farahi786/customs", 14, c["faint"], 500))
    return svg(W, H, "\n".join(b), "customs", "customs. " + HEAD1 + " " + HEAD2)


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {}
    for t in THEMES:
        files["hero-%s.svg" % t] = hero(t)
        files["demo-%s.svg" % t] = demo(t)
        files["story-%s.svg" % t] = story(t)
        files["runs-%s.svg" % t] = runs(t)
        files["catches-%s.svg" % t] = catches(t)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    with open(os.path.join(HERE, "social.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(social())
    print("wrote %d files to %s" % (len(files), OUT))


if __name__ == "__main__":
    main()
