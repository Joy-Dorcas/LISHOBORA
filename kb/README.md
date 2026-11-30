# Knowledge base

kb/seed/passages.jsonl holds short passages written by the team in plain English and Kiswahili from
standard WHO and Kenya feeding messages. Every passage has review_status needs_review: a nutrition
professional must verify the English and a Kiswahili speaker the Kiswahili before release.

To extend with the official documents, download them yourself into kb/raw/ (not stored in git):
  - Kenya MoH Basic Paediatric Protocols (latest edition)
  - Kenya Integrated Management of Acute Malnutrition (IMAM) guideline
  - Kenya Maternal, Infant and Young Child Nutrition (MIYCN) guidance
  - WHO Pocket Book of Hospital Care for Children
Then run: python tools/ingest_kb.py   (chunks text and PDF files into kb/index/chunks.jsonl)
Respect each document's copyright terms. Prefer short paraphrased passages with page references.
