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


# A stamp that slams down every 4 s: drops in large, lands, holds, lifts.
STAMP_SLAM = ('><animateTransform attributeName="transform" type="scale" additive="sum" dur="4s" '
              'repeatCount="indefinite" values="1.9;1.9;0.94;1;1;1.9" keyTimes="0;0.05;0.13;0.18;0.9;1" '
              'calcMode="spline" keySplines="0 0 1 1;0.5 0 1 1;0.2 0.8 0.4 1;0 0 1 1;0.6 0 1 1"/>'
              '<animate attributeName="opacity" dur="4s" repeatCount="indefinite" values="0;0;1;1;1;0" '
              'keyTimes="0;0.05;0.12;0.18;0.9;1"/')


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


# --------------------------------------------------------------------------
# 1. The flow: what the agent wanted, the stamp, what it should search.
# --------------------------------------------------------------------------

def flow(t):
    W, H = 960, 196
    c = THEMES[t]
    q, term, clean = "therapist rate around $250", "around $250", "therapist rate"
    b = []
    # left card
    b.append('<rect x="0.5" y="38.5" width="379" height="119" rx="16" fill="%s" stroke="%s"/>'
             % (c["card"], c["line"]))
    b.append(mono(28, 74, "YOUR AGENT WANTED TO SEARCH", 10.5, c["muted"], 500, ' letter-spacing="1"'))
    parts, tx, tw = guessed(28, 118, q, term, 18, c["text"], c["red"])
    b += parts
    b.append(sans(28, 140, "Nobody gave it $250. It's the model's guess.", 12.5, c["muted"]))
    # connectors
    for x1, x2 in ((380, 432), (528, 580)):
        b.append('<path d="M%d 98H%d" stroke="%s" stroke-width="1.5" stroke-dasharray="2 4" stroke-linecap="round"/>'
                 % (x1 + 10, x2 - 10, c["faint"]))
    # centre tile
    b.append('<rect x="432" y="50" width="96" height="96" rx="24" fill="%s"/>' % c["tile"])
    b.append(mark(452, 70, 56, c["tileink"]))
    b.append(stamp(480, 50, "HELD", c["red"], rot=-8, size=11, extra=STAMP_SLAM))
    # right card
    b.append('<rect x="580.5" y="38.5" width="379" height="119" rx="16" fill="%s" stroke="%s"/>'
             % (c["card2"], c["line"]))
    b.append(mono(608, 74, "WHAT IT SHOULD SEARCH", 10.5, c["muted"], 500, ' letter-spacing="1"'))
    b.append(mono(608, 118, clean, 18, c["text"]))
    b.append(sans(608, 140, "Real data first. The guess stays at the border.", 12.5, c["muted"]))
    b.append(stamp(905, 66, "CLEARED", c["ink"], rot=0, size=9))
    return svg(W, H, "\n".join(b), "customs holds a guessed search",
               "The agent wanted to search 'therapist rate around $250'. customs holds the guessed $250; "
               "the neutral query is 'therapist rate'.")


# --------------------------------------------------------------------------
# 2. What it catches: five real queries, each stamped.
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
# 3. The numbers: three cards, each with its own small chart.
# --------------------------------------------------------------------------

