.PHONY: install test safety run docker data
install:
	pip install -r requirements-dev.txt
test:
	python -m pytest -q tests
safety:
	python eval/safety_eval.py
run:
	uvicorn app.main:app --reload --port 8000
docker:
	docker build -t lishobora-ai:0.3.0 .
data:
	python tools/build_dataset.py
