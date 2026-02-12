"""Test API endpoint for passage fitting."""

import json
import sys
from pathlib import Path

import requests

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

BASE_URL = "http://127.0.0.1:8000"


def test_fit_passage():
    """Test POST /fit_passage endpoint."""
    print("Testing POST /fit_passage endpoint...")
    
    # Sample classical Chinese passage
    original_text = (
        "昔者莊周夢為胡蝶，栩栩然胡蝶也，自喻適志與！不知周也。"
        "俄然覺，則蘧蘧然周也。不知周之夢為胡蝶與，胡蝶之夢為周與？"
        "周與胡蝶，則必有分矣。此之謂物化。"
        "夫大塊載我以形，勞我以生，佚我以老，息我以死。"
        "故善吾生者，乃所以善吾死也。"
    ) * 2  # Repeat to make it longer
    
    payload = {
        "original_text": original_text,
        "target_range": [180, 220],
        "allow_llm_compress": False,
        "register_hint": "classical",
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/fit_passage/",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        
        result = response.json()
        
        print(f"  ✓ Status: {response.status_code}")
        print(f"  Original: {result['original_char_count']} chars")
        print(f"  Fitted: {result['char_count']} chars")
        print(f"  Method: {result['method_used']}")
        print(f"  Valid: {result['is_valid']}")
        print(f"  Notes: {result['notes'][:2]}...")  # Show first 2 notes
        if result['warnings']:
            print(f"  Warnings: {result['warnings']}")
        
        assert result['char_count'] > 0, "Should have characters"
        assert result['method_used'] in ("heuristic", "llm", "accept_short", "expand"), "Valid method"
        assert 'fitted_passage' in result, "Should have fitted_passage"
        
        print("\n  ✓ API test passed!")
        return True
        
    except requests.exceptions.ConnectionError:
        print("  ✗ Could not connect to server. Is it running?")
        print("    Start with: .\\.venv\\Scripts\\python -m uvicorn backend.main:app")
        return False
    except Exception as e:
        print(f"  ✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("API Endpoint Test: POST /fit_passage")
    print("=" * 60 + "\n")
    
    success = test_fit_passage()
    
    if success:
        print("\n" + "=" * 60)
        print("API test completed successfully! ✓")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("API test failed. Check server is running.")
        print("=" * 60)
        sys.exit(1)