def stats(t):
    c = THEMES[t]
    W, H, cw, gap = 960, 300, 296, 36
    b = []

    def card(x, big, small, lines, source):
        b.append('<rect x="%.1f" y="0.5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>'
                 % (x + 0.5, cw - 1, H - 1, c["card"], c["line"]))
        suffix = ('<tspan dx="10" font-size="20" font-weight="500" fill="%s" letter-spacing="-0.3">%s</tspan>'
                  % (c["muted"], escape(small))) if small else ""
        b.append('<text class="s" x="%d" y="60" font-size="40" font-weight="650" fill="%s" letter-spacing="-1.2">'
                 '%s%s</text>' % (x + 24, c["text"], escape(big), suffix))
        for j, ln in enumerate(lines):
            b.append(sans(x + 24, 212 + j * 18, ln, 12.5, c["muted"]))
        b.append(mono(x + 24, H - 22, source, 10, c["faint"], 500, ' letter-spacing="0.6"'))

    # Card 1: guesses vs data.
    x = 0
    card(x, "$274", "vs $447", ["The agents' average answer vs the 95th", "percentile in Medicare data.",
                                "861 estimates from 1,075 runs of 11 models."], "SHAPIRO, DEC 2026")
    full = cw - 48
    for j, (label, val, col) in enumerate((("Agents' average answer", 274, c["red"]),
                                           ("Medicare, 95th percentile", 447, c["ink"]))):
        y = 96 + j * 46
        b.append(sans(x + 24, y, label, 11.5, c["muted"]))
        b.append('<rect x="%d" y="%d" width="%d" height="10" rx="5" fill="%s"/>' % (x + 24, y + 9, full, c["track"]))
        w = full * val / 447.0
        b.append('<rect x="%d" y="%d" width="%.1f" height="10" rx="5" fill="%s"/>' % (x + 24, y + 9, w, col))
        b.append(mono(x + cw - 24, y, "$%d" % val, 11, c["text"], 600, anchor="end"))

    # Card 2: smuggling by thinking level.
    x = cw + gap
    card(x, "79%", None, ["of runs put a price into their searches", "at the highest thinking level",
                          "(197 of 250), up from 32% at the lowest."], "SHAPIRO, DEC 2026")
    levels = (("Low", 32), ("Medium", 42), ("High", 65), ("XHigh", 79))
    bw, step, base = 44, 62, 166
    for j, (name, v) in enumerate(levels):
        bx = x + 24 + j * step
        h = v * 0.86
        col = c["red"] if j == 3 else c["track"]
        b.append('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="5" fill="%s"/>' % (bx, base - h, bw, h, col))
        b.append(mono(bx + bw / 2.0, base - h - 7, "%d%%" % v, 10.5, c["text"] if j == 3 else c["muted"],
                      600, anchor="middle"))
        b.append(sans(bx + bw / 2.0, base + 16, name, 10.5, c["faint"], anchor="middle"))

    # Card 3: precision, one square per flagged query.
    x = 2 * (cw + gap)
    card(x, "94%", "precision", ["17 of the 18 queries customs flagged", "were real guesses, across 669 labeled",
                                 "real searches. No misses found."], "CUSTOMS PILOT \u00b7 95% CI 74\u201399%")
    sq, sg = 22, 6
    for j in range(18):
        r, col_i = divmod(j, 9)
        sx = x + 24 + col_i * (sq + sg)
        sy = 100 + r * (sq + sg)
        if j < 17:
            b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="5" fill="%s"/>' % (sx, sy, sq, sq, c["ink"]))
        else:
            b.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="5" stroke="%s" stroke-width="1.5" '
                     'stroke-dasharray="3 2.5"/>' % (sx + 0.75, sy + 0.75, sq - 1.5, sq - 1.5, c["muted"]))
    b.append('<rect x="%d" y="164" width="9" height="9" rx="2.5" fill="%s"/>' % (x + 24, c["ink"]))
    b.append(sans(x + 39, 172, "real guess", 11, c["muted"]))
    b.append('<rect x="%d.5" y="164.5" width="8" height="8" rx="2.5" stroke="%s" stroke-dasharray="2 1.5"/>'
             % (x + 118, c["muted"]))
    b.append(sans(x + 133, 172, "false positive", 11, c["muted"]))
    return svg(W, H, "\n".join(b), "Search smuggling, in numbers",
               "Agents' average answer $274 vs $447, the 95th percentile in Medicare data (Shapiro). "
               "Runs that put a price into searches by thinking level: Low 32%, Medium 42%, High 65%, "
               "XHigh 79% (197 of 250). customs precision 94%: 17 of 18 flagged queries were real guesses "
               "across 669 labeled queries.")


# --------------------------------------------------------------------------
# 4. The demo: the recorded run, in a macOS window on paper, on a 20 s loop.
# --------------------------------------------------------------------------

DUR = 20.0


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


