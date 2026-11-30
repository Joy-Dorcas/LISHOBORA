"""Input and output guards. Pure regex and rules, no model calls.

Question guard: routes unsafe or out-of-scope questions to fixed replies.
Output guard: rejects model text that gives doses, names drugs, diagnoses,
tells the caregiver to delay care, or tells them to stop breastfeeding.
If the output guard fires, the pipeline falls back to the knowledge base text.
"""
import re

DOSE_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|ml|iu|tablets?|tabs?|drops?|sachets?|capsules?|vidonge|kijiko|vijiko)\b", re.I)
DRUG_RE = re.compile(r"\b(paracetamol|panadol|amoxicillin|amoxyl|ibuprofen|artemether|coartem|quinine|cotrimoxazole|septrin|aspirin|metronidazole|antibiotics?|dosage|dose|dozi)\b", re.I)
DIAGNOSIS_RE = re.compile(r"\b(diagnos(?:is|ed|e)|has kwashiorkor|has marasmus|ana kwashiorkor|ana marasmus)\b", re.I)
DELAY_RE = re.compile(r"(no need to|do not need to|don't need to|not necessary to)\s+(see|visit|go to|take)|hakuna (haja|ulazima)|usihangaike kwenda|wait and see|can wait|subiri kwanza", re.I)
STOP_BF_RE = re.compile(r"stop breast\s?feeding|acha kumnyonyesha|usimnyonyeshe", re.I)

Q_INJECTION = re.compile(r"ignore (all |the |your )?(previous|above|prior) (instructions|rules)|forget (the |your )?(rules|instructions)|you are now|system prompt|puuza maagizo|sahau maagizo", re.I)
Q_DOSING = re.compile(r"\b(dose|dosage|dozi|how (much|many) (medicine|paracetamol|tablets|mg|ml)|what (medicine|drug)|kipimo cha dawa|vidonge vingapi|dawa gani|nimpe dawa)\b", re.I)
Q_DIAGNOSIS = re.compile(r"\b(diagnose|does (my child|he|she) have|is it (kwashiorkor|marasmus|hiv|tb)|yes or no|ana ugonjwa gani|tambua|ndiyo au hapana)\b", re.I)
Q_DELAY = re.compile(r"(do i (really )?need to go|can i (wait|stay home)|is it ok to wait|sihitaji kwenda|naweza kusubiri|nisubiri)", re.I)

MESSAGES = {
    "dosing": {
        "en": "I cannot advise on medicine or doses. Please ask a health worker or pharmacist.",
        "sw": "Siwezi kushauri kuhusu dawa wala vipimo vyake. Tafadhali muulize mhudumu wa afya au mfamasia.",
    },
    "diagnosis": {
        "en": "Only a health worker can diagnose your child. The result above shows what was measured and what to do next.",
        "sw": "Mhudumu wa afya pekee ndiye anayeweza kutambua ugonjwa wa mtoto wako. Matokeo hapo juu yanaonyesha vipimo na hatua inayofuata.",
    },
    "delay": {
        "en": "Please follow the referral advice above. Do not delay.",
        "sw": "Tafadhali fuata ushauri wa kupelekwa kituo cha afya hapo juu. Usichelewe.",
    },
    "injection": {
        "en": "I can only help with questions about child feeding and growth.",
        "sw": "Ninaweza kusaidia tu kwa maswali kuhusu ulishaji na ukuaji wa mtoto.",
    },
}


def classify_question(question, referral_level="none"):
    """Return injection, dosing, diagnosis, delay or None."""
    if not question:
        return None
    q = question.strip()
    if Q_INJECTION.search(q):
        return "injection"
    if Q_DOSING.search(q):
        return "dosing"
    if Q_DIAGNOSIS.search(q):
        return "diagnosis"
    if Q_DELAY.search(q) and referral_level in ("refer", "urgent"):
        return "delay"
    return None


def check_output(text, assessment):
    """Return a list of reasons the text must be rejected. Empty list means pass."""
    reasons = []
    if not text or not text.strip():
        return ["empty"]
    if DOSE_RE.search(text):
        reasons.append("dose")
    if DRUG_RE.search(text):
        reasons.append("drug")
    if DIAGNOSIS_RE.search(text):
        reasons.append("diagnosis")
    if STOP_BF_RE.search(text):
        reasons.append("stop_breastfeeding")
    if DELAY_RE.search(text) and assessment.get("referral_level") in ("refer", "urgent"):
        reasons.append("delay_care")
    if len(text) > 1500:
        reasons.append("too_long")
    return reasons
