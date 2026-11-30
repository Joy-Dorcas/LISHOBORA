"""Rule-based nutritional classification and referral alerts.

Deterministic safety core of LishoBora AI. The language model never
calculates, classifies or decides referral. Thresholds, sources and alert
text live in rules/config.py. Every decision is recorded in `trace` with its
rule id so it can be audited.

STATUS: needs sign-off by a qualified clinician before release. Rules marked
CONSERVATIVE in config.RULES are team safety choices, not book content.
"""
from dataclasses import dataclass, field, asdict
from typing import Iterable, List, Optional, Union

from . import config as C
from .zscore import zscore_age, zscore_wlh, age_to_days, is_plausible, OutOfRange

LEVEL_ORDER = {"none": 0, "monitor": 1, "refer": 2, "urgent": 3}


class InputError(ValueError):
    """Invalid input. The message is safe to show to the user."""


@dataclass
class Assessment:
    age_months: float
    sex: str
    zscores: dict = field(default_factory=dict)       # wfa, hfa, wfh (None if implausible)
    muac_cm: Optional[float] = None
    muac_category: Optional[str] = None                # SAM, MAM, at_risk, normal, not_applicable
    oedema: bool = False
    danger_signs: List[str] = field(default_factory=list)
    underweight: str = "unknown"                       # normal, moderate, severe, unknown
    stunting: str = "unknown"
    wasting: str = "unknown"                           # normal, at_risk, moderate, severe, overweight, obese
    acute_malnutrition: str = "unknown"                # SAM, MAM, at_risk, none, unknown
    referral_level: str = "none"                       # none, monitor, refer, urgent
    reasons: List[str] = field(default_factory=list)
    alert_codes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    trace: List[dict] = field(default_factory=list)
    engine_version: str = C.ENGINE_VERSION

    def alerts(self, lang="en"):
        out = []
        for code in self.alert_codes:
            out.append(C.ALERTS[code][lang])
            if code == "DANGER_SIGNS":
                idx = 0 if lang == "en" else 1
                labels = [C.DANGER_SIGNS[s][idx] for s in self.danger_signs]
                out.append("; ".join(labels))
        return out

    def to_dict(self):
        d = asdict(self)
        d["alerts_en"] = self.alerts("en")
        d["alerts_sw"] = self.alerts("sw")
        return d


def _band(z):
    if z is None:
        return "unknown"
    if z < C.Z_SEVERE:
        return "severe"
    if z < C.Z_MODERATE:
        return "moderate"
    return "normal"


def _check(name, value, lo, hi):
    if value is None:
        raise InputError("%s is required" % name)
    if isinstance(value, bool):
        raise InputError("%s must be a number" % name)
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise InputError("%s must be a number" % name)
    if value != value or value < lo or value > hi:
        raise InputError("%s must be between %g and %g" % (name, lo, hi))
    return value


def _parse_signs(danger_signs: Union[bool, None, Iterable[str]]) -> List[str]:
    if not danger_signs:
        return []
    if danger_signs is True:
        return ["unspecified"]
    signs = []
    for s in danger_signs:
        s = str(s).strip().lower()
        if s not in C.DANGER_SIGNS:
            raise InputError("unknown danger sign: %s" % s)
        if s not in signs:
            signs.append(s)
    return signs


def _fire(a, rule_id, detail=""):
    desc, source, status = C.RULES[rule_id]
    a.trace.append({"rule": rule_id, "description": desc, "source": source,
                    "status": status, "detail": detail})


def _raise_level(a, level):
    if LEVEL_ORDER[level] > LEVEL_ORDER[a.referral_level]:
        a.referral_level = level


def _alert(a, code):
    if code not in a.alert_codes:
        a.alert_codes.append(code)