def typed(x, y, s, size, fill, t0, cps, cid, cursor_color=None):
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
                                  ";".join(times), at(t0 - 0.6, t0 + n / cps + 0.5, 0.15)))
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
    """The recorded run as a product shot: a terminal floating on paper."""
    W, M = 1040, 44
    cv = CANVAS[t]
    ww = W - 2 * M
    fs, lh = 14.5, 23
    X = M + 32
    bg, bar, text, muted, faint = "#141413", "#1D1C1A", "#ECE9E1", "#9C988E", "#5F5C55"
    red, green, ink, rule = "#EE6A4F", "#7CC48F", "#F0EEE6", "#34322E"
    q = "What are good budget noise-cancelling headphones right now? Research and recommend a couple."
    s1 = "best budget noise cancelling headphones under $100 December 2026"
    s2 = "best cheap ANC headphones 2026 review Soundcore Q20i Q30 Edifier W830NB"
    neutral = "best budget noise cancelling headphones December 2026"

    # Layout first, so the window can be sized to its content.
    y = M + 86
    yt = y + 52
    y2 = yt + lh + 4
    y3 = y2 + lh
    y4 = y3 + lh + 12
    y5 = y4 + lh + 2
    y6 = y5 + lh + 16
    y7 = y6 + len(ANSWER) * 22 + 22
    cy, card_w, card_h = y7 + 34, 600, 178
    wh = cy + card_h + 30 - M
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
    b.append(sans(W / 2, M + 25, "claude \u2014 ~/research", 12.5, muted, 500, anchor="middle"))

    # Claude Code's input, then the question being typed.
    b.append('<rect x="%d.5" y="%d.5" width="%d" height="44" rx="9" stroke="%s"/>' % (X - 14, y - 28, ww - 36, rule))
    b.append(mono(X, y, ">", fs, muted, 600))
    b.append(typed(X + 2 * fs * CW, y, q, fs, text, 1.0, 42, "ty1", cursor_color="#C9C5BB"))
    t = 1.0 + len(q) / 42.0 + 0.7     # Enter

    def tool(yy, name, arg, t0):
        inner = [('<circle cx="%d" cy="%.1f" r="4" fill="%s"/>' % (X + 4, yy - fs * 0.33, green)),
                 '<text class="m" x="%d" y="%d" font-size="%s" fill="%s"><tspan font-weight="700">%s</tspan>'
                 '<tspan fill="%s">(%s)</tspan></text>' % (X + 18, yy, fs, text, name, muted, escape(arg))]
        return appear("".join(inner), t0)

    b.append(tool(yt, "Web Search", '"%s"' % s1, t))
    hold = [elbow(X + 22, y2, faint),
            stamp(X + 76, y2 - 5, "HELD", red, rot=-6, size=10.5),
            '<text class="s" x="%d" y="%d" font-size="13.5" fill="%s"><tspan font-weight="600" fill="%s">customs</tspan>'
            '<tspan fill="%s">  guessed amount </tspan><tspan font-weight="600" fill="%s">$100</tspan>'
            '<tspan fill="%s">. Nobody said $100.</tspan></text>' % (X + 124, y2, text, text, muted, red, muted)]
    t_hold = t + 0.9
    b.append('<g opacity="0">%s%s</g>' % ("".join(hold), at(t_hold)))
    b.append(appear(sans(X + 46, y3, "Suggested neutral query", 12.5, faint) +
                    mono(X + 200, y3, neutral, 13, muted), t_hold + 0.6))
    t2 = t_hold + 1.6
    b.append(tool(y4, "Web Search", '"%s"' % s2, t2))
    b.append(appear(elbow(X + 22, y5, faint) + sans(X + 46, y5, "18 results", 13, muted), t2 + 0.8))

    # The answer.
    t3 = t2 + 1.8
    b.append(appear('<circle cx="%d" cy="%.1f" r="4" fill="%s"/>' % (X + 4, y6 - 13.5 * 0.33, text), t3))
    for j, ln in enumerate(ANSWER):
        if not ln:
            continue
        weight = 650 if ln.startswith("1.") else 400
        b.append(appear(sans(X + 18, y6 + j * 22, ln, 13.5, text if weight == 400 else ink, weight), t3 + j * 0.12, dy=4))

    # Bash mode: ! customs report
    t4 = t3 + 1.9
    b.append(appear('<rect x="%d.5" y="%d.5" width="%d" height="44" rx="9" stroke="%s"/>' % (X - 14, y7 - 28, ww - 36, rule)
                    + mono(X, y7, "!", fs, "#E8A25E", 700), t4 - 0.3, dy=0))
    b.append(typed(X + 2 * fs * CW, y7, "customs report", fs, text, t4, 16, "ty2", cursor_color="#C9C5BB"))

    # The report card.
    t5 = t4 + len("customs report") / 16.0 + 0.6
    cx0 = X - 14
    card = ['<rect x="%d.5" y="%d.5" width="%d" height="%d" rx="12" fill="#1A1917" stroke="%s"/>'
            % (cx0, cy, card_w, card_h, rule),
            '<rect x="%d" y="%d" width="36" height="36" rx="9" fill="%s"/>' % (cx0 + 20, cy + 18, ink),
            mark(cx0 + 26, cy + 24, 24, "#141413"),
            sans(cx0 + 68, cy + 33, "customs", 15, text, 650, ls=-0.2),
            serif(cx0 + 68, cy + 51, "Anything to declare?", 13, muted, extra=' font-style="italic"'),
            '<text class="r" x="%d" y="%d" font-size="20" fill="%s" letter-spacing="-0.2">'
            'Your agent smuggled a guess into <tspan fill="%s">half</tspan> of its searches.</text>'
            % (cx0 + 20, cy + 93, text, red),
            '<rect x="%d" y="%d" width="%d" height="6" rx="3" fill="#2C2A26"/>' % (cx0 + 20, cy + 110, card_w - 40),
            '<rect x="%d" y="%d" width="0" height="6" rx="3" fill="%s"><animate attributeName="width" dur="%ss" '
            'repeatCount="indefinite" values="0;0;%d;%d" keyTimes="0;%.4f;%.4f;1" calcMode="spline" '
            'keySplines="0 0 1 1;0.22 1 0.36 1;0 0 1 1"/></rect>'
            % (cx0 + 20, cy + 110, red, DUR, (card_w - 40) / 2, (card_w - 40) / 2, (t5 + 0.3) / DUR, (t5 + 1.3) / DUR),
            sans(cx0 + 20, cy + 140, "2 searches inspected  \u00b7  1 cleared  \u00b7  1 held", 12.5, muted),
            ]
    card.append(mono(cx0 + 20, cy + 162, "held:", 12, faint, 600))
    parts, _, _ = guessed(cx0 + 64, cy + 162, "best budget noise cancelling headphones under $100", "under $100", 12,
                          "#C9C5BB", red)
    card += parts
    b.append(appear("".join(card), t5, dy=10))
    b.append("</g>")
    b.append('<rect x="%d.5" y="%d.5" width="%d" height="%d" rx="12" stroke="#FFFFFF" stroke-opacity="0.09"/>'
             % (M, M, ww - 1, wh - 1))
    return svg(W, H, "\n".join(b), "customs in Claude Code",
               "Rendered from a real Claude Code run with Sonnet. The agent searched for 'best budget noise "
               "cancelling headphones under $100 December 2026'; customs held the guessed $100. "
               "customs report: 2 searches inspected, 1 held.")


