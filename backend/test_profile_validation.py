"""Test script to validate the canonical style profile."""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.style_profile_validator import get_canonical_profile, load_style_profile

if __name__ == "__main__":
    profile_path = Path(__file__).parent.parent / "data" / "profiles" / "style_rules.json"
    print(f"Loading profile from: {profile_path}")
    
    try:
        profile = load_style_profile(profile_path)
        print(f"✓ Profile loaded successfully")
        print(f"  ID: {profile.id}")
        print(f"  Name: {profile.name}")
        print(f"  Version: {profile.version}")
        print(f"  Question types: {len(profile.question_types)}")
        print(f"  Default question count: {profile.question_blueprint.default_question_count}")
        print(f"  Distribution items: {len(profile.question_blueprint.distribution)}")
        print("\n✓ Validation passed!")
    except Exception as e:
        print(f"✗ Validation failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
