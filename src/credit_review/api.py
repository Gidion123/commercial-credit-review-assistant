"""Local, read-only review API. Never accept documents from clients."""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .service import Selection, analyze, load_cases

app = FastAPI(
    title="Commercial Credit Review",
    version="3.1.0",
    description="Synthetic packets only. See /ready for service mode.",
)
logger = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def limited(request: Request, call_next):
    """Reject large or streamed selections before parsing a request body."""
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if (
            not size.isdigit()
            or len(size) > 5
            or int(size) > 1024
            or "transfer-encoding" in request.headers
        ):
            return JSONResponse({"detail": "Expected a small JSON selection"}, 413)
    return await call_next(request)


@app.get("/")
def index():
    """List the local endpoints and running service version."""
    return {
        "service": app.title,
        "demo": "Run the Streamlit entry point",
        "docs": "/docs",
        "version": app.version,
    }


@app.get("/health")
def health():
    """Report process health without loading case data."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Check that the case manifest can be read without invoking a model."""
    try:
        return {"mode": "rules", "packets": len(load_cases()), "live_model": False}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Evidence unavailable") from exc


@app.post("/api/analyze")
def handle(query: Selection):
    """Run the selected synthetic review and map unavailable evidence to HTTP 503."""
    try:
        result = analyze(query)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Review unavailable") from exc
    logger.info("release=3.1.0 mode=rules drill=%s ms=%s", bool(result["fallback"]), result["ms"])
    return result
