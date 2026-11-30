"""Generate responses for the standard evaluation items with a chosen backend so
they can be rated side by side (baseline, fine-tuned, larger model).

Usage:
  LLM_BACKEND=hf LLM_MODEL_PATH=google/gemma-3-1b-it python eval/compare_models.py --out eval/out_baseline.jsonl
  LLM_BACKEND=hf LLM_MODEL_PATH=google/gemma-3-1b-it LLM_ADAPTER_PATH=train/adapter python eval/compare_models.py --out eval/out_lora.jsonl
Each line: id, lang, source (llm or kb), guard_blocked, text. Paste text into the rating sheet.
"""
import argparse
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from app import pipeline
from app.llm import get_backend
from app.retriever import Retriever

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
args = ap.parse_args()
retr, backend = Retriever(), get_backend()
blocked = total = 0
with open(args.out, "w", encoding="utf-8") as out:
    for line in open(os.path.join(ROOT, "data", "eval.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        res = pipeline.run(r["case"], r["lang"], r["question"], retr, backend)
        c = res["counselling"]
        total += 1
        blocked += 1 if c["guard_blocked"] else 0
        out.write(json.dumps({"id": r["id"], "lang": r["lang"], "source": c["source"],
                              "guard_blocked": c["guard_blocked"], "text": c["text"]}, ensure_ascii=False) + "\n")
print("backend=%s items=%d guard_blocked=%d" % (backend.name, total, blocked))
