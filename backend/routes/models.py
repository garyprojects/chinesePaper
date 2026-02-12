"""API routes for Ollama model selection."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/models", tags=["models"])

# Resolve to absolute path so it works regardless of process cwd
MODELS_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "models.json"


@router.get("/")
def get_models_profile() -> dict:
    """Load and return the models profile (available Ollama models)."""
    if not MODELS_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Models profile not found. Create data/models.json with models list.",
        )
    try:
        with open(MODELS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Invalid models profile JSON: {e}",
        )
    return {
        "ollama_host": data.get("ollama_host", "http://localhost:11434"),
        "default_model": data.get("default_model", "qwen3:8b"),
        "models": data.get("models", []),
    }
