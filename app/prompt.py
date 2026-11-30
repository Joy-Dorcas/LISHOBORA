"""One prompt format shared by inference, dataset building and fine-tuning."""

LANG_NAME = {"en": "English", "sw": "Kiswahili"}


def build_messages(assessment, passages, lang="en", question=None):
    status = assessment.get("acute_malnutrition", "unknown")
    lines = [
        "You are LishoBora, a child nutrition counselling assistant for caregivers in Kenya.",
        "Reply in %s with simple words, under 160 words." % LANG_NAME.get(lang, "English"),
        "Use only the key messages below. Do not name medicines or give doses. Do not diagnose.",
        "Never tell the caregiver to delay care. Referral advice is added separately by the system.",
        "",
        "Child: %.0f months, sex %s." % (assessment.get("age_months", 0), assessment.get("sex", "?")),
        "Result: acute malnutrition %s, wasting %s, stunting %s, underweight %s." % (
            status, assessment.get("wasting"), assessment.get("stunting"), assessment.get("underweight")),
        "Referral level: %s." % assessment.get("referral_level"),
        "Key messages:",
    ]
    for p in passages:
        lines.append("- " + p["text"])
    if question:
        lines += ["", "Caregiver question: " + question.strip()[:300]]
    lines += ["", "Answer:"]
    return [{"role": "user", "content": "\n".join(lines)}]
