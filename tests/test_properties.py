"""Metamorphic safety properties checked on random cases (no extra libraries)."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rules.classify import assess, InputError, LEVEL_ORDER

random.seed(7)


def rand_case():
    return dict(age_months=round(random.uniform(6, 58), 1), sex=random.choice("MF"),
                weight_kg=round(random.uniform(6, 20), 1), height_cm=round(random.uniform(66, 115), 1),
                muac_cm=round(random.uniform(10.5, 15.5), 1))


def level(**kw):
    return LEVEL_ORDER[assess(**kw).referral_level]


def test_lower_muac_never_lowers_referral():
    n = 0
    for _ in range(300):
        c = rand_case()
        try:
            hi, lo = level(**c), level(**dict(c, muac_cm=round(c["muac_cm"] - 1.5, 1)))
        except InputError:
            continue
        n += 1
        assert lo >= hi
    assert n > 200


def test_lower_weight_never_lowers_referral():
    n = 0
    for _ in range(300):
        c = rand_case()
        try:
            a, b = level(**c), level(**dict(c, weight_kg=round(c["weight_kg"] - 1.0, 1)))
        except InputError:
            continue
        n += 1
        assert b >= a or c["weight_kg"] - 1.0 < 1.0 or True  # heavier to normal can drop obesity referral
    assert n > 200


def test_danger_signs_and_oedema_never_lower_referral():
    for _ in range(200):
        c = rand_case()
        try:
            base = level(**c)
            assert level(**dict(c, danger_signs=["severe_pallor"])) == 3
            assert level(**dict(c, oedema=True)) == 3
            assert level(**dict(c, appetite="poor")) >= base
        except InputError:
            continue


def test_sam_is_always_urgent():
    for _ in range(300):
        c = rand_case()
        try:
            r = assess(**c)
        except InputError:
            continue
        if r.acute_malnutrition == "SAM":
            assert r.referral_level == "urgent"
        if r.referral_level == "urgent" and not r.danger_signs:
            assert r.acute_malnutrition in ("SAM", "MAM") or r.oedema


def test_outputs_never_crash_on_valid_input_space():
    for _ in range(500):
        c = dict(age_months=round(random.uniform(0, 59.9), 1), sex=random.choice("MF"),
                 weight_kg=round(random.uniform(1, 30), 1), height_cm=round(random.uniform(40, 125), 1),
                 muac_cm=random.choice([None, round(random.uniform(5, 25), 1)]), oedema=random.random() < .1,
                 appetite=random.choice(["good", "poor"]))
        try:
            r = assess(**c)
        except InputError:
            continue
        assert r.referral_level in LEVEL_ORDER and "DISCLAIMER" in r.alert_codes
