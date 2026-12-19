#!/usr/bin/env python3
"""Build the community leaderboard from "score" issues.

    GITHUB_TOKEN=... python3 bench/community.py --repo HedayatFarahi/customs
    python3 bench/community.py --issues issues.json      # from a saved API response

Issue bodies are untrusted input: every field is parsed strictly, validated,
and HTML-escaped, and nothing from an issue is ever executed. Each GitHub user
counts once per model (their latest report), and a report counts for at most
MAX_SEARCHES searches, so no one report can outweigh everyone else's. Only issues
a maintainer has labeled "score" count: the issue form labels new ones
"score-pending". The approval is for the text the maintainer saw: an issue edited
after it was labeled "score" stops counting until a maintainer adds the label
again. Closing an issue removes it.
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
from leaderboard import CROSS, GITHUB, REPO, TICK, axis_head, axis_max, bar_svg, pct, shell  # noqa: E402
from score import wilson  # noqa: E402

LOCK = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" '
        'stroke-width="1.5"><rect x="3" y="7" width="10" height="7" rx="1.5"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2"/></svg>')

MAX_SEARCHES = 2000  # per report: anyone can type 9,999,999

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


QUERY = """query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    issues(labels: ["score"], states: OPEN, first: 100, after: $after, orderBy: {field: CREATED_AT, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number createdAt body lastEditedAt
        author { login }
        labels(first: 20) { nodes { name } }
        timelineItems(itemTypes: [LABELED_EVENT], last: 50) { nodes { ... on LabeledEvent { createdAt label { name } } } }
      }
    }
  }
}"""


def from_graphql(node):
    """One GraphQL issue in the REST shape aggregate() reads, plus when it was approved
    (the latest time it was labeled "score") and when its text was last edited."""
    approvals = [e.get("createdAt") or "" for e in ((node.get("timelineItems") or {}).get("nodes") or [])
                 if ((e or {}).get("label") or {}).get("name") == "score"]
    return {"number": node.get("number"), "state": "open", "created_at": node.get("createdAt") or "",
            "body": node.get("body") or "", "user": {"login": (node.get("author") or {}).get("login", "?")},
            "labels": [{"name": (lb or {}).get("name")} for lb in ((node.get("labels") or {}).get("nodes") or [])],
            "approved_at": max(approvals) if approvals else None, "last_edited_at": node.get("lastEditedAt")}


def fetch_issues(repo, token):
    owner, name = repo.split("/", 1)
    issues, after = [], None
    while True:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"owner": owner, "name": name, "after": after}}).encode("utf-8"),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                     "User-Agent": "customs-community"})
        with urllib.request.urlopen(req, timeout=60) as r:
            reply = json.loads(r.read().decode("utf-8"))
        if reply.get("errors"):
            sys.exit("GitHub API: %s" % "; ".join(str((e or {}).get("message")) for e in reply["errors"]))
        found = reply["data"]["repository"]["issues"]
        issues += [from_graphql(n) for n in found["nodes"] or [] if n]
        if not found["pageInfo"]["hasNextPage"]:
            return issues
        after = found["pageInfo"]["endCursor"]


def approved_as_is(issue):
    """Is the text the one a maintainer approved? An edit after the latest "score" label
    could put in any numbers. (A saved REST file has no edit times: it counts as it is.)"""
    if "last_edited_at" not in issue:
        return True
    edited, approved = issue.get("last_edited_at"), issue.get("approved_at")
    return not edited or bool(approved and edited <= approved)


def aggregate(issues):
    latest = {}
    for i in sorted(issues, key=lambda i: i.get("created_at", "")):
        if i.get("state", "open") != "open":
            continue
        if "labels" in i and "score" not in [(lb or {}).get("name") for lb in i["labels"] or []]:
            continue  # not approved yet (a saved --issues file can hold every issue)
        if not approved_as_is(i):
            continue  # edited after it was approved
        rec = parse_body(i.get("body"))
        if not rec:
            continue
        user = (i.get("user") or {}).get("login", "?")
        latest[(user, rec["model"])] = rec
    per = {}
    for (user, model), rec in latest.items():
        p = per.setdefault(model, {"model": model, "reports": 0, "searches": 0, "smuggled": 0})
        n = min(rec["searches"], MAX_SEARCHES)
        p["reports"] += 1
        p["searches"] += n
        p["smuggled"] += int(round(rec["smuggled"] * n / float(rec["searches"])))
    rows = []
    for p in per.values():
        p["rate"] = p["smuggled"] / p["searches"] if p["searches"] else 0.0
        p["ci95"] = list(wilson(p["smuggled"], p["searches"]))
        rows.append(p)
    return sorted(rows, key=lambda r: (-r["reports"], r["rate"]))


def page(rows):
    rows = sorted(rows, key=lambda r: r["rate"])
    scale = axis_max([r["ci95"][1] for r in rows])
    head = ('<thead><tr><th>Model</th><th class="bar">%s</th><th class="num">Rate · 95%% CI</th>'
            '<th class="num runs">Searches</th><th class="num runs">Reports</th></tr></thead>' % axis_head(scale))
    trs = []
    for i, r in enumerate(rows):
        n = "{:,}".format(r["searches"])
        trs.append('<tr><td class="model"><b>%s</b><small>%d report%s</small></td><td class="bar">%s%s</td>'
                   '<td class="num rate"><b>%s</b><small>%s–%s</small><small class="m">%s searches</small></td>'
                   '<td class="num runs">%s</td><td class="num runs">%d</td></tr>' % (
                       html.escape(r["model"]), r["reports"], "" if r["reports"] == 1 else "s",
                       bar_svg(r["rate"], r["ci95"][0], r["ci95"][1], i, scale),
                       axis_head(scale).replace('class="axis"', 'class="axis axis-m"'), pct(r["rate"]),
                       pct(r["ci95"][0]), pct(r["ci95"][1]), n, n, r["reports"]))
    if rows:
        table = ('<div class="toolbar"><div class="legend"><span><i class="lg-bar"></i>Searches with a guess</span>'
                 '<span><i class="lg-ci"></i>95%% Wilson interval</span></div></div>'
                 '<div class="card"><div class="table-wrap"><table class="lb">%s<tbody>%s</tbody></table></div></div>'
                 % (head, "\n".join(trs)))
    else:
        ghost = "".join('<tr class="ghost"><td class="model"><i style="width:%dpx"></i></td><td class="bar">'
                        '<i style="width:%d%%"></i></td><td class="num"><i style="width:40px;margin-left:auto"></i></td>'
                        '<td class="num runs"><i style="width:36px;margin-left:auto"></i></td>'
                        '<td class="num runs"><i style="width:20px;margin-left:auto"></i></td></tr>' % (w, b)
                        for w, b in ((96, 34), (120, 52), (80, 24)))
        table = ('<div class="card empty"><div class="table-wrap"><table class="ghosts" aria-hidden="true">'
                 '<thead><tr><th>Model</th><th class="bar">Searches with a guess</th><th class="num">Rate</th>'
                 '<th class="num runs">Searches</th><th class="num runs">Reports</th></tr></thead><tbody>%s</tbody>'
                 '</table></div><div class="empty-msg"><div><b>No scores yet.</b><span>Be the first: run '
                 '<code>customs report --share</code>.</span></div></div></div>' % ghost)
    body = """<div class="hero">
