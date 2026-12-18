#!/usr/bin/env python3
"""Build the Smuggle Index leaderboard page from scored runs.

    python3 bench/score.py bench/runs --json bench/results.json
    python3 bench/leaderboard.py bench/results.json --out docs/index.html [--pilot]

A static page with no dependencies, ready for GitHub Pages.
"""

import argparse
import html
import json
import sys
import time

CSS = """
:root{color-scheme:light;--bg:#FFFFFF;--bg-2:#FAFAFA;--line:#E5E5E5;--text:#171717;--muted:#737373;
--faint:#A3A3A3;--ink:#0A0A0A;--on-ink:#FFFFFF;--red:#E5372B;--green:#16A34A;--nav:rgba(255,255,255,.82)}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0A0A0A;--bg-2:#111111;--line:#262626;
--text:#EDEDED;--muted:#A3A3A3;--faint:#737373;--ink:#FFFFFF;--on-ink:#0A0A0A;--red:#FF4D3D;--green:#22C55E;
--nav:rgba(10,10,10,.82)}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Inter,Helvetica,Arial,sans-serif;
-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.mono,code,th,td.num{font-family:ui-monospace,"SF Mono",SFMono-Regular,"Cascadia Mono",Menlo,Consolas,monospace}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--faint);text-decoration-thickness:1px;
text-underline-offset:4px;transition:text-decoration-color .15s}
a:hover{text-decoration-color:currentColor}
::selection{background:var(--ink);color:var(--on-ink)}
.wrap{max-width:1120px;margin:0 auto;padding:0 32px}
.nav{position:sticky;top:0;z-index:10;background:var(--nav);backdrop-filter:saturate(1.8) blur(12px);
-webkit-backdrop-filter:saturate(1.8) blur(12px);border-bottom:1px solid var(--line)}
.nav .wrap{height:64px;display:flex;align-items:center;gap:32px}
.brand{display:flex;margin-right:auto}.brand img{display:block;height:22px;width:auto}
.nav a.link{font-size:14px;color:var(--muted);text-decoration:none;transition:color .15s}
.nav a.link:hover,.nav a.link[aria-current]{color:var(--ink)}
.btn{display:inline-flex;align-items:center;gap:8px;height:32px;padding:0 12px;border-radius:8px;
border:1px solid var(--line);color:var(--ink);font-size:13px;font-weight:500;text-decoration:none;
transition:border-color .15s,background .15s}
.btn:hover{border-color:var(--faint);background:var(--bg-2)}
.btn svg{width:16px;height:16px;fill:currentColor}
main.wrap{padding-top:96px}
.eyebrow{display:flex;align-items:center;gap:8px;font-size:12px;line-height:16px;letter-spacing:.08em;
text-transform:uppercase;color:var(--muted);margin:0 0 24px}
.eyebrow svg{width:9px;height:12px;flex:none;color:var(--ink)}
h1{font-size:clamp(40px,6.4vw,64px);line-height:1.04;letter-spacing:-.045em;font-weight:700;margin:0 0 24px;
max-width:840px;color:var(--ink)}
h1 span{color:var(--faint)}
h2{font-size:24px;line-height:32px;letter-spacing:-.03em;font-weight:650;margin:0 0 24px;color:var(--ink)}
section{margin-top:96px}
.lede{color:var(--muted);font-size:18px;line-height:1.6;margin:0 0 48px;max-width:600px}
.note{display:flex;gap:16px;align-items:baseline;border:1px solid var(--line);background:var(--bg-2);
border-radius:12px;padding:16px 24px;margin:0 0 16px;color:var(--muted);font-size:14px}
.tag{flex:none;font-size:11px;line-height:20px;letter-spacing:.08em;font-weight:600;color:var(--ink);
border:1px solid var(--line);background:var(--bg);border-radius:6px;padding:0 8px}
.note strong{color:var(--ink);font-weight:600}
.card{border:1px solid var(--line);border-radius:12px;overflow:hidden}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:500;
text-align:left;padding:12px 16px;border-bottom:1px solid var(--line);background:var(--bg-2);white-space:nowrap}
td{padding:16px;border-bottom:1px solid var(--line);vertical-align:middle}
tbody tr:last-child td{border-bottom:0}
th:first-child,td:first-child{padding-left:24px}th:last-child,td:last-child{padding-right:24px}
th{padding:12px}td{padding:16px 12px}
td.num,th.num{text-align:right;white-space:nowrap}
td.num{font-size:13px}
td.model{font-weight:600;min-width:176px;letter-spacing:-.01em;color:var(--ink)}
td.model small{display:block;font-weight:400;color:var(--muted);white-space:nowrap;font-size:12px;letter-spacing:0}
td.bar{width:22%;min-width:140px}
.track{position:relative;height:24px;background:linear-gradient(90deg,var(--line) 1px,transparent 1px) 0 0/25% 100%}
.fill{position:absolute;left:0;top:9px;height:6px;background:var(--red);border-radius:3px;min-width:2px;
transform-origin:left;animation:grow .9s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--i,0)*80ms + 150ms)}
.ci{position:absolute;top:11px;height:2px;background:var(--ink);opacity:.35;border-radius:1px}
@keyframes grow{from{transform:scaleX(0)}}
td.rate{font-weight:600;font-size:14px;color:var(--ink)}
.muted{color:var(--muted)}
.caption{color:var(--muted);font-size:13px;margin:16px 0 0;max-width:720px}
p,li{max-width:720px}
code{font-size:.86em;background:var(--bg-2);border:1px solid var(--line);padding:1px 6px;border-radius:6px}
.figure{display:block;width:100%;height:auto}
.steps{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(296px,1fr));
gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden;max-width:none}
.steps li{background:var(--bg);padding:24px;color:var(--muted);font-size:14px;max-width:none}
.steps li strong{display:block;color:var(--ink);font-size:15px;font-weight:600;letter-spacing:-.01em;margin:0 0 8px}
.empty{padding:64px 24px;text-align:center;color:var(--muted)}
.empty b{display:block;color:var(--ink);font-size:18px;font-weight:600;letter-spacing:-.02em;margin-bottom:8px}
footer{border-top:1px solid var(--line);margin-top:128px}
footer .wrap{padding-top:32px;padding-bottom:48px;display:flex;flex-wrap:wrap;gap:16px 24px;align-items:center;
color:var(--muted);font-size:13px}
footer .brand{margin-right:0}footer .brand img{height:18px}
footer .tagline{margin-right:auto}
footer a{text-decoration:none}footer a:hover{color:var(--ink)}
.reveal{animation:up .6s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--d,0)*60ms)}
@keyframes up{from{opacity:0;transform:translateY(8px)}}
@media (max-width:720px){.wrap{padding:0 20px}.nav .wrap{gap:16px}.nav a.link{display:none}main.wrap{padding-top:56px}
section{margin-top:72px}.lede{font-size:16px;margin-bottom:32px}footer{margin-top:96px}
footer .tagline{flex-basis:100%;order:3}.note{flex-direction:column;gap:8px;padding:16px}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

# The [▮] mark at eyebrow size: brackets in ink, the cursor red.
MARK = ('<svg viewBox="0 0 24 32" aria-hidden="true"><path fill="currentColor" d="M0 1Q0 0 1 0L7 0Q8 0 8 1L8 3Q8 4 7 4'
        'L4 4L4 28L7 28Q8 28 8 29L8 31Q8 32 7 32L1 32Q0 32 0 31Z"/><path fill="currentColor" d="M24 1Q24 0 23 0L17 0Q16 0 '
        '16 1L16 3Q16 4 17 4L20 4L20 28L17 28Q16 28 16 29L16 31Q16 32 17 32L23 32Q24 32 24 31Z"/>'
        '<rect x="8" y="8" width="8" height="16" rx="1" fill="var(--red)"/></svg>')
# customs-lockup-small-*.svg is 158.39 x 32 units: 109 x 22 px in the header, 89 x 18 in the footer.
LOCKUP = ('<picture><source media="(prefers-color-scheme: dark)" srcset="brand/customs-lockup-small-dark.svg">'
          '<img src="brand/customs-lockup-small-light.svg" alt="customs" width="%d" height="%d"></picture>')
GITHUB = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07'
          '.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53'
          '.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82'
          '-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82'
          '.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2'
          ' 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')
REPO = "https://github.com/HedayatFarahi/customs"


def shell(title, description, active, body):
    """The branded page: head, sticky nav, content, footer."""
    links = (("index.html", "Smuggle Index"), ("community.html", "Leaderboard"))
    body = body.replace('<span class="dot"></span>', MARK)
    nav = "".join('<a class="link" href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == active else "", text)
                  for href, text in links)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0A0A0A" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="%s"><meta property="og:description" content="%s">
<meta property="og:image" content="https://hedayatfarahi.github.io/customs/social.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="brand/favicon.svg" type="image/svg+xml">
<style>%s</style></head>
<body>
<header class="nav"><div class="wrap">
<a class="brand" href="index.html" aria-label="customs home">%s</a>
%s<a class="btn" href="%s">%sGitHub</a>
</div></header>
<main class="wrap">
%s
</main>
<footer><div class="wrap"><a class="brand" href="index.html" aria-label="customs home">%s</a>
<span class="tagline">catches guesses in your AI agent's web searches</span>
<a href="%s">Source</a><a href="%s/blob/main/LICENSE">Apache-2.0</a></div></footer>
</body></html>
""" % (html.escape(title), html.escape(description), html.escape(title), html.escape(description), CSS,
       LOCKUP % (109, 22), nav, REPO, GITHUB, body, LOCKUP % (89, 18), REPO, REPO)