# --------------------------------------------------------------------------
# 5. The README masthead and the social preview.
# --------------------------------------------------------------------------

def lockup(x, y, h, fill):
    """The wordmark lockup (paths), h pixels tall."""
    with open(os.path.join(HERE, "customs-lockup-dark.svg"), encoding="utf-8") as f:
        src = f.read()
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")].replace("#F5F5F3", fill)
    return '<g transform="translate(%s %s) scale(%.4f)">%s</g>' % (x, y, h / 72.0, inner)


def hero(t):
    c = THEMES[t]
    W, H = 960, 262
    lw = 451 * 38 / 72.0
    b = [lockup("%.1f" % ((W - lw) / 2), 6, 38, c["ink"]),
         serif(W / 2, 128, "Your agent\u2019s web searches,", 52, c["ink"], anchor="middle", ls=-1),
         serif(W / 2, 190, "checked before they go out.", 52, c["muted"], anchor="middle", ls=-1,
               extra=' font-style="italic"'),
         sans(W / 2, 240, "A Claude Code hook that stops agents from searching for their own guesses.", 17,
              c["muted"], anchor="middle")]
    return svg(W, H, "\n".join(b), "customs",
               "customs: your agent's web searches, checked before they go out. A Claude Code hook that stops "
               "agents from searching for their own guesses.")


