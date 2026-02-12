"""Test script for passage fitting module."""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.passage_fitter import PassageFitter


def test_normalization():
    """Test text normalization."""
    print("Testing text normalization...")
    fitter = PassageFitter()
    
    test_cases = [
        ("這  是   測試\n\n文字", "這是 測試 文字"),
        ("  前後空格  ", "前後空格"),
        ("多行\n\n\n文字", "多行 文字"),
    ]
    
    for original, expected_pattern in test_cases:
        normalized = fitter.normalize_text(original)
        print(f"  Original: {repr(original)}")
        print(f"  Normalized: {repr(normalized)}")
        assert "  " not in normalized, "Should not have double spaces"
        assert normalized.strip() == normalized, "Should be trimmed"
        print("  ✓ Passed\n")


def test_character_counting():
    """Test character counting."""
    print("Testing character counting...")
    fitter = PassageFitter()
    
    test_text = "這是測試文字。"
    count = fitter.count_chars(test_text)
    print(f"  Text: {test_text}")
    print(f"  Count: {count}")
    assert count == 7, f"Expected 7, got {count}"
    print("  ✓ Passed\n")


def test_sentence_segmentation():
    """Test sentence segmentation."""
    print("Testing sentence segmentation...")
    fitter = PassageFitter()
    
    test_text = "這是第一句。這是第二句！這是第三句？"
    sentences = fitter.segment_sentences(test_text)
    print(f"  Text: {test_text}")
    print(f"  Sentences: {len(sentences)}")
    for i, (sent, pos) in enumerate(sentences):
        print(f"    {i+1}. [{pos}] {sent}")
    assert len(sentences) == 3, f"Expected 3 sentences, got {len(sentences)}"
    print("  ✓ Passed\n")


def test_heuristic_crop():
    """Test heuristic cropping."""
    print("Testing heuristic cropping...")
    fitter = PassageFitter(target_chars=200, range_chars=(180, 220))
    
    # Test case 1: Already in range
    text_in_range = "這" * 200
    fitted, method, notes = fitter.heuristic_crop(text_in_range)
    print(f"  Case 1: Already in range ({fitter.count_chars(text_in_range)} chars)")
    print(f"    Method: {method.value}")
    print(f"    Notes: {notes}")
    assert method.value == "accept_short", "Should accept as-is"
    print("  ✓ Passed\n")
    
    # Test case 2: Slightly over (200-240)
    text_over = "這" * 230 + "。"
    fitted, method, notes = fitter.heuristic_crop(text_over)
    print(f"  Case 2: Slightly over ({fitter.count_chars(text_over)} chars)")
    print(f"    Fitted: {fitter.count_chars(fitted)} chars")
    print(f"    Method: {method.value}")
    assert method.value in ("heuristic", "accept_short"), "Should use heuristic"
    print("  ✓ Passed\n")
    
    # Test case 3: Too short
    text_short = "這是短文字。"
    fitted, method, notes = fitter.heuristic_crop(text_short)
    print(f"  Case 3: Too short ({fitter.count_chars(text_short)} chars)")
    print(f"    Method: {method.value}")
    print(f"    Notes: {notes}")
    assert method.value == "accept_short", "Should accept short"
    print("  ✓ Passed\n")


def test_quality_check():
    """Test quality checks."""
    print("Testing quality checks...")
    fitter = PassageFitter()
    
    original = "這是完整的句子。這也是完整的句子。"
    fitted_good = "這是完整的句子。這也是完整的句子。"
    fitted_bad = "這是完整的句子。這也是"
    
    is_valid, warnings = fitter.quality_check(original, fitted_good)
    print(f"  Good fit: valid={is_valid}, warnings={len(warnings)}")
    assert is_valid, "Good fit should be valid"
    print("  ✓ Passed\n")
    
    is_valid, warnings = fitter.quality_check(original, fitted_bad)
    print(f"  Bad fit: valid={is_valid}, warnings={len(warnings)}")
    print(f"    Warnings: {warnings}")
    print("  ✓ Passed\n")


def test_full_pipeline():
    """Test full fitting pipeline."""
    print("Testing full pipeline...")
    fitter = PassageFitter(target_chars=200, range_chars=(180, 220))
    
    # Sample classical Chinese passage (longer than 200 chars)
    original = """
    昔者莊周夢為胡蝶，栩栩然胡蝶也，自喻適志與！不知周也。
    俄然覺，則蘧蘧然周也。不知周之夢為胡蝶與，胡蝶之夢為周與？
    周與胡蝶，則必有分矣。此之謂物化。
    夫大塊載我以形，勞我以生，佚我以老，息我以死。
    故善吾生者，乃所以善吾死也。
    """ * 3  # Repeat to make it longer
    
    result = fitter.fit_passage(original, register_hint="classical")
    
    print(f"  Original: {result['original_char_count']} chars")
    print(f"  Fitted: {result['char_count']} chars")
    print(f"  Method: {result['method_used']}")
    print(f"  Valid: {result['is_valid']}")
    print(f"  Notes: {result['notes']}")
    if result['warnings']:
        print(f"  Warnings: {result['warnings']}")
    
    assert result['char_count'] > 0, "Should have characters"
    assert result['method_used'] in ("heuristic", "llm", "accept_short", "expand"), "Valid method"
    print("  ✓ Passed\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Passage Fitting Module Tests")
    print("=" * 60 + "\n")
    
    try:
        test_normalization()
        test_character_counting()
        test_sentence_segmentation()
        test_heuristic_crop()
        test_quality_check()
        test_full_pipeline()
        
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
