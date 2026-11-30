"""Build rules/data/*.csv from the official WHO Child Growth Standards tables.

Source: data-raw/growthstandards/*.txt in the WHO anthro package
(https://github.com/worldhealthorganization/anthro, licence GPL-3). These are
the daily LMS tables used by the WHO Anthro software.

Usage:
  python tools/build_tables.py                 downloads the package from GitHub
  python tools/build_tables.py --src DIR       DIR holds the extracted .txt files
Output: rules/data/{wfa,lhfa,muac}_{M,F}.csv (key = age in days) and
        rules/data/{wfl,wfh}_{M,F}.csv (key = length or height in cm).
"""
import argparse
import csv
import io
import os
import sys
import urllib.request
import zipfile

URL = "https://codeload.github.com/worldhealthorganization/anthro/zip/refs/heads/master"
DST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rules", "data")
JOBS = {"wfa": "weianthro", "lhfa": "lenanthro", "muac": "acanthro",
        "wfl": "wflanthro", "wfh": "wfhanthro"}
KEYCOL = {"wfa": "age", "lhfa": "age", "muac": "age", "wfl": "length", "wfh": "height"}


def read_sources(src):
    files = {}
    if src:
        for stem in JOBS.values():
            with open(os.path.join(src, stem + ".txt"), newline="") as fh:
                files[stem] = fh.read()
        return files
    data = urllib.request.urlopen(URL, timeout=120).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    for stem in JOBS.values():
        name = [n for n in z.namelist() if n.endswith("growthstandards/%s.txt" % stem)][0]
        files[stem] = z.read(name).decode("utf-8")
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    args = ap.parse_args()
    files = read_sources(args.src)
    os.makedirs(DST, exist_ok=True)
    for ind, stem in JOBS.items():
        rows = list(csv.DictReader(io.StringIO(files[stem]), delimiter="\t"))
        for sex_code, sex in (("1", "M"), ("2", "F")):
            out = os.path.join(DST, "%s_%s.csv" % (ind, sex))
            with open(out, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["key", "l", "m", "s"])
                for r in rows:
                    if r["sex"].strip() == sex_code:
                        w.writerow([r[KEYCOL[ind]], r["l"], r["m"], r["s"]])
            print("wrote", os.path.basename(out))


if __name__ == "__main__":
    sys.exit(main())
