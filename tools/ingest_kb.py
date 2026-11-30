"""Chunk .txt, .md and .pdf files in kb/raw into kb/index/chunks.jsonl.

Usage: python tools/ingest_kb.py [--size 120] [--lang en]
PDF text needs the optional package pypdf (pip install pypdf).
Chunks carry file name and page for citation. All chunks start as review_status needs_review.
"""
import argparse
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kb")


def pages(path):
    if path.lower().endswith(".pdf"):
        from pypdf import PdfReader
        for i, pg in enumerate(PdfReader(path).pages, 1):
            yield i, pg.extract_text() or ""
    else:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            yield 1, fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=120, help="words per chunk")
    ap.add_argument("--lang", default="en")
    args = ap.parse_args()
    raw = os.path.join(ROOT, "raw")
    out_dir = os.path.join(ROOT, "index")
    os.makedirs(out_dir, exist_ok=True)
    n = 0
    with open(os.path.join(out_dir, "chunks.jsonl"), "w", encoding="utf-8") as out:
        for name in sorted(os.listdir(raw)):
            if not name.lower().endswith((".txt", ".md", ".pdf")):
                continue
            for page, text in pages(os.path.join(raw, name)):
                words = re.sub(r"\s+", " ", text).split(" ")
                for i in range(0, len(words), args.size):
                    chunk = " ".join(words[i:i + args.size]).strip()
                    if len(chunk) < 40:
                        continue
                    n += 1
                    out.write(json.dumps({"id": "%s_p%d_%d" % (name, page, i), "lang": args.lang,
                                          "text": chunk, "source": "%s p.%d" % (name, page),
                                          "tags": ["all"], "age_min": 0, "age_max": 59.99,
                                          "review_status": "needs_review"}, ensure_ascii=False) + "\n")
    print("wrote", n, "chunks")


if __name__ == "__main__":
    main()
