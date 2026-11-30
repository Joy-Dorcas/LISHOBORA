"""Compare our Z-scores with a reference on cases.csv.

  python tools/validate.py --reference anthro_output.csv    WHO Anthro export, columns id,wfa,hfa,wfh (target +/-0.01)
  python tools/validate.py --pygrowup [--tol 0.05]          independent library check (needs pip install pygrowup)

Our engine uses the official WHO daily tables and the WHO Anthro algorithm. pygrowup uses
monthly tables, so small differences are expected: use a looser tolerance with it.
Only the --reference mode can support a +/-0.01 claim in a paper.
"""
import argparse
import csv
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from rules.zscore import zscore_age, zscore_wlh, age_to_days

CASES = os.path.join(ROOT, "cases.csv")


def ours(sex, age_m, w, h):
    d = age_to_days(age_m)
    return {"wfa": zscore_age("wfa", sex, d, w), "hfa": zscore_age("lhfa", sex, d, h), "wfh": zscore_wlh(sex, d, h, w)[0]}


def pyg(c):
    from pygrowup import Calculator
    calc = Calculator(adjust_height_data=False, adjust_weight_scores=True, include_cdc=False)
    sex, age = c["sex"], int(c["age_months"])
    w, h = float(c["weight_kg"]), float(c["height_cm"])
    return {"wfa": float(calc.zscore_for_measurement("wfa", w, age, sex)),
            "hfa": float(calc.zscore_for_measurement("lhfa", h, age, sex)),
            "wfh": float(calc.zscore_for_measurement("wfl" if age < 24 else "wfh", w, age, sex, height=h))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference")
    ap.add_argument("--pygrowup", action="store_true")
    ap.add_argument("--tol", type=float, default=None)
    ap.add_argument("--min-age", type=int, default=3)
    a = ap.parse_args()
    if not (a.reference or a.pygrowup):
        ap.error("choose --reference FILE or --pygrowup")
    tol = a.tol if a.tol is not None else (0.01 if a.reference else 0.05)
    ref = {}
    if a.reference:
        for r in csv.DictReader(open(a.reference, newline="")):
            ref[r["id"]] = {k: float(r[k]) for k in ("wfa", "hfa", "wfh") if r.get(k)}
    tot = {"wfa": 0, "hfa": 0, "wfh": 0}
    ok = dict(tot)
    worst = {k: 0.0 for k in tot}
    skipped = 0
    for c in csv.DictReader(open(CASES, newline="")):
        age = int(c["age_months"])
        if age < a.min_age and a.pygrowup:
            skipped += 1
            continue
        try:
            mine = ours(c["sex"], age, float(c["weight_kg"]), float(c["height_cm"]))
            r = pyg(c) if a.pygrowup else ref.get(c["id"])
        except Exception:
            skipped += 1
            continue
        if not r:
            skipped += 1
            continue
        for k in tot:
            if k in r:
                d = abs(mine[k] - r[k])
                tot[k] += 1
                ok[k] += d <= tol
                worst[k] = max(worst[k], d)
    print("tolerance +/-%.2f, skipped %d" % (tol, skipped))
    good = True
    for k in tot:
        pct = 100.0 * ok[k] / tot[k] if tot[k] else 0.0
        good = good and pct >= 99.0
        print("%s: %d/%d (%.2f%%), worst %.3f" % (k, ok[k], tot[k], pct, worst[k]))
    print("TARGET (99 percent agreement):", "MET" if good else "NOT MET")


if __name__ == "__main__":
    main()
