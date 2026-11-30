"""LishoBora AI HTTP service (FastAPI).

Endpoints: GET /, /healthz, /readyz, /v1/version, /v1/danger-signs, POST /v1/assess
Configuration by environment variables, see .env.example.
Privacy: request bodies are never logged. Only request id, path, status,
duration, language and referral level are written to the log.
"""
import hmac
import json
import logging
import os
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal

from rules import config as C
from rules.classify import InputError
from . import pipeline
from .llm import get_backend
from .retriever import Retriever

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
log = logging.getLogger("lishobora")
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(message)s")

STATE = {}


def _api_keys():
    return [k.strip() for k in os.environ.get("LISHOBORA_API_KEYS", "").split(",") if k.strip()]


@asynccontextmanager
async def lifespan(app):
    STATE["retriever"] = Retriever()
    STATE["backend"] = get_backend()
    log.info(json.dumps({"event": "startup", "engine": C.ENGINE_VERSION,
                         "llm_backend": STATE["backend"].name,
                         "auth_required": bool(_api_keys())}))
    yield


app = FastAPI(title="LishoBora AI", version=C.ENGINE_VERSION, lifespan=lifespan,
              docs_url="/docs" if os.environ.get("ENABLE_DOCS", "1") == "1" else None, redoc_url=None)

origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type", "X-API-Key"])

_hits = defaultdict(deque)


def rate_limited(ip):
    limit = int(os.environ.get("RATE_LIMIT_PER_MIN", "60"))
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


@app.middleware("http")
async def middleware(request: Request, call_next):
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    t0 = time.time()
    if request.url.path.startswith("/v1/") and rate_limited(request.client.host if request.client else "?"):
        resp = JSONResponse({"detail": "Too many requests"}, status_code=429)
    else:
        resp = await call_next(request)
    resp.headers["X-Request-ID"] = rid
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    log.info(json.dumps({"event": "request", "id": rid, "method": request.method,
                         "path": request.url.path, "status": resp.status_code,
                         "ms": int((time.time() - t0) * 1000)}))
    return resp


def require_key(x_api_key: Optional[str] = Header(default=None)):
    keys = _api_keys()
    if not keys:
        return
    if not x_api_key or not any(hmac.compare_digest(x_api_key, k) for k in keys):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class AssessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age_months: float = Field(ge=0, le=59.99)
    sex: Literal["M", "F"]
    weight_kg: float = Field(ge=1, le=30)
    height_cm: float = Field(ge=40, le=125)
    muac_cm: Optional[float] = Field(default=None, ge=5, le=25)
    oedema: bool = False
    appetite: Literal["good", "poor"] = "good"
    danger_signs: List[str] = Field(default_factory=list, max_length=12)
    measured_standing: Optional[bool] = None
    lang: Literal["en", "sw"] = "en"
    question: Optional[str] = Field(default=None, max_length=300)

    @field_validator("danger_signs")
    @classmethod
    def known_signs(cls, v):
        for s in v:
            if s not in C.DANGER_SIGNS:
                raise ValueError("unknown danger sign: %s" % s)
        return v


@app.exception_handler(InputError)
async def input_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    ok = "retriever" in STATE
    try:
        from rules.classify import assess
        assess(24, "M", 12.5, 87.0)
    except Exception:
        ok = False
    return JSONResponse({"ready": ok}, status_code=200 if ok else 503)


@app.get("/v1/version")
def version():
    return {"engine_version": C.ENGINE_VERSION, "protocol_reference": C.PROTOCOL_REFERENCE,
            "llm_backend": STATE["backend"].name if "backend" in STATE else "none"}


@app.get("/v1/danger-signs")
def danger_signs():
    return [{"code": k, "en": v[0], "sw": v[1]} for k, v in C.DANGER_SIGNS.items() if k != "unspecified"]


@app.post("/v1/assess", dependencies=[Depends(require_key)])
def assess_endpoint(req: AssessRequest):
    payload = req.model_dump(exclude={"lang", "question"})
    out = pipeline.run(payload, req.lang, req.question, STATE["retriever"], STATE["backend"])
    log.info(json.dumps({"event": "assess", "lang": req.lang, "referral": out["referral_level"],
                         "source": out["counselling"]["source"], "question_category": out["question_category"]}))
    return out


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC), name="static")