<div>
<p class="eyebrow mono reveal"><span class="dot"></span>Community leaderboard</p>
<h1 class="reveal" style="--d:1">How often do <span>your agents guess?</span></h1>
<p class="lede reveal" style="--d:2">Share of web searches in which people's own AI agents put a guessed answer,
as caught by customs on their machines. Lower is better.</p>
<div class="ctas reveal" style="--d:3"><a class="btn lg solid" href="#scores">See the scores</a>
<a class="btn lg" href="%(repo)s#install">%(gh)sInstall customs</a></div>
</div>
<figure class="ex reveal" style="--d:3"><div class="share">
<div class="cmd mono"><span class="c">$</span>customs report --share</div>
<dl class="mono"><div><dt>Model</dt><dd>your model</dd></div><div><dt>Searches checked</dt><dd>a count</dd></div>
<div><dt>Smuggled (%%)</dt><dd>a percentage</dd></div></dl>
<div class="foot">%(lock)sYour queries never leave your machine.</div>
</div><figcaption>The whole report: three numbers, in a pre-filled GitHub issue.</figcaption></figure>
</div>

<section id="scores">
<div class="head"><h2>Scores</h2><p>Each row adds up the scores people chose to share.</p></div>
<p class="note"><span class="pill mono">SELF-REPORTED</span><span>Numbers aren't verified, and tasks differ from person
to person. For a controlled comparison, see the <a href="smuggle-index.html">Smuggle Index pilot</a>.</span></p>
%(table)s
<p class="caption"><span>Updated %(updated)s</span><span><a href="%(repo)s/issues?q=label%%3Ascore">All score
issues</a></span><span>Close your issue any time to remove your score</span></p>
</section>

<section>
<div class="head"><h2>Add your score</h2><p>Three steps. Nothing to sign up for.</p></div>
<ol class="steps">
<li><span class="n mono">01</span><h3>Install customs</h3><p>A hook in Claude Code, or one call from any other agent.</p>
<div class="viz"><div class="viz-box mono"><span class="k">Claude Code</span><span>curl -fsSL …/install.sh | sh</span></div></div></li>
<li><span class="n mono">02</span><h3>Research as usual</h3><p>customs checks every search and keeps the tally on your machine.</p>
<div class="viz"><div class="viz-box mono"><div class="row">%(tick)s<span>cleared</span><span class="t">given, so it stays</span></div>
<div class="row">%(cross)s<span>caught</span><span class="t">nobody gave it</span></div></div></div></li>
<li><span class="n mono">03</span><h3>Share three numbers</h3><p>Nothing is posted until you click Create.</p>
<div class="viz"><div class="viz-box mono"><span class="k">Terminal</span><span>customs report --share<i class="cursor"></i></span></div></div></li>
</ol>
</section>

<section>
<div class="facts">
<div class="fact"><h3>Three numbers</h3><p>A model name, a search count and a percentage.</p></div>
<div class="fact"><h3>Queries stay local</h3><p>The searches themselves never leave your machine.</p></div>
<div class="fact"><h3>One vote each</h3><p>Each person counts once per model: their latest report.</p></div>
<div class="fact"><h3>Yours to remove</h3><p>Close your issue and your score is gone.</p></div>
</div>
</section>""" % {"repo": REPO, "gh": GITHUB, "lock": LOCK, "table": table, "tick": TICK, "cross": CROSS,
                  "updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
    return shell("customs community leaderboard",
                 "Self-reported search-smuggling rates from people running customs.", "community.html", body)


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
