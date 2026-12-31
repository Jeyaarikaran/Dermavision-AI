import sys
import os
from pathlib import Path

# Configure Windows DLL directories and OpenMP before any C-extensions load
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
if sys.platform == "win32":
    for p in [
        os.path.join(getattr(sys, "base_exec_prefix", sys.prefix), "Library", "bin"),
        os.path.join(sys.prefix, "Lib", "site-packages", "torch", "lib"),
    ]:
        if os.path.exists(p):
            try:
                os.add_dll_directory(p)
            except Exception:
                pass
try:
    import torch
except Exception:
    pass

# Automatically ensure project root and src/ are in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_DIR = PROJECT_ROOT / "src"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import logging
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.core.config import settings
from backend.app.api.router import api_router
from backend.app.api.routes.health import health_check as liveness_handler, readiness_check as readiness_handler

_api_logger = logging.getLogger("dermavision.api")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="DermaVision AI V17 Dermatology Classification & Explainability Research API",
    version="0.17.0",
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        req_id = f"err_{uuid.uuid4().hex[:12]}"
        _api_logger.exception(f"[API] Unhandled exception ({req_id}) on {request.method} {request.url.path}")
        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error.", "request_id": req_id},
        )
        response.headers["X-Request-ID"] = req_id

    if "X-Request-ID" not in response.headers:
        response.headers["X-Request-ID"] = f"req_{uuid.uuid4().hex[:12]}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


# Register CORSMiddleware LAST so it is outermost and attaches CORS headers even on 500 JSON responses
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Cache-Control", "Pragma"],
    expose_headers=["X-Request-ID", "X-Image-SHA256"],
)


app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["Health"])
def root_health():
    return liveness_handler()


@app.get("/ready", tags=["Health"])
def root_ready():
    return readiness_handler()


@app.get("/")
def root():
    return {
        "message": "Welcome to DermaVision AI V17 API",
        "docs": "/docs",
        "health": "/health",
        "ready": "/ready",
        "api_v1_health": f"{settings.API_V1_STR}/health",
        "api_v1_ready": f"{settings.API_V1_STR}/ready",
    }
