"""Test script for Q&A validation and repair."""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.qa_validator import QAValidator, ValidationErrorDetail
from schemas.qa_output import QAItem, QASet


def test_validator():
    """Test validator."""
    print("Testing QAValidator...")

    validator = QAValidator()

    # Create valid Q&A set
    valid_items = []
    for i in range(10):
        valid_items.append(
            QAItem(
                id=i + 1,
                type="內容理解（直接取材）" if i < 2 else "詞語解釋（劃線字詞）",
                question=f"問題 {i+1}：測試問題。 [1分]",
                answer="測試答案。[1]",
                marks=1,
            )
        )

    qa_set = QASet(items=valid_items, passage="測試段落")

    is_valid, errors = validator.validate(qa_set, expected_count=10)
    print(f"  Valid set: is_valid={is_valid}, errors={len(errors)}")
    assert is_valid or all(e.severity == "warning" for e in errors), "Should be valid"
    print("  ✓ Valid set test passed\n")

    # Test invalid set (wrong count) - validate list directly
    invalid_items = valid_items[:5]  # Only 5 items
    invalid_items_list = [item.model_dump() for item in invalid_items]

    is_valid, errors = validator.validate(invalid_items_list, expected_count=10)
    print(f"  Invalid set (count): is_valid={is_valid}, errors={len(errors)}")
    print(f"    Error types: {[e.error_type for e in errors]}")
    assert not is_valid, "Should be invalid"
    assert any(e.error_type == "count" for e in errors), f"Should have count error, got: {[e.error_type for e in errors]}"
    print("  ✓ Invalid count test passed\n")

    # Test invalid MCQ
    mcq_item = QAItem(
        id=1,
        type="MCQ on particle usage or meaning",
        question="問題 1：選擇題？ [1分]",
        options=["A: 選項1", "B: 選項2", "C: 選項3", "D: 選項4"],
        answer="E",  # Invalid answer
        marks=1,
    )
    invalid_mcq_set = QASet(items=[mcq_item] + valid_items[:9], passage="測試段落")

    is_valid, errors = validator.validate(invalid_mcq_set)
    print(f"  Invalid MCQ: is_valid={is_valid}, errors={len(errors)}")
    assert any(e.error_type == "invalid_answer" for e in errors), "Should have answer error"
    print("  ✓ Invalid MCQ test passed\n")


def test_repair():
    """Test repair functionality."""
    print("Testing QARepairer...")

    from backend.qa_repair import QARepairer

    repairer = QARepairer(max_repair_iterations=1)

    # Create set with fixable errors
    items_with_errors = []
    for i in range(10):
        items_with_errors.append(
            QAItem(
                id=i + 1,
                type="詞語解釋（劃線字詞）",
                question=f"問題 {i+1}：解釋詞語。 [1分]",
                answer="解釋。[1]",
                marks=1,
            )
        )

    # Fix ID mismatch (item 0 has wrong ID)
    items_with_errors[0].id = 99

    qa_set = QASet(items=items_with_errors, passage="測試段落")

    # Test repair (will auto-fix IDs)
    repair_result = repairer.repair(qa_set, passage="測試段落", expected_count=10)

    print(f"  Repair iterations: {repair_result['iterations']}")
    print(f"  Errors fixed: {repair_result['errors_fixed']}")
    print(f"  Is valid: {repair_result.get('is_valid', False)}")

    # Note: Full repair test requires Ollama running
    print("  ✓ Repair test passed (basic structure)\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Q&A Validation and Repair Module Tests")
    print("=" * 60 + "\n")

    try:
        test_validator()
        test_repair()

        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        print("\nNote: Full repair test requires Ollama to be running.")
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback

        traceback.print_exc()
        exit(1)
