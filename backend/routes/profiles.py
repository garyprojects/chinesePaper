"""API routes for style profile management."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from backend.excel_to_json import excel_to_json, extract_few_shot_examples
from backend.style_profile_validator import (
    get_canonical_profile,
    load_style_profile,
    validate_style_profile,
)

router = APIRouter(prefix="/profiles", tags=["profiles"])

PROFILES_DIR = Path(__file__).parent.parent.parent / "data" / "profiles"
EXAMPLES_DIR = Path(__file__).parent.parent.parent / "data" / "examples"


@router.get("/")
def list_profiles() -> dict[str, list[str]]:
    """List available style profiles."""
    profiles = []
    if PROFILES_DIR.exists():
        for f in PROFILES_DIR.glob("*.json"):
            profiles.append(f.stem)
    return {"profiles": profiles}


@router.get("/canonical")
def get_canonical() -> dict:
    """Get the canonical style profile."""
    try:
        profile = get_canonical_profile()
        return {"status": "ok", "profile": profile.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load canonical profile: {str(e)}")


@router.get("/{profile_name}")
def get_profile(profile_name: str) -> dict:
    """Get a specific style profile by name."""
    profile_path = PROFILES_DIR / f"{profile_name}.json"
    if not profile_path.exists():
        raise HTTPException(status_code=404, detail=f"Profile '{profile_name}' not found")
    
    try:
        profile = load_style_profile(profile_path)
        return {"status": "ok", "profile": profile.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load profile: {str(e)}")


@router.post("/import")
async def import_excel(file: UploadFile = File(...)) -> dict:
    """Import style profile from Excel file."""
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="File must be Excel (.xlsx or .xls)")
    
    # Save uploaded file temporarily
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = PROFILES_DIR / f"temp_{file.filename}"
    
    try:
        with temp_path.open("wb") as f:
            content = await file.read()
            f.write(content)
        
        # Convert Excel to JSON
        output_path = PROFILES_DIR / f"{Path(file.filename).stem}.json"
        profile_data = excel_to_json(temp_path, output_path)
        
        # Extract examples
        EXAMPLES_DIR.mkdir(parents=True, exist_ok=True)
        examples = extract_few_shot_examples(temp_path, EXAMPLES_DIR)
        
        # Clean up temp file
        temp_path.unlink()
        
        return {
            "status": "ok",
            "message": f"Profile imported as '{output_path.stem}'",
            "profile": profile_data,
            "examples_extracted": len(examples),
        }
    except Exception as e:
        if temp_path.exists():
            temp_path.unlink()
        raise HTTPException(status_code=400, detail=f"Import failed: {str(e)}")


@router.post("/validate")
async def validate_profile(file: UploadFile = File(...)) -> dict:
    """Validate a style profile JSON file."""
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="File must be JSON")
    
    try:
        content = await file.read()
        data = json.loads(content.decode("utf-8"))
        
        is_valid, profile, error_msg = validate_style_profile(data)
        
        if is_valid:
            return {
                "status": "ok",
                "valid": True,
                "profile_id": profile.id if profile else None,
                "profile_name": profile.name if profile else None,
            }
        else:
            return {
                "status": "error",
                "valid": False,
                "error": error_msg,
            }
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {str(e)}")
