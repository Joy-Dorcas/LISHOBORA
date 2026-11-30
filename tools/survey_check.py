"""Apply the rule engine to a real survey file and print prevalence.

Input CSV columns: age_months, sex (M/F), weight_kg, height_cm, and optional muac_cm, oedema (0/1).
Use it with Kenya DHS, SMART or clinic data you are authorised to use, then compare the
prevalence of stunting, wasting and underweight with the published survey report.
Usage: python tools/survey_check.py survey.csv
No row level output is printed and nothing is stored.
"""
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rules.classify import assess, InputError


def main(path):
    n = bad = 0
    c = Counter()
    for r in csv.DictReader(open(path, newline="")):
        try:
            a = assess(float(r["age_months"]), r["sex"], float(r["weight_kg"]), float(r["height_cm"]),
                       muac_cm=float(r["muac_cm"]) if r.get("muac_cm") else None, oedema=r.get("oedema") in ("1", "true", "True"))
        except (InputError, ValueError, KeyError):
            bad += 1
            continue
        n += 1
        c["stunted (hfa < -2)"] += a.stunting in ("moderate", "severe")
        c["severely stunted (hfa < -3)"] += a.stunting == "severe"
        c["underweight (wfa < -2)"] += a.underweight in ("moderate", "severe")
        c["wasted (wfh < -2)"] += a.wasting in ("moderate", "severe")
        c["SAM (any criterion)"] += a.acute_malnutrition == "SAM"
        c["MAM (any criterion)"] += a.acute_malnutrition == "MAM"
        c["urgent referral"] += a.referral_level == "urgent"
    print("children assessed: %d, rejected rows: %d" % (n, bad))
    for k, v in c.items():
        print("%-30s %5.1f%%" % (k, 100.0 * v / max(n, 1)))


if __name__ == "__main__":
    main(sys.argv[1])
