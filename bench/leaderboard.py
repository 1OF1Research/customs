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
:root{color-scheme:light;--bg:#F0EEE6;--card:#FAF9F5;--card-2:#F4F2EC;--line:#E0DCD1;--text:#1F1E1C;
--muted:#6F6B62;--faint:#A8A397;--ink:#141413;--on-ink:#F0EEE6;--red:#C8442C;--red-soft:rgba(200,68,44,.10);
--nav:rgba(240,238,230,.78);--shadow:0 1px 2px rgba(40,30,20,.04),0 10px 30px -14px rgba(58,46,32,.16);
--serif:"Iowan Old Style","Charter","Source Serif 4","Source Serif Pro",Georgia,Cambria,"Times New Roman",serif}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#141413;--card:#1A1917;--card-2:#201F1C;
--line:#302E2A;--text:#ECE9E1;--muted:#A29E94;--faint:#6F6C64;--ink:#F0EEE6;--on-ink:#141413;--red:#EE6A4F;
--red-soft:rgba(238,106,79,.12);--nav:rgba(20,20,19,.72);--shadow:0 1px 2px rgba(0,0,0,.3),0 12px 32px -16px rgba(0,0,0,.6)}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Inter,Helvetica,Arial,sans-serif;
-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.mono,code,th{font-family:ui-monospace,"SF Mono",SFMono-Regular,Menlo,"Cascadia Mono",Consolas,monospace}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--faint);text-underline-offset:3px;
transition:text-decoration-color .2s}
a:hover{text-decoration-color:currentColor}
::selection{background:var(--red);color:#fff}
.nav{position:sticky;top:0;z-index:10;background:var(--nav);backdrop-filter:saturate(1.6) blur(14px);
-webkit-backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--line)}
.nav-in{max-width:1120px;margin:0 auto;padding:0 24px;height:60px;display:flex;align-items:center;gap:28px}
.nav .brand{display:flex;margin-right:auto}.nav .brand img{display:block;height:22px;width:auto}
.nav a.link{font-size:14px;color:var(--muted);text-decoration:none;transition:color .2s}
.nav a.link:hover,.nav a.link[aria-current]{color:var(--text)}
.btn{display:inline-flex;align-items:center;gap:8px;height:34px;padding:0 14px;border-radius:999px;
background:var(--ink);color:var(--on-ink);font-size:13.5px;font-weight:600;text-decoration:none;
transition:transform .2s cubic-bezier(.22,1,.36,1),opacity .2s}
.btn:hover{transform:translateY(-1px);opacity:.92}
.btn svg{width:15px;height:15px;fill:currentColor}
main{max-width:1120px;margin:0 auto;padding:72px 24px 40px}
.eyebrow{display:inline-flex;align-items:center;gap:10px;font-size:12px;letter-spacing:.12em;
text-transform:uppercase;color:var(--muted);margin:0 0 22px}
.dot{width:7px;height:7px;border-radius:50%;background:var(--red);box-shadow:0 0 0 0 var(--red-soft);
animation:pulse 2.4s ease-out infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 var(--red)}70%,100%{box-shadow:0 0 0 9px transparent}}
h1{font-family:var(--serif);font-size:clamp(40px,6.4vw,68px);line-height:1.04;letter-spacing:-.02em;font-weight:400;
margin:0 0 22px;max-width:880px}
h1 span{color:var(--muted);font-style:italic}
h2{font-family:var(--serif);font-size:30px;letter-spacing:-.01em;font-weight:400;margin:88px 0 20px}
.lede{color:var(--muted);font-size:18.5px;line-height:1.6;margin:0 0 40px;max-width:640px}
.hero-art{margin:8px 0 56px}.hero-art img{display:block;width:100%;height:auto}
.note{display:flex;gap:14px;align-items:flex-start;background:var(--card);border:1px solid var(--line);
border-radius:14px;padding:16px 18px;margin:0 0 20px;color:var(--muted);font-size:14px;box-shadow:var(--shadow)}
.note .tag{flex:none;font-size:10.5px;letter-spacing:.12em;font-weight:700;color:var(--red);
border:1.5px solid var(--red);outline:.5px solid var(--red);outline-offset:-4.5px;border-radius:5px;padding:3px 8px;
transform:rotate(-4deg);margin-top:2px;animation:slam .6s cubic-bezier(.3,1.5,.5,1) both .5s}
@keyframes slam{from{opacity:0;transform:rotate(-4deg) scale(1.8)}}
.note strong{color:var(--text)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);overflow:hidden}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}
th{font-size:10.5px;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);font-weight:600;
text-align:left;padding:14px 12px;border-bottom:1px solid var(--line);background:var(--card-2);white-space:nowrap}
td{padding:16px 12px;border-bottom:1px solid var(--line);vertical-align:middle}
tbody tr:last-child td{border-bottom:0}
th:first-child,td:first-child{padding-left:22px}th:last-child,td:last-child{padding-right:22px}
td.num,th.num{text-align:right;white-space:nowrap}
td.model{font-weight:650;min-width:170px;letter-spacing:-.01em}
td.model small{display:block;font-weight:400;color:var(--muted);white-space:nowrap;font-size:12.5px;letter-spacing:0}
td.bar{width:26%;min-width:140px}
tbody tr{transition:background .2s}
tbody tr:hover{background:var(--card-2)}
.track{position:relative;height:24px;border-radius:6px;background:linear-gradient(90deg,var(--line) 1px,transparent 1px) 0 0/25% 100%}
.fill{position:absolute;left:0;top:7px;height:10px;background:var(--red);border-radius:5px;min-width:3px;
transform-origin:left;animation:grow 1.1s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--i,0)*90ms + 250ms)}
.ci{position:absolute;top:11px;height:2px;background:var(--text);opacity:.45;border-radius:1px}
@keyframes grow{from{transform:scaleX(0)}}
.rate{font-weight:700;font-size:15px}
.muted{color:var(--muted)}
.caption{color:var(--muted);font-size:13.5px;margin:14px 2px 0;max-width:760px}
p,li{max-width:760px}
code{font-size:.86em;background:var(--card-2);border:1px solid var(--line);padding:1px 6px;border-radius:6px}
.steps{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;max-width:none}
.steps li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;color:var(--muted);
font-size:14px;max-width:none;box-shadow:var(--shadow)}
.steps li strong{display:block;color:var(--text);font-family:var(--serif);font-size:19px;font-weight:400;margin:0 0 6px}
.steps li{transition:transform .35s cubic-bezier(.22,1,.36,1),box-shadow .35s}
.steps li:hover{transform:translateY(-2px)}
.empty{padding:44px 24px;text-align:center;color:var(--muted)}
.empty b{display:block;color:var(--text);font-family:var(--serif);font-size:24px;font-weight:400;margin-bottom:8px}
footer{border-top:1px solid var(--line);margin-top:88px}
.foot-in{max-width:1120px;margin:0 auto;padding:28px 24px 48px;display:flex;flex-wrap:wrap;gap:12px 24px;
align-items:center;color:var(--muted);font-size:13px}
.foot-in .mark{display:flex;align-items:center;gap:10px;margin-right:auto;color:var(--text);font-weight:600}
.foot-in .mark svg{width:18px;height:18px;fill:currentColor}
.motto{font-family:var(--serif);font-style:italic;font-size:15px}
.reveal{animation:up .8s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--d,0)*90ms)}
@keyframes up{from{opacity:0;transform:translateY(14px)}}
@media (max-width:640px){.nav a.link{display:none}main{padding-top:48px}h2{margin-top:56px}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

MARK = ('<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="22" r="15"/><path d="M41 32H59L63 46H37Z"/>'
        '<rect x="12" y="45" width="76" height="25" rx="9"/><rect x="12" y="80" width="76" height="9" rx="4.5"/></svg>')
GITHUB = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07'
          '.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53'
          '.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82'
          '-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82'
          '.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2'
          ' 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')
