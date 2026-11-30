"""Unit, boundary and protocol tests.  Run: python -m pytest -q  (or python tests/test_rules.py)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from rules import config as C
from rules.classify import assess, InputError
from rules.zscore import zscore_age, zscore_wlh, age_to_days, compute_z, _age_table, _sd


def base(**kw):
    a = dict(age_months=24, sex="M", weight_kg=12.5, height_cm=87.0)
    a.update(kw)
    return a


# ---- official WHO anchors (values from the WHO anthro package test suite)
def test_who_anchor_weight_for_age():
    assert round(zscore_age("wfa", "F", 1522, 17.0), 2) == 0.24


def test_who_anchor_length_for_age():
    assert round(zscore_age("lhfa", "M", 44, 50.0), 2) == round(((50 / 56.4833) - 1) / 0.03492, 2)


def test_age_rounding_half_up():
    assert age_to_days(1) == 30 and age_to_days(24) == 731 and age_to_days(0) == 0


def test_median_gives_zero_and_sd_roundtrip():
    L, M, S = _age_table("wfa", "M")[365]
    assert abs(zscore_age("wfa", "M", 365, M)) < 1e-9
    assert abs(zscore_age("wfa", "M", 365, _sd(2, L, M, S)) - 2.0) < 1e-9
    assert abs(zscore_age("wfa", "M", 365, _sd(-3, L, M, S)) + 3.0) < 1e-9


def test_wlh_uses_length_then_height_table():
    assert zscore_wlh("M", 700, 80.0, 10.0)[1] == "wfl"
    assert zscore_wlh("M", 731, 80.0, 10.0)[1] == "wfh"


def test_wlh_interpolates_between_rows():
    z1 = zscore_wlh("F", 900, 80.0, 10.0)[0]
    z2 = zscore_wlh("F", 900, 80.1, 10.0)[0]
    zm = zscore_wlh("F", 900, 80.05, 10.0)[0]
    assert min(z1, z2) <= zm <= max(z1, z2)


# ---- proposal example
def test_proposal_example():
    r = assess(24, "M", 8.5, 80, muac_cm=12.0)
    assert r.underweight == "severe" and r.stunting == "moderate" and r.wasting == "moderate"
    assert r.muac_category == "MAM" and r.acute_malnutrition == "MAM" and r.referral_level == "refer"


# ---- Kenya Basic Paediatric Protocols p.35 MUAC bands
def test_bpp_muac_bands():
    cases = [(11.4, "SAM"), (11.5, "MAM"), (12.4, "MAM"), (12.5, "at_risk"), (13.4, "at_risk"), (13.5, "normal")]
    for muac, expected in cases:
        assert assess(**base(muac_cm=muac)).muac_category == expected, muac


def test_muac_sam_forces_urgent():
    r = assess(**base(muac_cm=11.0))
    assert r.acute_malnutrition == "SAM" and r.referral_level == "urgent"


def test_oedema_sam_any_age_even_infant():
    for age in (2, 12, 40):
        r = assess(**base(age_months=age, weight_kg=6.0 + age * 0.1, height_cm=60 + age * 0.6, oedema=True))
        assert r.acute_malnutrition == "SAM" and r.referral_level == "urgent", age


def test_muac_not_used_under_6_months():
    r = assess(4, "M", 6.5, 62.0, muac_cm=10.0)
    assert r.muac_category == "not_applicable"


def test_at_risk_is_monitor():
    r = assess(**base(muac_cm=13.0))
    assert r.acute_malnutrition == "at_risk" and r.referral_level == "monitor"


def test_stunting_and_low_wfa_alone_only_monitor():
    r = assess(36, "M", 11.0, 83.0, muac_cm=14.5)   # short child with normal weight for height
    assert r.stunting == "severe" and r.underweight in ("moderate", "severe")
    assert r.wasting == "normal" and r.acute_malnutrition == "none"
    assert r.referral_level == "monitor"


# ---- danger signs
def test_danger_signs_list_and_bool():
    r = assess(**base(danger_signs=["unable_to_drink_or_feed", "severe_pallor"]))
    assert r.referral_level == "urgent" and "DANGER_SIGNS" in r.alert_codes
    assert any("drink" in x.lower() for x in r.alerts("en"))
    assert assess(**base(danger_signs=True)).referral_level == "urgent"


def test_unknown_danger_sign_rejected():
    try:
        assess(**base(danger_signs=["made_up"]))
    except InputError:
        return
    raise AssertionError("not rejected")


def test_visible_severe_wasting_is_sam():
    assert assess(**base(danger_signs=["visible_severe_wasting"])).acute_malnutrition == "SAM"


# ---- safety behaviour
def test_infant_low_weight_refer():
    r = assess(3, "F", 3.6, 56.0)
    assert r.referral_level in ("refer", "urgent") and "UNDER6" in r.alert_codes


def test_implausible_does_not_hide_muac_sam():
    r = assess(24, "M", 29.0, 80.0, muac_cm=10.5)
    assert r.referral_level == "urgent" and "RECHECK" in r.alert_codes


def test_disclaimer_always_present():
    assert "DISCLAIMER" in assess(**base()).alert_codes


def test_invalid_inputs_rejected():
    bad = [dict(age_months=-1), dict(age_months=60), dict(weight_kg=0.2), dict(height_cm=300),
           dict(sex="X"), dict(appetite="maybe"), dict(weight_kg=True), dict(height_cm=44.0)]
    for kw in bad:
        try:
            assess(**base(**kw))
        except InputError:
            continue
        raise AssertionError("not rejected: %r" % kw)


def test_height_position_adjustment():
    a = assess(12, "M", 9.5, 74.0, measured_standing=True)
    b = assess(12, "M", 9.5, 74.7, measured_standing=False)
    assert abs(a.zscores["hfa"] - b.zscores["hfa"]) < 0.01


def test_trace_records_sources():
    r = assess(24, "M", 8.5, 80, muac_cm=12.0)
    assert all(t["status"] in ("BPP", "WHO", "CONSERVATIVE") for t in r.trace)
    assert any(t["rule"] == "R05" for t in r.trace)


def test_muac_for_age_informational():
    r = assess(**base(muac_cm=14.0))
    assert "muac_for_age" in r.zscores


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns:
        f()
    print("%d tests passed" % len(fns))
