"""Pydantic models for style profile validation."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class LanguageConfig(BaseModel):
    """Language configuration for the style profile."""

    passage: str = Field(..., description="Language for passages")
    questions: str = Field(..., description="Language for questions")
    answers: str = Field(..., description="Language for answers")
    tone: str = Field(..., description="Tone/style description")


class PaperScriptPassage(BaseModel):
    """Paper script passage configuration."""

    length_target_chars: int = Field(..., ge=100, le=500)
    range_chars: list[int] = Field(..., min_length=2, max_length=2)
    style: str = Field(..., description="Style guidelines")


class SourceLine(BaseModel):
    """Source line format configuration."""

    with_author: str
    unknown: str


class Footnotes(BaseModel):
    """Footnotes configuration."""

    format: str
    max_count: int = Field(..., ge=0, le=10)
    examples: list[str] = Field(default_factory=list)


class MCQFormat(BaseModel):
    """Multiple choice question format."""

    options: list[str] = Field(..., min_length=2)
    answer_format: str


class FormatRules(BaseModel):
    """Format rules for questions and answers."""

    question_label: str
    answer_label: str
    mark_points: str
    any_of: str
    mcq: MCQFormat
    evidence_quote_length_chars: list[int] = Field(..., min_length=2, max_length=2)


class QuestionsAnswers(BaseModel):
    """Questions and answers configuration."""

    count_range: list[int] = Field(..., min_length=2, max_length=2)
    format_rules: FormatRules


class OutputFormat(BaseModel):
    """Output format configuration."""

    sections_order: list[str]
    paper_script_passage: PaperScriptPassage
    source_line: SourceLine
    footnotes: Footnotes
    questions_answers: QuestionsAnswers


class MarkingStyle(BaseModel):
    """Marking style configuration."""

    display: str
    answers: dict[str, Any]
    mcq: dict[str, str]


class QuestionBlueprintItem(BaseModel):
    """Single item in question blueprint distribution."""

    type: str
    marks: int = Field(..., ge=1, le=10)
    notes: str | None = None
    min_items: int | None = None
    max_items: int | None = None
    targets_examples: list[str] | None = None
    optional: bool = False


class QuestionBlueprint(BaseModel):
    """Question blueprint with distribution."""

    default_question_count: int = Field(..., ge=1, le=20)
    distribution: list[QuestionBlueprintItem]
    adjustments: dict[str, str] = Field(default_factory=dict)


class AnswerRules(BaseModel):
    """Answer rules configuration."""

    mapping: str
    synonyms: str
    two_marks: str
    evidence: str


class TemplateItem(BaseModel):
    """Template item for question/answer generation."""

    question: str
    answer: str | list[str]
    options: list[str] | None = None


class Templates(BaseModel):
    """Templates for different question types."""

    question_with_evidence: TemplateItem | dict[str, Any]
    own_words: TemplateItem | dict[str, Any]
    pronoun_reference: TemplateItem | dict[str, Any]
    particle_mcq: TemplateItem | dict[str, Any]
    vocab_explain: TemplateItem | dict[str, Any]
    inspiration: TemplateItem | dict[str, Any]


class QualityChecks(BaseModel):
    """Quality checks configuration."""

    passage_length_chars: list[int] = Field(..., min_length=2, max_length=2)
    question_count: list[int] = Field(..., min_length=2, max_length=2)
    total_marks_range: list[int] = Field(..., min_length=2, max_length=2)
    required_inclusions: list[str]
    answer_validity: str


class Defaults(BaseModel):
    """Default configuration values."""

    include_translation: bool = True
    include_annotations: bool = True
    difficulty: str = "中"
    question_emphasis: list[str] = Field(default_factory=list)
    question_count: int = Field(12, ge=1, le=20)


class StyleProfile(BaseModel):
    """Complete style profile model."""

    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    version: str
    last_updated: str
    language: LanguageConfig
    goal: str
    dataset_structure: dict[str, Any]
    output_format: OutputFormat
    question_types: list[str] = Field(..., min_length=1)
    marking_style: MarkingStyle
    passage_cropping: dict[str, Any]
    question_blueprint: QuestionBlueprint
    answer_rules: AnswerRules
    templates: Templates
    interaction_script: list[str] = Field(default_factory=list)
    quality_checks: QualityChecks
    defaults: Defaults
    notes: list[str] = Field(default_factory=list)

    @field_validator("question_types")
    @classmethod
    def validate_question_types(cls, v: list[str]) -> list[str]:
        """Ensure question types list is not empty."""
        if not v:
            raise ValueError("question_types must contain at least one type")
        return v


class StyleProfileWrapper(BaseModel):
    """Wrapper for style profile JSON structure."""

    style_profile: StyleProfile