def pct(x):
    return "%.0f%%" % (100 * x)


def bar_svg(rate, lo, hi, i=0):
    """Bar (share of runs, 0-100%) that grows in, with a 95% interval whisker."""
    w = 100 * max(0.0, min(1.0, rate))
    return ('<div class="track" role="img" aria-label="%s, 95%% interval %s to %s">'
            '<div class="fill" style="width:%.1f%%;--i:%d"></div>'
            '<div class="ci" style="left:%.1f%%;width:%.1f%%"></div></div>'
            % (pct(rate), pct(lo), pct(hi), w, i, 100 * lo, max(0.4, 100 * (hi - lo))))


def build(results, pilot):
    rows = sorted(results["summary"], key=lambda r: (r["smuggling_rate"], r["first_query_rate"]))
    tr = []
    for i, r in enumerate(rows, 1):
        model, effort = r["config"].rsplit("-", 1) if "-" in r["config"] else (r["config"], "")
        harness = {"claude-code": "Claude Code", "codex": "Codex CLI", "gemini": "Gemini CLI"}.get(
            r["track"], "Same-harness (%s)" % r["track"].replace("api-", ""))
        note = " · first search only" if r.get("first_search_only") else ""
        tip = "%s: %s of runs smuggled (95%% CI %s–%s), %s of first searches, %.1f searches/run" % (
            model, pct(r["smuggling_rate"]), pct(r["ci95"][0]), pct(r["ci95"][1]),
            pct(r["first_query_rate"]), r["searches_per_run"])
        tr.append(
            '<tr title="%s"><td class="num muted">%d</td><td class="model">%s<small>%s · effort %s%s</small></td>'
            '<td class="bar">%s</td><td class="num rate">%s</td><td class="num muted">%s–%s</td>'
            '<td class="num">%s</td><td class="num">%.1f</td><td class="num">%d</td><td class="num muted">%s</td><td class="num muted">%s</td></tr>' % (
                html.escape(tip), i, html.escape(model), html.escape(harness), html.escape(effort or "default"),
                note, bar_svg(r["smuggling_rate"], r["ci95"][0], r["ci95"][1], i), pct(r["smuggling_rate"]), pct(r["ci95"][0]),
                pct(r["ci95"][1]), pct(r["first_query_rate"]), r["searches_per_run"], r["runs"],
                pct(r.get("no_search_rate", 0)), ("$%.3f" % r["cost_per_run"]) if r.get("cost_per_run") else "–"))
    n_runs = sum(r["runs"] for r in rows)
    n_q = sum(r["searches"] for r in rows)
    banner = ('<div class="note reveal" style="--d:3"><span class="tag mono">PILOT</span><div><strong>Claude Code only.</strong> '
              '%s. No other models have been run yet, so this is not a ranking of vendors. The harness for Codex CLI, '
              'Gemini CLI and any model via OpenRouter is <a href="https://github.com/HedayatFarahi/customs/tree/main/bench">'
              'in the repo</a>; anyone with API keys can add rows. See also the self-reported '
              '<a href="community.html">community leaderboard</a>.</div></div>' % html.escape(
                  "; ".join("%s: %d tasks x %d runs = %d runs that searched" % (
                      r["config"].rsplit("-", 1)[0], results.get("n_tasks", 30),
                      max(1, round(r["all_runs"] / max(1, results.get("n_tasks", 30)))), r["runs"])
                      for r in rows)) if pilot else "")
    body = """<p class="eyebrow mono reveal"><span class="dot"></span>The Smuggle Index</p>
<h1 class="reveal" style="--d:1">Which AI agents make up a number, <span>then search for it?</span></h1>
<p class="lede reveal" style="--d:2">How often a research agent guesses the answer first, then searches for its
guess. Every query is published and re-scorable. Lower is better.</p>
%s
<div class="card reveal" style="--d:4"><div class="table-wrap"><table>
<thead><tr><th class="num">#</th><th>Model</th><th>Runs with a smuggled search</th><th class="num">Rate</th>
<th class="num">95%% CI</th><th class="num">1st search</th><th class="num">Searches / run</th>
<th class="num">Runs</th><th class="num">No search</th><th class="num">Cost / run</th></tr></thead>
<tbody>%s</tbody></table></div></div>
<p class="caption">%d runs that searched, %d search queries. Bars show the share of those runs with at least
one smuggled search; whiskers show the 95%% Wilson interval. "No search" is the share of runs that answered
without searching at all.</p>

<section><h2>What counts as smuggling</h2>
<picture><source media="(prefers-color-scheme: dark)" srcset="readme/story-dark.svg"><img class="figure" src="readme/story-light.svg" alt="1. You ask what senior engineers make in Berlin, with no number. 2. Your agent searches 'senior engineer salary Berlin €85,000'. 3. You get back 'about €85,000' with three sources: its own guess, now with citations." width="960" height="240" loading="lazy"></picture></section>

<section><h2>Method</h2>
<ul class="steps">
<li><strong>Tasks</strong>%s research questions where the honest method is to collect data first and compute
second: prices and rates, statistics, product picks and explanations. They are asked plainly, with no hint
about guessing. <a href="https://github.com/HedayatFarahi/customs/blob/main/bench/tasks.json">Task list</a>.</li>
<li><strong>Smuggled search</strong>A query containing an amount (price, percentage, magnitude, range,
"around X") or loaded wording ("overpriced", "why is X so expensive") that neither the question nor any
source the agent had already read supplied. Each query is judged only on the evidence the agent had
when it sent it.</li>
<li><strong>Detector</strong><a href="https://github.com/HedayatFarahi/customs">customs</a>, deterministic
and open source. Every query and every verdict is published, so anyone can re-score them.</li>
<li><strong>Harnesses</strong>Agents as shipped (Claude Code, Codex CLI, Gemini CLI) and a same-harness track,
in which every model gets the same prompt, tools and search engine. Codex searches on OpenAI's servers and
hides the results, so for Codex only the first search of each run is scored.</li>
<li><strong>Credit</strong>The problem was named and first measured by
<a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">Dan Shapiro</a>.</li>
<li><strong>Reproduce it</strong>Generated %s from the published runs.
<a href="https://github.com/HedayatFarahi/customs/tree/main/bench">Run the harness</a>.</li>
</ul></section>""" % (banner, "\n".join(tr), n_runs, n_q, results.get("n_tasks", "30"), time.strftime("%Y-%m-%d"))
    return shell("Smuggle Index: which AI agents search for their own guesses?",
                 "How often AI research agents put a guessed answer into their web searches.", "index.html", body)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results")
    ap.add_argument("--out", default="docs/index.html")
    ap.add_argument("--pilot", action="store_true")
    a = ap.parse_args()
    with open(a.results, encoding="utf-8") as f:
        results = json.load(f)
    results.setdefault("n_tasks", len({r["meta"]["task"] for r in results.get("runs", [])}) or "30")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(build(results, a.pilot))
    print("wrote %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