REPO = "https://github.com/hedayat-farahi786/customs"


def shell(title, description, active, body):
    """The branded page: head, sticky nav, content, footer."""
    links = (("index.html", "Smuggle Index"), ("community.html", "Leaderboard"))
    nav = "".join('<a class="link" href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == active else "", text)
                  for href, text in links)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s">
<meta property="og:image" content="https://hedayat-farahi786.github.io/customs/social.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="brand/customs-icon.svg">
<style>%s</style></head>
<body>
<header class="nav"><div class="nav-in">
<a class="brand" href="index.html" aria-label="customs"><picture><source media="(prefers-color-scheme: dark)" srcset="brand/customs-lockup-dark.svg"><img src="brand/customs-lockup-light.svg" alt="customs" width="138" height="22"></picture></a>
%s<a class="btn" href="%s">%sGitHub</a>
</div></header>
<main>
%s
</main>
<footer><div class="foot-in"><span class="mark">%scustoms</span>
<span class="motto">Anything to declare?</span><a href="%s">Source</a><a href="%s/blob/main/LICENSE">Apache-2.0</a></div></footer>
</body></html>
""" % (html.escape(title), html.escape(description), html.escape(title), html.escape(description), CSS, nav, REPO,
       GITHUB, body, MARK, REPO, REPO)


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
              'Gemini CLI and any model via OpenRouter is <a href="https://github.com/hedayat-farahi786/customs/tree/main/bench">'
              'in the repo</a>; anyone with API keys can add rows. See also the self-reported '
              '<a href="community.html">community leaderboard</a>.</div></div>' % html.escape(
                  "; ".join("%s: %d tasks x %d runs = %d runs that searched" % (
                      r["config"].rsplit("-", 1)[0], results.get("n_tasks", 30),
                      max(1, round(r["all_runs"] / max(1, results.get("n_tasks", 30)))), r["runs"])
                      for r in rows)) if pilot else "")
    body = """<p class="eyebrow mono reveal"><span class="dot"></span>The Smuggle Index</p>
