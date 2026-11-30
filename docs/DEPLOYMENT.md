# Deployment guide

## Run locally
    pip install -r requirements-dev.txt
    python -m pytest -q tests
    uvicorn app.main:app --port 8000
Open http://localhost:8000

## Container
    cp .env.example .env     # edit keys
    docker compose up --build
The Docker build was not run in the environment that produced this repository. CI builds it on every push.

## Configuration (environment variables)
| Variable | Meaning | Default |
| --- | --- | --- |
| LISHOBORA_API_KEYS | comma separated access keys, empty means open | empty |
| ALLOWED_ORIGINS | allowed browser origins for cross site calls | empty |
| RATE_LIMIT_PER_MIN | requests per minute per client address | 60 |
| LOG_LEVEL | log level | INFO |
| ENABLE_DOCS | 1 shows /docs, 0 hides it | 1 |
| LLM_BACKEND | none or hf | none |
| LLM_MODEL_PATH, LLM_ADAPTER_PATH | local model and LoRA adapter for hf | empty |

## Production checklist
1. HTTPS through a reverse proxy (Caddy, Nginx or a cloud load balancer). Do not expose port 8000 directly.
2. Set LISHOBORA_API_KEYS and ENABLE_DOCS=0.
3. Keep LLM_BACKEND=none until the model has passed the evaluation in the development guide.
4. The rate limiter is in memory and per instance. Behind several instances, rate limit at the proxy.
5. The service stores nothing and does not log request bodies. Keep it that way. Check proxy logs too.
6. Monitor /readyz. The image health check uses it.
7. Clinical sign off, Kiswahili review and ethics approval complete before real use.

## Enabling the language model
    pip install torch transformers peft
    LLM_BACKEND=hf LLM_MODEL_PATH=google/gemma-3-1b-it LLM_ADAPTER_PATH=train/adapter
The container image does not include these libraries. Build a separate image for the model service. Any guard failure falls back to knowledge base text.

## Rollback
Pin images by version tag. To roll back, deploy the previous tag. The rule engine version is returned by /v1/version.
