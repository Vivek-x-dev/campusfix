"""CampusFix FastAPI entry — wires AI pipeline to HTTP (API checklist)."""
from __future__ import annotations
import os
import time
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routes import incidents, admin, users

app = FastAPI(title="CampusFix AI", version="1.0.0",
              description="Snap-to-report campus safety triage: vision + risk + dedup.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_static_env = os.getenv("STATIC_DIR", "").strip()
_static_dir = Path(_static_env).resolve() if _static_env else (Path(__file__).resolve().parents[2] / "static")
_index_file = _static_dir / "index.html"
_has_static = _static_dir.is_dir() and _index_file.is_file()


@app.middleware("http")
async def _timing(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    resp.headers["X-Inference-Time-Ms"] = f"{(time.perf_counter()-t0)*1000:.1f}"
    return resp


@app.get("/")
async def root():
    if _has_static:
        return FileResponse(_index_file)
    return {"service": "CampusFix AI", "docs": "/docs",
            "endpoints": ["POST /ai/analyze", "POST /ai/duplicate-check",
                          "POST /incidents", "GET /ai/insights", "POST /ai/query"]}


@app.get("/health")
async def health():
    return {"ok": True}


app.include_router(incidents.router, tags=["incidents"])
app.include_router(admin.router, tags=["admin"])
app.include_router(users.router, tags=["users"])

if _has_static:
    _assets_dir = _static_dir / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def _spa_fallback(full_path: str):
        if full_path.split("/", 1)[0] in {"ai", "incidents", "admin", "users", "api"}:
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (_static_dir / full_path).resolve()
        if candidate != _static_dir and _static_dir in candidate.parents and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_index_file)
