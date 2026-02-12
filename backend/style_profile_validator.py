"""Style profile validator using Pydantic."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

import sys
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from schemas.style_profile import StyleProfile, StyleProfileWrapper


def load_style_profile(file_path: Path | str) -> StyleProfile:
    """Load and validate a style profile from JSON file.

    Args:
        file_path: Path to JSON file containing style profile

    Returns:
        Validated StyleProfile instance

    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If JSON is invalid
        ValidationError: If profile doesn't match schema
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Style profile not found: {path}")

    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    # Handle both wrapped and unwrapped formats
    if "style_profile" in data:
        wrapper = StyleProfileWrapper.model_validate(data)
        return wrapper.style_profile
    else:
        return StyleProfile.model_validate(data)


def validate_style_profile(data: dict) -> tuple[bool, StyleProfile | None, str]:
    """Validate style profile data.

    Args:
        data: Dictionary containing style profile data

    Returns:
        Tuple of (is_valid, profile_or_none, error_message)
    """
    try:
        if "style_profile" in data:
            wrapper = StyleProfileWrapper.model_validate(data)
            profile = wrapper.style_profile
        else:
            profile = StyleProfile.model_validate(data)
        return True, profile, ""
    except ValidationError as e:
        errors = "; ".join(
            f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
            for err in e.errors()
        )
        return False, None, f"Validation failed: {errors}"
    except Exception as e:
        return False, None, f"Unexpected error: {str(e)}"


def get_canonical_profile() -> StyleProfile:
    """Get the canonical style profile.

    Returns:
        Validated canonical StyleProfile
    """
    profile_path = Path(__file__).parent.parent / "data" / "profiles" / "style_rules.json"
    return load_style_profile(profile_path)
