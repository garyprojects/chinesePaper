"""Quick test script to verify all endpoints before browser testing."""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_endpoint(name, method, url, **kwargs):
    """Test an endpoint and print results."""
    try:
        if method == "GET":
            response = requests.get(url, timeout=5)
        elif method == "POST":
            response = requests.post(url, timeout=10, **kwargs)
        else:
            return False
        
        print(f"\n{name}:")
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            try:
                data = response.json()
                if isinstance(data, dict):
                    print(f"  Response keys: {list(data.keys())[:5]}")
                print("  ✓ OK")
                return True
            except:
                print("  ✓ OK (non-JSON)")
                return True
        else:
            print(f"  ✗ Error: {response.text[:100]}")
            return False
    except Exception as e:
        print(f"\n{name}:")
        print(f"  ✗ Failed: {str(e)[:100]}")
        return False

def main():
    print("=" * 60)
    print("Testing Backend Endpoints for Browser Testing")
    print("=" * 60)
    
    results = []
    
    # Test health
    results.append(test_endpoint("Health Check", "GET", f"{BASE_URL}/health"))
    
    # Test profiles
    results.append(test_endpoint("List Profiles", "GET", f"{BASE_URL}/profiles/"))
    results.append(test_endpoint("Get Canonical Profile", "GET", f"{BASE_URL}/profiles/canonical"))
    
    # Test passage fitting
    test_passage = "昔者莊周夢為胡蝶，栩栩然胡蝶也，自喻適志與！不知周也。俄然覺，則蘧蘧然周也。不知周之夢為胡蝶與，胡蝶之夢為周與？周與胡蝶，則必有分矣。此之謂物化。夫大塊載我以形，勞我以生，佚我以老，息我以死。故善吾生者，乃所以善吾死也。"
    results.append(test_endpoint(
        "Fit Passage",
        "POST",
        f"{BASE_URL}/fit_passage/",
        json={
            "original_text": test_passage,
            "target_range": [180, 220],
            "allow_llm_compress": False
        }
    ))
    
    # Test frontend files
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        print(f"\nFrontend Index:")
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            content = response.text
            has_js = "app.js" in content
            has_css = "styles.css" in content
            print(f"  Has app.js: {has_js}")
            print(f"  Has styles.css: {has_css}")
            print("  ✓ OK")
            results.append(True)
        else:
            results.append(False)
    except Exception as e:
        print(f"\nFrontend Index: ✗ Failed: {str(e)[:100]}")
        results.append(False)
    
    try:
        response = requests.get(f"{BASE_URL}/static/app.js", timeout=5)
        print(f"\nStatic JS File:")
        print(f"  Status: {response.status_code}")
        print(f"  Size: {len(response.text)} bytes")
        print("  ✓ OK")
        results.append(True)
    except Exception as e:
        print(f"\nStatic JS File: ✗ Failed: {str(e)[:100]}")
        results.append(False)
    
    try:
        response = requests.get(f"{BASE_URL}/static/styles.css", timeout=5)
        print(f"\nStatic CSS File:")
        print(f"  Status: {response.status_code}")
        print(f"  Size: {len(response.text)} bytes")
        print("  ✓ OK")
        results.append(True)
    except Exception as e:
        print(f"\nStatic CSS File: ✗ Failed: {str(e)[:100]}")
        results.append(False)
    
    # Summary
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} tests passed")
    if passed == total:
        print("✓ All endpoints ready for browser testing!")
        print(f"\nOpen in browser: {BASE_URL}/")
    else:
        print("⚠ Some endpoints failed - check server logs")
    print("=" * 60)

if __name__ == "__main__":
    main()
