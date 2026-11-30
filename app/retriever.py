"""Knowledge base retrieval. Tag and age rules choose eligible passages, then
TF-IDF similarity to the caregiver question ranks them. Works offline.
An embedding retriever can replace TF-IDF behind the same select() method."""
import json
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kb")


def assessment_tags(a):
    tags = set()
    acute = a.get("acute_malnutrition")
    if acute in ("SAM", "MAM", "at_risk"):
        tags.add(acute.lower())
    if a.get("oedema"):
        tags.add("oedema")
    if a.get("wasting") in ("overweight", "obese"):
        tags.update(["overweight", "obese"])
    if a.get("stunting") in ("moderate", "severe"):
        tags.add("stunting")
    if a.get("underweight") in ("moderate", "severe"):
        tags.add("underweight")
    if a.get("age_months", 99) < 6:
        tags.add("under6")
    if a.get("referral_level") in ("refer", "urgent"):
        tags.add("referral")
    return tags


class Retriever:
    def __init__(self, files=None):
        files = files or [os.path.join(ROOT, "seed", "passages.jsonl"),
                          os.path.join(ROOT, "index", "chunks.jsonl")]
        self.passages = []
        for f in files:
            if os.path.exists(f):
                with open(f, encoding="utf-8") as fh:
                    self.passages.extend(json.loads(x) for x in fh if x.strip())
        if not self.passages:
            raise RuntimeError("knowledge base is empty")
        self._index = {}
        for lang in {p["lang"] for p in self.passages}:
            docs = [p for p in self.passages if p["lang"] == lang]
            vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)
            mat = vec.fit_transform([d["text"] for d in docs])
            self._index[lang] = (docs, vec, mat)

    def select(self, assessment, lang="en", question=None, k=4):
        docs, vec, mat = self._index.get(lang) or self._index["en"]
        tags = assessment_tags(assessment)
        age = assessment.get("age_months", 0)
        sims = [0.0] * len(docs)
        if question and question.strip():
            sims = list(linear_kernel(vec.transform([question]), mat)[0])
        scored = []
        for p, sim in zip(docs, sims):
            if not (p["age_min"] <= age <= p["age_max"]):
                continue
            ptags = set(p.get("tags", ["all"]))
            specific = ptags & tags
            if "all" not in ptags and not specific:
                continue
            score = (1.0 if specific else 0.3) + sim * 1.5
            scored.append((score, p["id"], p))
        scored.sort(key=lambda t: (-t[0], t[1]))
        return [p for _, _, p in scored[:k]]
