"""Prompt builder for Q&A generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.style_profile_validator import get_canonical_profile


class QAPromptBuilder:
    """Build prompts for Q&A generation."""

    def __init__(self, style_profile_name: str | None = None):
        """Initialize prompt builder.

        Args:
            style_profile_name: Name of style profile to use (None = canonical)
        """
        self.style_profile = get_canonical_profile()
        self.examples_dir = Path(__file__).parent.parent / "data" / "examples"

    def load_few_shot_examples(self, question_type: str, max_examples: int = 3) -> list[dict]:
        """Load few-shot examples for a question type.

        Args:
            question_type: Question type name
            max_examples: Maximum number of examples to return

        Returns:
            List of example dictionaries
        """
        # Sanitize question type for filename
        safe_name = "".join(c if c.isalnum() or c in ("-", "_", "（", "）") else "_" for c in question_type)
        example_file = self.examples_dir / f"{safe_name}.json"

        if not example_file.exists():
            return []

        try:
            with example_file.open(encoding="utf-8") as f:
                examples = json.load(f)
                if isinstance(examples, list):
                    return examples[:max_examples]
                return []
        except Exception:
            return []

    def build_prompt(
        self,
        passage: str,
        question_count: int = 12,
        temperature: float = 0.4,
    ) -> str:
        """Build complete prompt for Q&A generation.

        Args:
            passage: Fitted passage text (~200 chars)
            question_count: Number of questions to generate (10-13)
            temperature: Temperature for generation (default 0.4)

        Returns:
            Complete prompt string
        """
        if question_count < 10 or question_count > 13:
            raise ValueError(f"question_count must be between 10 and 13, got {question_count}")

        # Build style rules summary
        style_rules = self._build_style_rules_summary()

        # Build distribution guide
        distribution = self._build_distribution_guide(question_count)

        # Build few-shot examples (sample from different types)
        examples = self._build_few_shot_examples()

        # Build output schema
        output_schema = self._build_output_schema(question_count)

        prompt = f"""你是一位專業的中文閱讀理解題目生成專家。請根據以下文言文段落，生成 **恰好 {question_count} 道** IGCSE 風格的閱讀理解題目。

## 段落原文
{passage}

## 題目要求與風格規範
{style_rules}

## 題目分布要求
{distribution}

## 輸出格式要求
{output_schema}

## 範例參考
{examples}

## 關鍵要求（必須嚴格遵守）
1. **必須生成恰好 {question_count} 道題目，不多不少** - 這是硬性要求
2. **只輸出 JSON 數組，不要任何其他文字** - 直接以 [ 開始，以 ] 結束
3. 所有題目和答案必須使用繁體中文
4. 答案必須基於段落內容，不得編造段落中沒有的信息
5. **每道題目必須包含所有必需欄位：id, type, question, answer, marks, language。其中 marks（分數）為必填，不可遺漏。**
6. 每個對象的 **marks** 必須為整數（1–10），依題型：單選題 1 分，理解/引用題可 2 分，其他依題型合理設定。
7. 如果是選擇題，options 必須包含 A、B、C、D 四個選項

**重要：請確保生成完整的 {question_count} 道題目，不要中途停止。**

**輸出格式示例（必須是完整的 JSON 數組；每一項都必須有 marks）：**

[
  {{"id": 1, "type": "內容理解（直接取材）", "question": "問題 1：從文中哪裡可見...？ [2分]", "answer": "「...」可見...。[1]", "marks": 2, "language": "Traditional Chinese"}},
  {{"id": 2, "type": "詞語解釋（劃線字詞）", "question": "問題 2：解釋劃線詞語的意思。 [1分]", "answer": "解釋內容。[1]", "marks": 1, "language": "Traditional Chinese"}},
  ...
  {{"id": {question_count}, "type": "概括/主旨/作者態度", "question": "問題 {question_count}：本文的主旨是什麼？ [1分]", "answer": "主旨內容。[1]", "marks": 1, "language": "Traditional Chinese"}}
]

