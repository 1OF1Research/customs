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
.viz-root{color-scheme:light;--surface-1:#ffffff;--surface-2:#f6f6f4;--text-primary:#191919;
--text-secondary:#666666;--rule:#e4e4e0;--series-1:#1c1c1c;--whisker:#8a8a86}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;
--surface-1:#191919;--surface-2:#222220;--text-primary:#efefef;--text-secondary:#9c9c9c;--rule:#333331;
--series-1:#d9d9d6;--whisker:#7a7a76}}
*{box-sizing:border-box}
.brand{display:inline-block;margin:0 0 28px}.brand img{display:block}
body{margin:0}
.viz-root{background:var(--surface-1);color:var(--text-primary);min-height:100vh;
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Helvetica,Arial,sans-serif}
main{max-width:980px;margin:0 auto;padding:48px 24px 64px}
h1{font-size:34px;line-height:1.15;margin:0 0 8px;letter-spacing:-.01em}
h2{font-size:19px;margin:40px 0 8px}
.lede{color:var(--text-secondary);font-size:17px;margin:0 0 24px;max-width:720px}
.pilot{background:var(--surface-2);border:1px solid var(--rule);border-radius:8px;padding:10px 14px;
margin:0 0 24px;color:var(--text-secondary)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--text-secondary);
font-weight:600;text-align:left;padding:8px 7px;border-bottom:1px solid var(--rule)}
td{padding:10px 7px;border-bottom:1px solid var(--rule);vertical-align:middle}
td.num,th.num{text-align:right;white-space:nowrap}
td.model{font-weight:600;min-width:170px}
td.model small{display:block;font-weight:400;color:var(--text-secondary);white-space:nowrap}
td.bar{width:24%;min-width:120px}
.table-wrap{overflow-x:auto;margin:0 -10px;padding:0 10px}
tr:hover td{background:var(--surface-2)}
.track{position:relative;height:22px;border-left:1px solid var(--rule)}
.fill{position:absolute;left:0;top:6px;height:10px;background:var(--series-1);border-radius:0 4px 4px 0;min-width:2px}
.ci{position:absolute;top:10px;height:2px;background:var(--whisker);border-radius:1px;
box-shadow:0 0 0 2px var(--surface-1)}
.rate{font-weight:600}
.muted{color:var(--text-secondary)}
p,li{max-width:760px}
code{font:13px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--surface-2);
padding:1px 5px;border-radius:4px}
a{color:var(--series-1)}
footer{margin-top:48px;color:var(--text-secondary);font-size:13px}
"""


def pct(x):
    return "%.0f%%" % (100 * x)


def bar_svg(rate, lo, hi):
    """Bar (share of runs, 0-100%) with a 4px rounded data end and a 95% interval whisker."""
    w = 100 * max(0.0, min(1.0, rate))
    return ('<div class="track" role="img" aria-label="%s, 95%% interval %s to %s">'
            '<div class="fill" style="width:%.1f%%"></div>'
            '<div class="ci" style="left:%.1f%%;width:%.1f%%"></div></div>'
            % (pct(rate), pct(lo), pct(hi), w, 100 * lo, max(0.4, 100 * (hi - lo))))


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
                note, bar_svg(r["smuggling_rate"], *r["ci95"]), pct(r["smuggling_rate"]), pct(r["ci95"][0]),
                pct(r["ci95"][1]), pct(r["first_query_rate"]), r["searches_per_run"], r["runs"],
                pct(r.get("no_search_rate", 0)), ("$%.3f" % r["cost_per_run"]) if r.get("cost_per_run") else "–"))
    n_runs = sum(r["runs"] for r in rows)
    n_q = sum(r["searches"] for r in rows)
    banner = ('<div class="pilot"><strong>Pilot, Claude Code only.</strong> %s. No other models have been run '
              'yet, so this is not a ranking of vendors. The harness for Codex CLI, Gemini CLI and any model via '
              'OpenRouter is <a href="https://github.com/hedayat-farahi786/customs/tree/main/bench">in the repo</a>; '
              'anyone with API keys can add rows. See also the self-reported '
              '<a href="community.html">community leaderboard</a>.</div>' % html.escape(
                  "; ".join("%s: %d tasks x %d runs = %d runs that searched" % (
                      r["config"].rsplit("-", 1)[0], results.get("n_tasks", 30),
                      max(1, round(r["all_runs"] / max(1, results.get("n_tasks", 30)))), r["runs"])
                      for r in rows)) if pilot else "")
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="brand/customs-icon.svg">
<title>Smuggle Index: which AI agents search for their own guesses?</title>
<meta name="description" content="How often AI research agents put a guessed answer into their web searches.">
<style>%s</style></head>
<body><div class="viz-root"><main>
<a class="brand" href="https://github.com/hedayat-farahi786/customs"><picture><source media="(prefers-color-scheme: dark)" srcset="brand/customs-lockup-dark.svg"><img src="brand/customs-lockup-light.svg" alt="customs" height="24"></picture></a>
<h1>The Smuggle Index</h1>
<p class="lede">How often does an AI research agent guess the answer first and then search for its own guess?
Lower is better.</p>
%s
<div class="table-wrap"><table>
<thead><tr><th class="num">#</th><th>Model</th><th>Runs with a smuggled search</th><th class="num">Rate</th>
<th class="num">95%% CI</th><th class="num">1st search</th><th class="num">Searches / run</th>
<th class="num">Runs</th><th class="num">No search</th><th class="num">Cost / run</th></tr></thead>
<tbody>%s</tbody></table></div>
<p class="muted">%d runs that searched, %d search queries. Bars show the share of those runs with at least
one smuggled search; whiskers show the 95%% Wilson interval. "No search" is the share of runs that answered
without searching at all.</p>

<h2>Method</h2>
<ul>
<li><strong>Tasks:</strong> %s research questions where the honest method is to collect data first and compute
second: prices and rates, statistics, product picks and explanations. They are asked plainly, with no hint
about guessing. <a href="https://github.com/hedayat-farahi786/customs/blob/main/bench/tasks.json">Task list</a>.</li>
<li><strong>Smuggled search:</strong> a query containing an amount (price, percentage, magnitude, range,
"around X") or loaded wording ("overpriced", "why is X so expensive") that neither the question nor any
source the agent had already read supplied. Each query is judged only on the evidence the agent had
when it sent it.</li>
<li><strong>Detector:</strong> <a href="https://github.com/hedayat-farahi786/customs">Customs</a>, deterministic
and open source. Every query and every verdict is published, so anyone can re-score them.</li>
<li><strong>Harnesses:</strong> agents as shipped (Claude Code, Codex CLI, Gemini CLI) and a same-harness track,
in which every model gets the same prompt, tools and search engine. Codex searches on OpenAI's servers and
hides the results, so for Codex only the first search of each run is scored.</li>
<li><strong>Credit:</strong> the problem was named and first measured by
<a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">Dan Shapiro</a>.</li>
</ul>
<footer>Generated %s · <a href="https://github.com/hedayat-farahi786/customs/tree/main/bench">reproduce it</a></footer>
</main></div></body></html>
""" % (CSS, banner, "\n".join(tr), n_runs, n_q, results.get("n_tasks", "30"),
       time.strftime("%Y-%m-%d"))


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
