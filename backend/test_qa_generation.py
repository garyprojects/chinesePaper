"""Test script for Q&A generation module."""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.qa_prompt_builder import QAPromptBuilder
from schemas.qa_output import QAItem, QASet


def test_prompt_builder():
    """Test prompt builder."""
    print("Testing QAPromptBuilder...")
    
    builder = QAPromptBuilder()
    
    sample_passage = (
        "昔者莊周夢為胡蝶，栩栩然胡蝶也，自喻適志與！不知周也。"
        "俄然覺，則蘧蘧然周也。不知周之夢為胡蝶與，胡蝶之夢為周與？"
        "周與胡蝶，則必有分矣。此之謂物化。"
    )
    
    prompt = builder.build_prompt(passage=sample_passage, question_count=12)
    
    print(f"  Prompt length: {len(prompt)} chars")
    print(f"  Contains passage: {'段落原文' in prompt}")
    print(f"  Contains style rules: {'題目要求' in prompt}")
    print(f"  Contains distribution: {'題目分布' in prompt}")
    print(f"  Contains output schema: {'輸出格式' in prompt}")
    print(f"  Mentions question count: {'12' in prompt}")
    
    assert len(prompt) > 500, "Prompt should be substantial"
    assert sample_passage in prompt, "Prompt should contain passage"
    assert "12" in prompt, "Prompt should mention question count"
    
    print("  ✓ Prompt builder test passed\n")


def test_qa_schema():
    """Test Q&A schema validation."""
    print("Testing Q&A schema...")
    
    # Test valid QAItem
    valid_item = QAItem(
        id=1,
        type="內容理解（直接取材）",
        question="問題 1：從文中哪裡可見莊周夢為胡蝶？ [2分]",
        answer="「昔者莊周夢為胡蝶」可見莊周夢為胡蝶。[1]",
        marks=2,
    )
    
    print(f"  Valid item: ID={valid_item.id}, Type={valid_item.type}, Marks={valid_item.marks}")
    assert valid_item.id == 1
    assert valid_item.marks == 2
    print("  ✓ Valid item test passed\n")
    
    # Test MCQ item
    mcq_item = QAItem(
        id=2,
        type="MCQ on particle usage or meaning",
        question="問題 2：下面句子中，哪個「之」的用法不同？ [1分]",
        options=["A: 周之夢", "B: 胡蝶之夢", "C: 物化之", "D: 此之謂"],
        answer="C",
        marks=1,
    )
    
    print(f"  MCQ item: Options={len(mcq_item.options)}, Answer={mcq_item.answer}")
    assert mcq_item.options is not None
    assert len(mcq_item.options) == 4
    assert mcq_item.answer == "C"
    print("  ✓ MCQ item test passed\n")
    
    # Test QASet (need at least 10 items)
    test_items = [valid_item, mcq_item]
    # Add more items to meet minimum requirement
    for i in range(3, 11):
        test_items.append(
            QAItem(
                id=i,
                type="詞語解釋（劃線字詞）",
                question=f"問題 {i}：解釋劃線詞語的意思。 [1分]",
                answer="解釋內容。[1]",
                marks=1,
            )
        )
    
    qa_set = QASet(
        items=test_items,
        passage="測試段落",
    )
    
    print(f"  QASet: {len(qa_set.items)} items, Total marks={qa_set.calculate_total_marks()}")
    assert len(qa_set.items) == 10
    assert qa_set.calculate_total_marks() > 0
    print("  ✓ QASet test passed\n")


def test_few_shot_examples():
    """Test few-shot examples loading."""
    print("Testing few-shot examples loading...")
    
    builder = QAPromptBuilder()
    
    # Test loading examples (may be empty if no files exist)
    examples = builder.load_few_shot_examples("內容理解（直接取材）", max_examples=3)
    print(f"  Loaded {len(examples)} examples for '內容理解（直接取材）'")
    print("  ✓ Few-shot examples test passed (empty is OK)\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Q&A Generation Module Tests")
    print("=" * 60 + "\n")
    
    try:
        test_prompt_builder()
        test_qa_schema()
        test_few_shot_examples()
        
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        print("\nNote: Full generation test requires Ollama to be running.")
        print("      Use test_api_generate_qa.py to test the full pipeline.")
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
