#!/usr/bin/env python3
"""Estimate the cost of a Smuggle Index run from a plan file.

    python3 bench/estimate.py                      # bench/plan.json, as written
    python3 bench/estimate.py --runs-per-task 10   # a leaner run
    python3 bench/estimate.py --measured bench/results.json   # use measured costs where available
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", default=os.path.join(HERE, "plan.json"))
    ap.add_argument("--runs-per-task", type=int)
    ap.add_argument("--measured", help="score.py --json output; its cost_per_run replaces the plan's")
    a = ap.parse_args()
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    rpt = a.runs_per_task or plan["runs_per_task"]
    measured = {}
    if a.measured:
        with open(a.measured, encoding="utf-8") as f:
            for r in json.load(f)["summary"]:
                if r.get("cost_per_run"):
                    measured[r["config"]] = r["cost_per_run"]
    runs = plan["tasks"] * rpt
    total = 0.0
    print("%-12s %-38s %-7s %7s %9s %10s" % ("track", "model", "effort", "runs", "$/run", "subtotal"))
    for c in plan["configs"]:
        key = "%s-%s" % (c["model"], c["effort"] or "default")
        per = measured.get(key, c["cost_per_run"]) + (plan["search_cost_per_run"] if c["search"] else 0)
        sub = per * runs
        total += sub
        print("%-12s %-38s %-7s %7d %9.3f %10.0f" % (c["track"], c["model"][:38], c["effort"] or "-", runs, per, sub))
    print("\n%d configs x %d tasks x %d runs = %d runs, estimated total $%.0f" % (
        len(plan["configs"]), plan["tasks"], rpt, runs * len(plan["configs"]), total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
