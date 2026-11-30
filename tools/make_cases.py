"""Generate 1,200 validation cases (ages 0 to 60 months, both sexes) to cases.csv.

Run these through WHO Anthro (or the WHO igrowup / R anthro package), save
the Z-scores in a CSV with columns: id,wfa,hfa,wfh, then run
tools/validate.py --reference that_file.csv
"""
import csv
import os
import random

random.seed(42)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cases.csv")

rows = []
for i in range(1200):
    sex = random.choice("MF")
    age = random.randint(0, 60)                        # whole months
    # plausible length/height, rounded to 0.5 cm (the WHO table step)
    base = 50 + 0.95 * age ** 0.75 * 3.2 if age else 50
    height = round((base + random.gauss(0, 3.5)) * 2) / 2
    height = min(max(height, 50.0 if age < 24 else 66.0), 109.5 if age < 24 else 119.5)
    weight = round(max(2.0, height * height * random.uniform(0.00075, 0.00115)), 1)
    rows.append((i, sex, age, weight, height))

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "sex", "age_months", "weight_kg", "height_cm"])
    w.writerows(rows)
print("wrote", OUT, len(rows), "cases")
