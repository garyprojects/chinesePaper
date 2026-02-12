"""Pydantic models for Q&A output schema."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Difficulty(str, Enum):
    """Difficulty level enum."""

    EASY = "易"
    MEDIUM = "中"
    HARD = "難"


class QuestionType(str, Enum):
    """Question type enum (from style profile)."""

    CONTENT_COMPREHENSION = "內容理解（直接取材）"
    SUMMARY_MAIN_IDEA = "概括/主旨/作者態度"
    OWN_WORDS = "用自己的話說（轉述能力）"
    PRONOUN_PARTICLE = "指代/虛詞用法（之、以、其…）"
    VOCAB_EXPLAIN = "詞語解釋（劃線字詞）"
    INFERENCE_INSPIRATION = "推論/感受/啟示（現代意義）"
    MCQ_PARTICLE = "MCQ on particle usage or meaning"


class QAItem(BaseModel):
    """Single Q&A item."""

    id: int = Field(..., ge=1, le=20, description="Question ID (1..N)")
    type: str = Field(..., min_length=1, description="Question type")
    question: str = Field(..., min_length=1, description="Question text in Traditional Chinese")
    options: list[str] | None = Field(
        None,
        description="Multiple choice options (A, B, C, D) if MCQ",
        min_length=2,
        max_length=4,
    )
    answer: str = Field(..., min_length=1, description="Answer text or option letter")
    explanation: str | None = Field(None, description="Optional explanation/解析")
    difficulty: Difficulty | str | None = Field(None, description="Difficulty level")
    marks: int = Field(..., ge=1, le=10, description="Marks allocated")
    language: str = Field(
        default="Traditional Chinese", description="Language of question/answer"
    )

    @field_validator("options")
    @classmethod
    def validate_options(cls, v: list[str] | None, info) -> list[str] | None:
        """Validate MCQ options are properly labeled."""
        if v is None:
            return v

        # Check if options start with A, B, C, D
        expected_labels = ["A", "B", "C", "D"]
        for i, opt in enumerate(v):
            if not opt.strip().startswith(expected_labels[i] + ":"):
                # Auto-fix: add label if missing
                v[i] = f"{expected_labels[i]}: {opt.strip()}"
        return v

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, v: str, info) -> str:
        """Validate answer format matches question type."""
        data = info.data
        if data.get("options") is not None:
            # MCQ: answer should be single letter (A, B, C, or D)
            v_clean = v.strip().upper()
            if v_clean in ["A", "B", "C", "D"]:
                return v_clean
            # Try to extract letter from answer
            for letter in ["A", "B", "C", "D"]:
                if letter in v_clean:
                    return letter
        return v


class QASet(BaseModel):
    """Complete Q&A set."""

    items: list[QAItem] = Field(..., min_length=10, max_length=13, description="Q&A items")
    passage: str | None = Field(None, description="Source passage used")
    source_line: str | None = Field(None, description="Source attribution line")
    total_marks: int | None = Field(None, description="Total marks")

    @field_validator("items")
    @classmethod
    def validate_items(cls, v: list[QAItem]) -> list[QAItem]:
        """Validate items have sequential IDs and correct count."""
        if not v:
            raise ValueError("Q&A set must contain at least one item")

        # Check IDs are sequential starting from 1
        ids = [item.id for item in v]
        expected_ids = list(range(1, len(v) + 1))
        if sorted(ids) != expected_ids:
            # Auto-fix: renumber IDs
            for i, item in enumerate(v):
                item.id = i + 1

        return v

    def calculate_total_marks(self) -> int:
        """Calculate total marks."""
        return sum(item.marks for item in self.items)

    def get_distribution(self) -> dict[str, int]:
        """Get question type distribution."""
        distribution = {}
        for item in self.items:
            qtype = item.type
            distribution[qtype] = distribution.get(qtype, 0) + 1
        return distribution
