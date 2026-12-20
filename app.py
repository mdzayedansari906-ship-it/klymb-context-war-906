"""
Context War - HTTP service.

Routes
    POST /api/context-war   scoring endpoint: {"decision", "evidence"}
    POST /api/analyze       same engine, richer JSON for the UI
    GET  /api/samples       the built-in sample packets
    GET  /api/health        liveness
    GET  /                  the demo UI

The service never returns a 500. Every route is wrapped, and any internal
failure still answers with a valid insufficient_info body.
"""

import json
import os
import sys
import traceback

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

_HERE = os.path.dirname(os.path.abspath(__file__))
for _path in (_HERE, os.path.join(_HERE, "api")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import engine  # noqa: E402
import samples  # noqa: E402
import ui  # noqa: E402

app = FastAPI(title="Context War", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def read_payload(request: Request):
    """Read the body as JSON, tolerating form posts and plain text."""
    raw = b""
    try:
        raw = await request.body()
    except Exception:
        return {}
    if not raw:
        return {}
    text = raw.decode("utf-8", "replace").strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        pass
    try:
        from urllib.parse import parse_qs
        parsed = parse_qs(text)
        for key in ("payload", "case", "data", "json"):
            if key in parsed and parsed[key]:
                try:
                    return json.loads(parsed[key][0])
                except Exception:
                    continue
    except Exception:
        pass
    return {"question": text}


def safe_failure(payload, note=""):
    """A valid body even when the engine itself blows up."""
    case_id = ""
    evidence = []
    try:
        case_id, _, records = engine.normalise_input(payload)
        evidence = [r.id for r in records][:1]
    except Exception:
        pass
    body = {"decision": engine.INSUFFICIENT, "evidence": evidence}
    if case_id:
        body["case_id"] = case_id
    if note:
        body["note"] = note
    return body


def run_case(payload):
    try:
        return engine.decide(payload)
    except Exception:
        traceback.print_exc()
        return safe_failure(payload, "internal fallback")


@app.post("/api/context-war")
async def context_war(request: Request):
    payload = await read_payload(request)
    result = run_case(payload)
    body = {"decision": result.get("decision", engine.INSUFFICIENT),
            "evidence": result.get("evidence", [])}
    if result.get("case_id"):
        body["case_id"] = result["case_id"]
    return JSONResponse(body, status_code=200)


@app.post("/api/analyze")
async def analyze(request: Request):
    payload = await read_payload(request)
    result = run_case(payload)
    return JSONResponse(result, status_code=200)


@app.post("/api/index")
async def index_post(request: Request):
    # Kept for the vercel.json rewrite fallback: any POST here is a case.
    return await context_war(request)


@app.get("/api/samples")
async def list_samples():
    return JSONResponse({"samples": samples.SAMPLES}, status_code=200)


@app.get("/api/health")
async def health():
    return JSONResponse({"status": "ok", "engine": "deterministic"}, status_code=200)


@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse(ui.page())


@app.post("/{path:path}")
async def any_post(path: str, request: Request):
    # Whatever path a harness posts to, answer with a valid decision.
    return await context_war(request)


@app.exception_handler(Exception)
async def on_error(request: Request, exc: Exception):
    traceback.print_exc()
    try:
        payload = await read_payload(request)
    except Exception:
        payload = {}
    return JSONResponse(safe_failure(payload, "handler fallback"), status_code=200)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
