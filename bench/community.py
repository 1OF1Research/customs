#!/usr/bin/env python3
"""Build the community leaderboard from "score" issues.

    GITHUB_TOKEN=... python3 bench/community.py --repo hedayat-farahi786/customs
    python3 bench/community.py --issues issues.json      # from a saved API response

Issue bodies are untrusted input: every field is parsed strictly, validated,
and HTML-escaped, and nothing from an issue is ever executed. Each GitHub user
counts once per model (their latest report). Closing an issue removes it.
Writes docs/community.json and docs/community.html.
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(HERE), "docs")
sys.path.insert(0, HERE)
from leaderboard import CSS, bar_svg, pct  # noqa: E402
from score import wilson  # noqa: E402

FIELDS = {
    "model": ("Model", re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@-]{0,79}$")),
    "searches": ("Searches checked", re.compile(r"^\d{1,7}$")),
    "smuggled_pct": ("Smuggled (%)", re.compile(r"^\d{1,3}(?:\.\d{1,2})?$")),
    "period_days": ("Period (days, 0 = all time)", re.compile(r"^\d{1,4}$")),
    "version": ("Customs version", re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}$")),
}


def parse_body(body):
    """Read the issue form's '### Label' sections. Returns a dict or None."""
    sections = {}
    for m in re.finditer(r"^###\s+(.+?)\s*\n+(.*?)(?=^###\s|\Z)", body or "", re.M | re.S):
        sections[m.group(1).strip()] = m.group(2).strip()
    out = {}
    for key, (label, rx) in FIELDS.items():
        v = sections.get(label, "").strip()
        if v in ("", "_No response_"):
            if key in ("model", "searches", "smuggled_pct"):
                return None
            continue
        if not rx.match(v):
            return None
        out[key] = v
    searches, rate = int(out["searches"]), float(out["smuggled_pct"])
    if searches < 10 or rate > 100:
        return None
    return {"model": out["model"], "searches": searches, "smuggled": int(round(rate * searches / 100.0)),
            "period_days": int(out.get("period_days", 0)), "version": out.get("version", "")}


def fetch_issues(repo, token):
    issues, page = [], 1
    while True:
        req = urllib.request.Request(
            "https://api.github.com/repos/%s/issues?labels=score&state=open&per_page=100&page=%d" % (repo, page),
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                     "User-Agent": "customs-community"})
        with urllib.request.urlopen(req, timeout=60) as r:
            batch = json.loads(r.read().decode("utf-8"))
        issues += [i for i in batch if "pull_request" not in i]
        if len(batch) < 100:
            return issues
        page += 1


def aggregate(issues):
    latest = {}
    for i in sorted(issues, key=lambda i: i.get("created_at", "")):
        if i.get("state", "open") != "open":
            continue
        rec = parse_body(i.get("body"))
        if not rec:
            continue
        user = (i.get("user") or {}).get("login", "?")
        latest[(user, rec["model"])] = rec
    per = {}
    for (user, model), rec in latest.items():
        p = per.setdefault(model, {"model": model, "reports": 0, "searches": 0, "smuggled": 0})
        p["reports"] += 1
        p["searches"] += rec["searches"]
        p["smuggled"] += rec["smuggled"]
    rows = []
    for p in per.values():
        p["rate"] = p["smuggled"] / p["searches"] if p["searches"] else 0.0
        p["ci95"] = list(wilson(p["smuggled"], p["searches"]))
        rows.append(p)
    return sorted(rows, key=lambda r: (-r["reports"], r["rate"]))


def page(rows):
    trs = []
    for r in sorted(rows, key=lambda r: r["rate"]):
        trs.append('<tr><td class="model">%s</td><td class="bar">%s</td><td class="num rate">%s</td>'
                   '<td class="num muted">%s–%s</td><td class="num">%d</td><td class="num">%d</td></tr>' % (
                       html.escape(r["model"]), bar_svg(r["rate"], *r["ci95"]), pct(r["rate"]),
                       pct(r["ci95"][0]), pct(r["ci95"][1]), r["searches"], r["reports"]))
    body = ("<table><thead><tr><th>Model</th><th>Searches with a guessed answer</th><th class=\"num\">Rate</th>"
            "<th class=\"num\">95%% CI</th><th class=\"num\">Searches</th><th class=\"num\">Reports</th></tr></thead>"
            "<tbody>%s</tbody></table>" % "\n".join(trs)) if rows else \
        '<p class="pilot">No scores yet. Be the first: run <code>customs report --share</code>.</p>'
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="brand/customs-icon.svg">
<title>customs community leaderboard</title><style>%s</style></head>
<body><div class="viz-root"><main>
<a class="brand" href="https://github.com/hedayat-farahi786/customs"><picture><source media="(prefers-color-scheme: dark)" srcset="brand/customs-lockup-dark.svg"><img src="brand/customs-lockup-light.svg" alt="customs" height="24"></picture></a>
<h1>Community leaderboard</h1>
<p class="lede">Share of web searches in which people's own AI agents smuggled a guessed answer, as measured by
Customs on their machines. Lower is better.</p>
<div class="pilot"><strong>Self-reported.</strong> Each row adds up the scores people chose to share with
<code>customs report --share</code>: only a model name, a search count and a percentage. The queries
themselves never leave their machines. Each person counts once per model. Numbers aren't verified, and tasks
differ from person to person. For a controlled comparison, see the <a href="index.html">Smuggle Index pilot</a>.</div>
%s
<footer>Updated %s · <a href="https://github.com/hedayat-farahi786/customs/issues?q=label%%3Ascore">all score
issues</a> · <a href="https://github.com/hedayat-farahi786/customs">Customs</a></footer>
</main></div></body></html>
""" % (CSS, body, time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--issues", help="JSON file with an issues API response")
    ap.add_argument("--out", default=DOCS)
    a = ap.parse_args()
    if a.issues:
        with open(a.issues, encoding="utf-8") as f:
            issues = json.load(f)
    elif a.repo:
        issues = fetch_issues(a.repo, os.environ["GITHUB_TOKEN"])
    else:
        sys.exit("Give --repo or --issues.")
    rows = aggregate(issues)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "community.json"), "w", encoding="utf-8") as f:
        json.dump({"models": rows}, f, indent=1)
        f.write("\n")
    with open(os.path.join(a.out, "community.html"), "w", encoding="utf-8") as f:
        f.write(page(rows))
    print("%d models from %d issues" % (len(rows), len(issues)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