**請直接輸出上述格式的 JSON 數組，不要添加任何其他文字。必須包含恰好 {question_count} 個對象，且每個對象都必須有 marks 欄位。**"""

        return prompt

    def _build_style_rules_summary(self) -> str:
        """Build concise style rules summary."""
        profile = self.style_profile

        rules = [
            f"語言：{profile.language.passage}（段落）、{profile.language.questions}（題目）、{profile.language.answers}（答案）",
            f"語體：{profile.language.tone}",
            f"題目數量範圍：{profile.output_format.questions_answers.count_range[0]}-{profile.output_format.questions_answers.count_range[1]}",
            f"段落長度目標：{profile.output_format.paper_script_passage.length_target_chars} 字（範圍：{profile.output_format.paper_script_passage.range_chars[0]}-{profile.output_format.paper_script_passage.range_chars[1]}）",
        ]

        # Add question types
        rules.append(f"\n題目類型：")
        for i, qtype in enumerate(profile.question_types, 1):
            rules.append(f"{i}. {qtype}")

        # Add marking style
        rules.append(f"\n評分方式：")
        rules.append(f"- {profile.marking_style.display}")
        rules.append(f"- {profile.marking_style.answers.get('structure', '')}")

        return "\n".join(rules)

    def _build_distribution_guide(self, question_count: int) -> str:
        """Build distribution guide based on question count."""
        blueprint = self.style_profile.question_blueprint
        distribution = blueprint.distribution

        guide = f"根據題目數量（{question_count}），請按以下分布生成題目：\n"
        for item in distribution:
            if item.optional and question_count < blueprint.default_question_count:
                continue  # Skip optional items if count is low

            guide += f"- {item.type}：{item.marks} 分"
            if item.notes:
                guide += f"（{item.notes}）"
            if item.min_items:
                guide += f"，至少 {item.min_items} 題"
            guide += "\n"

        # Add adjustments for different counts
        if question_count == 11:
            guide += "\n注意：11 題時，可移除最後一題整體性題目或減少一個詞語解釋題。\n"
        elif question_count == 13:
            guide += "\n注意：13 題時，可增加一個詞語解釋題或第二個指代/推論題。\n"

        return guide

    def _build_few_shot_examples(self, max_per_type: int = 1) -> str:
        """Build few-shot examples section."""
        examples_text = []

        # Sample a few question types for examples
        sample_types = [
            "內容理解（直接取材）",
            "詞語解釋（劃線字詞）",
            "指代/虛詞用法（之、以、其…）",
        ]

        for qtype in sample_types:
            examples = self.load_few_shot_examples(qtype, max_per_type)
            if examples:
                examples_text.append(f"\n### {qtype} 範例：")
                for ex in examples[:max_per_type]:
                    examples_text.append(f"問題：{ex.get('question', '')}")
                    examples_text.append(f"答案：{ex.get('answer', '')}")
                    examples_text.append("")

        if not examples_text:
            examples_text = [
                "\n### 範例格式（每項都需包含 marks）：",
                '{"id": 1, "type": "內容理解（直接取材）", "question": "問題 1：從文中哪裡可見...？", "answer": "「...」可見...。[1]", "marks": 2, "language": "Traditional Chinese"}',
            ]

        return "\n".join(examples_text)

    def _build_output_schema(self, question_count: int) -> str:
        """Build output schema description."""
        schema = f"""輸出一個 JSON 數組，包含恰好 {question_count} 個對象。每個對象的結構如下（**marks 為必填，不可省略**）：

{{
  "id": <整數，1 到 {question_count}>,
  "type": "<題目類型，必須是上述類型之一>",
  "question": "<題目文字，格式：問題 X：... [n分]>",
  "options": ["A: ...", "B: ...", "C: ...", "D: ..."],  // 僅選擇題需要
  "answer": "<答案文字或選項字母>",
  "explanation": "<可選的解析>",
  "difficulty": "<可選：易/中/難>",
  "marks": <整數 1–10，必填。每題都必須寫出 marks>,
  "language": "Traditional Chinese"
}}

重要：每個對象都必須包含 "marks" 欄位；只輸出 JSON 數組，不要添加任何其他文字。"""

        return schema
