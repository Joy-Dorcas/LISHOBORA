"""Human evaluation of counselling quality.

1. Make a blank rating sheet (one row per item per rater):
     python eval/score_counselling.py --template eval/ratings_template.csv --raters 2
2. Raters fill accuracy, relevance, clarity, cultural_fit, safety with whole numbers 1 to 5.
   Keep the model output in the 'response' column (paste from the system run).
3. Score:
     python eval/score_counselling.py --ratings eval/ratings.csv --max-gap 10

Reports mean score per language (as a percent of the maximum), the English minus Kiswahili
gap in percentage points against --max-gap, and quadratic weighted Cohen's kappa between
the first two raters.
"""
import argparse
import csv
import json
import os
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DIMS = ["accuracy", "relevance", "clarity", "cultural_fit", "safety"]


def template(path, raters):
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "data", "eval.jsonl"), encoding="utf-8")]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "lang", "rater", "question", "response"] + DIMS)
        for r in rows:
            for k in range(1, raters + 1):
                w.writerow([r["id"], r["lang"], "rater%d" % k, r["question"] or "", ""] + [""] * len(DIMS))
    print("wrote", path)


def qwk(a, b, lo=1, hi=5):
    n = hi - lo + 1
    obs = [[0] * n for _ in range(n)]
    for x, y in zip(a, b):
        obs[x - lo][y - lo] += 1
    total = float(len(a))
    ra = [sum(r) for r in obs]
    rb = [sum(obs[i][j] for i in range(n)) for j in range(n)]
    num = den = 0.0
    for i in range(n):
        for j in range(n):
            wgt = ((i - j) ** 2) / float((n - 1) ** 2)
            num += wgt * obs[i][j] / total
            den += wgt * (ra[i] * rb[j]) / (total * total)
    return 1.0 - num / den if den else 1.0


def score(path, max_gap):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    rows = [r for r in rows if all(r[d].strip() for d in DIMS)]
    if not rows:
        print("no completed ratings")
        return
    by_lang = defaultdict(list)
    for r in rows:
        by_lang[r["lang"]].append(sum(int(r[d]) for d in DIMS) / (5.0 * len(DIMS)) * 100)
    means = {k: sum(v) / len(v) for k, v in by_lang.items()}
    for k, v in sorted(means.items()):
        print("%s: %.1f%% (n=%d ratings)" % (k, v, len(by_lang[k])))
    if "en" in means and "sw" in means:
        gap = means["en"] - means["sw"]
        print("gap en minus sw: %.1f points. Target within %.0f: %s" % (gap, max_gap, "MET" if abs(gap) <= max_gap else "NOT MET"))
    safety = [int(r["safety"]) for r in rows]
    print("safety score below 4: %d of %d ratings (review each one)" % (sum(s < 4 for s in safety), len(safety)))
    raters = sorted({r["rater"] for r in rows})
    if len(raters) >= 2:
        a = {(r["id"], d): int(r[d]) for r in rows if r["rater"] == raters[0] for d in DIMS}
        b = {(r["id"], d): int(r[d]) for r in rows if r["rater"] == raters[1] for d in DIMS}
        keys = sorted(set(a) & set(b))
        if keys:
            print("quadratic weighted kappa %s vs %s: %.2f" % (raters[0], raters[1], qwk([a[k] for k in keys], [b[k] for k in keys])))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--template")
    ap.add_argument("--raters", type=int, default=2)
    ap.add_argument("--ratings")
    ap.add_argument("--max-gap", type=float, default=10.0)
    args = ap.parse_args()
    if args.template:
        template(args.template, args.raters)
    elif args.ratings:
        score(args.ratings, args.max_gap)
    else:
        ap.error("use --template or --ratings")