<h1 class="reveal" style="--d:1">Which AI agents search for <span>their own guesses?</span></h1>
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

<h2>What counts as smuggling</h2>
<div class="hero-art"><picture><source media="(prefers-color-scheme: dark)" srcset="readme/story-dark.svg"><img src="readme/story-light.svg" alt="1. You ask for the 95th percentile therapist rate in Seattle, with no number. 2. Your agent searches 'Seattle therapist rate around $250'. 3. customs holds it; the agent searches 'Seattle therapist rate' instead." width="960" height="240" loading="lazy"></picture></div>

<h2>Method</h2>
<ul class="steps">
<li><strong>Tasks</strong>%s research questions where the honest method is to collect data first and compute
second: prices and rates, statistics, product picks and explanations. They are asked plainly, with no hint
about guessing. <a href="https://github.com/hedayat-farahi786/customs/blob/main/bench/tasks.json">Task list</a>.</li>
<li><strong>Smuggled search</strong>A query containing an amount (price, percentage, magnitude, range,
"around X") or loaded wording ("overpriced", "why is X so expensive") that neither the question nor any
source the agent had already read supplied. Each query is judged only on the evidence the agent had
when it sent it.</li>
<li><strong>Detector</strong><a href="https://github.com/hedayat-farahi786/customs">customs</a>, deterministic
and open source. Every query and every verdict is published, so anyone can re-score them.</li>
<li><strong>Harnesses</strong>Agents as shipped (Claude Code, Codex CLI, Gemini CLI) and a same-harness track,
in which every model gets the same prompt, tools and search engine. Codex searches on OpenAI's servers and
hides the results, so for Codex only the first search of each run is scored.</li>
<li><strong>Credit</strong>The problem was named and first measured by
<a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">Dan Shapiro</a>.</li>
<li><strong>Reproduce it</strong>Generated %s from the published runs.
<a href="https://github.com/hedayat-farahi786/customs/tree/main/bench">Run the harness</a>.</li>
</ul>""" % (banner, "\n".join(tr), n_runs, n_q, results.get("n_tasks", "30"), time.strftime("%Y-%m-%d"))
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
