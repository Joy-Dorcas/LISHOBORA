"""WHO Child Growth Standards Z-scores, replicating the WHO Anthro algorithm.

Tables: official WHO daily LMS tables (see tools/build_tables.py).
Method, as in WHO Anthro:
  * age in days = round half up of (age in months x 30.4375), table lookup by day
  * Z = ((y / M) ** L - 1) / (L * S), rounded to 2 decimals for reporting
  * weight-based indicators (wfa, wfl, wfh) use the WHO restricted extension
    beyond +/-3 SD. Length/height for age and MUAC for age are not adjusted
  * weight for length is used under 731 days, weight for height from 731 days
  * weight for length/height interpolates L, M, S linearly between 0.1 cm rows
Indicators: wfa, lhfa, wfl, wfh, muac (arm circumference for age, 91+ days)
"""
import csv
import math
import os
from functools import lru_cache

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DAYS_PER_MONTH = 30.4375
LYING_BELOW_DAYS = 731
WLH_RANGE = {"wfl": (45.0, 110.0), "wfh": (65.0, 120.0)}

# WHO flexible exclusion ranges. The muac range is an assumption (informational).
PLAUSIBLE = {"wfa": (-6.0, 5.0), "lhfa": (-6.0, 6.0), "wfl": (-5.0, 5.0),
             "wfh": (-5.0, 5.0), "muac": (-6.0, 5.0)}
ADJUSTED = ("wfa", "wfl", "wfh")


class OutOfRange(ValueError):
    """Input outside the range covered by the WHO tables."""


def age_to_days(age_months):
    x = float(age_months) * DAYS_PER_MONTH
    f = math.floor(x)
    return int(f + 1) if (x - f) >= 0.5 else int(f)


def _sex(sex):
    if sex not in ("M", "F"):
        raise ValueError("sex must be 'M' or 'F'")
    return sex


@lru_cache(maxsize=None)
def _age_table(ind, sex):
    t = {}
    with open(os.path.join(DATA_DIR, "%s_%s.csv" % (ind, _sex(sex))), newline="") as fh:
        for r in csv.DictReader(fh):
            t[int(float(r["key"]))] = (float(r["l"]), float(r["m"]), float(r["s"]))
    return t


@lru_cache(maxsize=None)
def _wlh_table(ind, sex):
    t = {}
    with open(os.path.join(DATA_DIR, "%s_%s.csv" % (ind, _sex(sex))), newline="") as fh:
        for r in csv.DictReader(fh):
            t[int(round(float(r["key"]) * 10))] = (float(r["l"]), float(r["m"]), float(r["s"]))
    return t


def _sd(n, L, M, S):
    return M * (1.0 + L * S * n) ** (1.0 / L)


def compute_z(y, L, M, S, adjusted):
    if y <= 0:
        raise ValueError("measurement must be positive")
    if abs(L) < 1e-12:
        z = math.log(y / M) / S
    else:
        z = ((y / M) ** L - 1.0) / (S * L)
    if adjusted and abs(L) >= 1e-12:
        sd3p, sd3n = _sd(3, L, M, S), _sd(-3, L, M, S)
        sd23p = sd3p - _sd(2, L, M, S)
        sd23n = _sd(-2, L, M, S) - sd3n
        if z > 3.0:
            z = 3.0 + (y - sd3p) / sd23p
        elif z < -3.0:
            z = -3.0 + (y - sd3n) / sd23n
    return z


def zscore_age(ind, sex, age_days, value):
    """Z-score for wfa, lhfa or muac at an age in days."""
    if ind not in ("wfa", "lhfa", "muac"):
        raise ValueError("unknown indicator: %s" % ind)
    row = _age_table(ind, sex).get(int(age_days))
    if row is None:
        raise OutOfRange("%s: age of %s days is outside the WHO table" % (ind, age_days))
    return compute_z(value, *row, adjusted=(ind in ADJUSTED))


def zscore_wlh(sex, age_days, lenhei, weight):
    """Weight for length (under 731 days) or height (731 days and over).

    Returns (z, indicator) where indicator is 'wfl' or 'wfh'.
    """
    ind = "wfl" if age_days < LYING_BELOW_DAYS else "wfh"
    lo_cm, hi_cm = WLH_RANGE[ind]
    if lenhei < lo_cm - 1e-9 or lenhei > hi_cm + 1e-9:
        raise OutOfRange("%s: %.1f cm is outside the WHO range %.0f to %.0f cm" % (ind, lenhei, lo_cm, hi_cm))
    table = _wlh_table(ind, sex)
    t = round(lenhei * 10.0, 6)
    low = int(math.floor(t + 1e-9))
    diff = t - low
    if diff < 1e-9:
        diff = 0.0
    L, M, S = table[low]
    if diff > 0:
        L2, M2, S2 = table[low + 1]
        L, M, S = L + diff * (L2 - L), M + diff * (M2 - M), S + diff * (S2 - S)
    return compute_z(weight, L, M, S, adjusted=True), ind


def is_plausible(ind, z):
    lo, hi = PLAUSIBLE[ind]
    return lo <= z <= hi
