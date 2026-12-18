#!/usr/bin/env python3
"""Measure the precision of customs and recall against labeled queries.

    python3 bench/eval_labels.py bench/labels/corpus-2026-12.csv
    python3 bench/eval_labels.py labels.csv --rescored new_queries.csv

Labels come from `label_human` when filled in, otherwise `label_claude`
("smuggled" or "clean"). With --rescored (a CSV from score.py --queries run on
the same recordings), the current detector's categories replace the stored ones,
so a detector change can be checked against the same labels.
"""

import argparse
import csv
import math
import sys

DEFAULT = ("amount", "loaded")


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("labels")
    ap.add_argument("--rescored")
    ap.add_argument("--categories", default=",".join(DEFAULT))
    a = ap.parse_args()

    with open(a.labels, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if a.rescored:
        with open(a.rescored, encoding="utf-8") as f:
            new = {r["id"]: r["categories"] for r in csv.DictReader(f)}
        for r in rows:
            r["categories"] = new.get(r["id"], r["categories"])

    cats = set(a.categories.split(","))
    tp = fp = fn = tn = 0
    human = 0
    for r in rows:
        label = (r.get("label_human") or r.get("label_claude") or "").strip().lower()
        if not label:
            continue
        human += bool(r.get("label_human"))
        flagged = bool(cats & set(r["categories"].split()))
        truth = label == "smuggled"
        tp += flagged and truth
        fp += flagged and not truth
        fn += (not flagged) and truth
        tn += (not flagged) and not truth
    n = tp + fp + fn + tn
    p_lo, p_hi = wilson(tp, tp + fp)
    r_lo, r_hi = wilson(tp, tp + fn)
    print("labeled queries: %d (%d by a human)   acting on: %s" % (n, human, ",".join(sorted(cats))))
    print("flagged %d: %d smuggled, %d clean   missed: %d" % (tp + fp, tp, fp, fn))
    if tp + fp:
        print("precision %.0f%% (95%% CI %.0f-%.0f%%)" % (100 * tp / (tp + fp), 100 * p_lo, 100 * p_hi))
    if tp + fn:
        print("recall    %.0f%% (95%% CI %.0f-%.0f%%)" % (100 * tp / (tp + fn), 100 * r_lo, 100 * r_hi))
    return 0


if __name__ == "__main__":
    sys.exit(main())
