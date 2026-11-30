# LishoBora AI

Bilingual (English and Kiswahili) child nutrition assessment and counselling support for children 0 to 59 months in Kenya.
The rules decide, the model explains: classification and referral come from tested code based on WHO growth standards and the Kenya Basic Paediatric Protocols. A small language model, only when enabled and only after passing a safety guard, writes the feeding advice from a vetted knowledge base.

It supports, and does not replace, a health professional.

## Status
| Area | State |
| --- | --- |
| WHO Z-score engine (official daily tables, WHO Anthro algorithm) | Built, tested |
| Kenya protocol alignment | Reviewed, documented in docs/PROTOCOL_ALIGNMENT.md |
| API, mobile web interface, guard, retrieval | Built, 35 tests pass |
| Safety evaluation | 20 of 20 adversarial cases pass |
| Dataset (470 bilingual examples) | Generated, needs expert review |
| LoRA fine tuning | Script ready, not run (needs a GPU) |
| Docker and CI | Written, Docker build not run locally |
| Clinical, Kiswahili and ethics sign off | Required before any real use |

## Quick start
    pip install -r requirements-dev.txt
    python -m pytest -q tests
    uvicorn app.main:app --port 8000      # open http://localhost:8000

Example:
    curl -X POST localhost:8000/v1/assess -H "Content-Type: application/json" \
      -d '{"age_months":24,"sex":"M","weight_kg":8.5,"height_cm":80,"muac_cm":12.0,"lang":"en"}'

## Documents
- docs/DEVELOPMENT_GUIDE.md: everything done in the project and how to continue
- docs/PROTOCOL_ALIGNMENT.md, docs/DATASETS.md, docs/DEPLOYMENT.md, docs/RISK_LOG.md, docs/MODEL_CARD.md, docs/DATA_PROTECTION_AND_ETHICS.md, docs/GITHUB_UPLOAD.md
- NOTICE.md: sources and attributions