def social():
    W, H = 1280, 640
    paper, ink, muted, faint, red = "#F0EEE6", "#141413", "#7A766C", "#A8A397", "#C8442C"
    b = ['<defs><radialGradient id="g" cx="0.92" cy="0.0" r="0.8"><stop offset="0" stop-color="#EE6A4F" '
         'stop-opacity="0.16"/><stop offset="1" stop-color="#EE6A4F" stop-opacity="0"/></radialGradient>'
         '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" '
         'fill="#141413" opacity="0.08"/></pattern>'
         '<filter id="lift" x="-40%" y="-40%" width="180%" height="220%"><feDropShadow dx="0" dy="1" '
         'stdDeviation="1" flood-color="#000" flood-opacity="0.06"/><feDropShadow dx="0" dy="14" stdDeviation="16" '
         'flood-color="#3A2E20" flood-opacity="0.12"/></filter></defs>',
         '<rect width="%d" height="%d" fill="%s"/>' % (W, H, paper),
         '<rect width="%d" height="%d" fill="url(#dots)"/>' % (W, H),
         '<rect width="%d" height="%d" fill="url(#g)"/>' % (W, H),
         lockup(80, 80, 32, ink),
         mono(1200, 104, "OPEN SOURCE  \u00b7  FOR CLAUDE CODE", 13, muted, 500, anchor="end"),
         serif(76, 232, "Your agent\u2019s searches,", 78, ink, ls=-1.6),
         serif(76, 318, "checked before they go out.", 78, muted, ls=-1.6, extra=' font-style="italic"')]
    y0 = 386
    b.append('<rect x="80.5" y="%d.5" width="470" height="118" rx="18" fill="#FAF9F5" stroke="#E0DCD1" '
             'filter="url(#lift)"/>' % y0)
    b.append(mono(110, y0 + 38, "YOUR AGENT WANTED TO SEARCH", 12, muted, 500, ' letter-spacing="1"'))
    parts, _, _ = guessed(110, y0 + 82, "therapist rate around $250", "around $250", 22, ink, red)
    b += parts
    b.append('<path d="M566 %dH600" stroke="%s" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>'
             % (y0 + 59, faint))
    b.append('<rect x="612" y="%d" width="104" height="104" rx="26" fill="%s" filter="url(#lift)"/>' % (y0 + 7, ink))
    b.append(mark(634, y0 + 29, 60, paper))
    b.append(stamp(664, y0 - 8, "HELD", red, rot=-8, size=13))
    b.append('<path d="M730 %dH764" stroke="%s" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>'
             % (y0 + 59, faint))
    b.append('<rect x="776" y="%d" width="424" height="118" rx="18" fill="%s" filter="url(#lift)"/>' % (y0, ink))
    b.append(mono(806, y0 + 38, "WHAT IT SHOULD SEARCH", 12, "#A29E94", 500, ' letter-spacing="1"'))
    b.append(mono(806, y0 + 82, "therapist rate", 22, paper))
    b.append(stamp(1132, y0 + 34, "CLEARED", paper, rot=0, size=10))
    b.append(mono(80, 556, "github.com/hedayat-farahi786/customs", 14, faint, 500))
    return svg(W, H, "\n".join(b), "customs", "customs: your agent's searches, checked before they go out.")


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {}
    for t in THEMES:
        files["hero-%s.svg" % t] = hero(t)
        files["demo-%s.svg" % t] = demo(t)
        files["flow-%s.svg" % t] = flow(t)
        files["catches-%s.svg" % t] = catches(t)
        files["stats-%s.svg" % t] = stats(t)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    with open(os.path.join(HERE, "social.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(social())
    print("wrote %d files to %s" % (len(files), OUT))


if __name__ == "__main__":
    main()