def assess(age_months, sex, weight_kg, height_cm, muac_cm=None, oedema=False,
           appetite="good", danger_signs=False, measured_standing=None):
    """Classify one child and produce referral alerts.

    height_cm: length (lying) or height (standing) as measured.
    measured_standing: True if standing, False if lying. If None the WHO
        convention is assumed: lying under 24 months, standing from 24.
    appetite: 'good' or 'poor'.
    danger_signs: False, True, or a list of codes from config.DANGER_SIGNS.
    """
    sex = str(sex).strip().upper()[:1]
    if sex not in ("M", "F"):
        raise InputError("sex must be M or F")
    age = _check("age_months", age_months, *C.LIMITS["age_months"])
    weight = _check("weight_kg", weight_kg, *C.LIMITS["weight_kg"])
    height = _check("height_cm", height_cm, *C.LIMITS["height_cm"])
    muac = None if muac_cm is None else _check("muac_cm", muac_cm, *C.LIMITS["muac_cm"])
    appetite = str(appetite).strip().lower()
    if appetite not in ("good", "poor"):
        raise InputError("appetite must be good or poor")
    signs = _parse_signs(danger_signs)

    a = Assessment(age_months=age, sex=sex, muac_cm=muac, oedema=bool(oedema), danger_signs=signs)

    # --- position of length/height (R16)
    age_days = age_to_days(age)
    under24 = age_days < C.LYING_UNDER_DAYS
    if measured_standing is None:
        measured_standing = not under24
    lh = height
    if under24 and measured_standing:
        lh = height + C.LENGTH_HEIGHT_OFFSET_CM
        a.warnings.append("Standing height under 24 months: 0.7 cm added to convert to length.")
        _fire(a, "R16", "added 0.7 cm")
    elif (not under24) and (not measured_standing):
        lh = height - C.LENGTH_HEIGHT_OFFSET_CM
        a.warnings.append("Lying length from 24 months: 0.7 cm subtracted to convert to height.")
        _fire(a, "R16", "subtracted 0.7 cm")

    # --- z-scores (official WHO daily tables, WHO Anthro algorithm)
    try:
        z_wfa = zscore_age("wfa", sex, age_days, weight)
        z_lhfa = zscore_age("lhfa", sex, age_days, lh)
        z_wlh, wh_ind = zscore_wlh(sex, age_days, lh, weight)
        z_muac = zscore_age("muac", sex, age_days, muac) if (muac is not None and age_days >= 91) else None
    except OutOfRange as exc:
        raise InputError(str(exc))
    raw = {"wfa": ("wfa", z_wfa), "hfa": ("lhfa", z_lhfa), "wfh": (wh_ind, z_wlh)}
    recheck = False
    zc = {}
    for name, (ind, z) in raw.items():
        if is_plausible(ind, z):
            a.zscores[name] = round(z, 2)
            zc[name] = z
        else:
            a.zscores[name] = None
            zc[name] = None
            recheck = True
            a.warnings.append("Implausible %s z-score (%.2f). Not used for classification." % (name, z))
            _fire(a, "R13", name)
    if z_muac is not None:
        a.zscores["muac_for_age"] = round(z_muac, 2) if is_plausible("muac", z_muac) else None
        _fire(a, "R17", "informational")

    a.underweight = _band(zc["wfa"])
    a.stunting = _band(zc["hfa"])
    _fire(a, "R08", "wfa and hfa reported for growth monitoring only")
    z = zc["wfh"]
    if z is None:
        a.wasting = "unknown"
    elif z > C.Z_OBESE:
        a.wasting = "obese"
        _fire(a, "R15", "obese")
    elif z > C.Z_OVERWEIGHT:
        a.wasting = "overweight"
        _fire(a, "R15", "overweight")
    elif z < C.Z_SEVERE:
        a.wasting = "severe"
    elif z < C.Z_MODERATE:
        a.wasting = "moderate"
    elif z < C.Z_AT_RISK:
        a.wasting = "at_risk"
    else:
        a.wasting = "normal"

    # --- MUAC (R07, R03, R05, R06)
    if muac is None:
        a.muac_category = None
    elif age < C.MUAC_MIN_AGE_MONTHS:
        a.muac_category = "not_applicable"
        a.warnings.append("MUAC is not used under 6 months.")
        _fire(a, "R07")
    elif muac < C.MUAC_SAM_CM:
        a.muac_category = "SAM"
    elif muac < C.MUAC_MAM_CM:
        a.muac_category = "MAM"
    elif muac < C.MUAC_AT_RISK_CM:
        a.muac_category = "at_risk"
    else:
        a.muac_category = "normal"

    # --- acute malnutrition: any criterion (R01 to R06)
    wasting_visible = "visible_severe_wasting" in signs
    sam = a.oedema or a.wasting == "severe" or a.muac_category == "SAM" or wasting_visible
    mam = (not sam) and (a.wasting == "moderate" or a.muac_category == "MAM")
    at_risk = (not sam) and (not mam) and (a.wasting == "at_risk" or a.muac_category == "at_risk")
    if a.oedema:
        _fire(a, "R01")
    if a.wasting == "severe":
        _fire(a, "R02", "WHZ %.2f" % zc["wfh"])
    if a.muac_category == "SAM":
        _fire(a, "R03", "MUAC %.1f cm" % muac)
    if mam and a.wasting == "moderate":
        _fire(a, "R04", "WHZ %.2f" % zc["wfh"])
    if mam and a.muac_category == "MAM":
        _fire(a, "R05", "MUAC %.1f cm" % muac)
    if at_risk:
        _fire(a, "R06")
    if sam:
        a.acute_malnutrition = "SAM"
    elif mam:
        a.acute_malnutrition = "MAM"
    elif at_risk:
        a.acute_malnutrition = "at_risk"
    elif a.wasting == "unknown" and a.muac_category in (None, "not_applicable"):
        a.acute_malnutrition = "unknown"
    else:
        a.acute_malnutrition = "none"

    if a.muac_category in ("SAM", "MAM") and a.wasting in ("normal", "at_risk"):
        a.warnings.append("MUAC and weight-for-length/height disagree. The more severe criterion was applied.")
    if a.wasting in ("severe", "moderate") and a.muac_category in ("normal", "at_risk"):
        a.warnings.append("MUAC and weight-for-length/height disagree. The more severe criterion was applied.")

    # --- referral
    if signs:
        _raise_level(a, "urgent")
        a.reasons.append("danger signs")
        _alert(a, "DANGER_SIGNS")
        _fire(a, "R09", ", ".join(signs))
    if a.oedema:
        _raise_level(a, "urgent")
        a.reasons.append("bilateral pitting oedema")
        _alert(a, "OEDEMA")
    if sam:
        _raise_level(a, "urgent")
        a.reasons.append("severe acute malnutrition")
        _alert(a, "URGENT")
        _fire(a, "R10")
        if appetite == "poor":
            a.reasons.append("poor appetite")
            _alert(a, "POOR_APPETITE")
            _fire(a, "R14")
    elif mam:
        _fire(a, "R11")
        if appetite == "poor":
            _raise_level(a, "urgent")
            a.reasons.append("moderate acute malnutrition with poor appetite")
            _alert(a, "POOR_APPETITE")
            _alert(a, "URGENT")
            _fire(a, "R14")
        else:
            _raise_level(a, "refer")
            a.reasons.append("moderate acute malnutrition")
            _alert(a, "REFER")
    if a.wasting == "obese":
        _raise_level(a, "refer")
        a.reasons.append("obesity")
        _alert(a, "REFER")
    if age < 6.0 and (a.wasting in ("moderate", "severe") or a.underweight in ("moderate", "severe")):
        _raise_level(a, "refer")
        a.reasons.append("infant under 6 months with low weight")
        _alert(a, "UNDER6")
        _fire(a, "R12")
    if recheck:
        _raise_level(a, "refer")
        a.reasons.append("implausible measurement")
        _alert(a, "RECHECK")
    if a.referral_level == "none" and (at_risk or a.underweight in ("moderate", "severe")
                                       or a.stunting in ("moderate", "severe")
                                       or a.wasting == "overweight"):
        a.referral_level = "monitor"
        a.reasons.append("at risk, low weight for age, stunting or overweight: counsel and re-measure")
        _alert(a, "MONITOR")

    _alert(a, "DISCLAIMER")
    return a
