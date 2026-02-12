from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.routes import models, passage_fitting, profiles, qa_generation, qa_validation

APP_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = APP_ROOT.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


app = FastAPI(title="Chinese Papers Q&A Generator", version="0.1.0")

# Include routers
app.include_router(profiles.router)
app.include_router(models.router)
app.include_router(passage_fitting.router)
app.include_router(qa_generation.router)
app.include_router(qa_validation.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/favicon.ico")
def favicon() -> Response:
    """Return empty favicon to prevent 404 errors."""
    return Response(status_code=204)  # No Content - browser will use default


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

