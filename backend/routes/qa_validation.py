"""API routes for Q&A validation and repair."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.qa_generator import _TYPE_ALIASES
from backend.qa_repair import QARepairer
from backend.qa_validator import QAValidator
from schemas.qa_output import QASet


def _normalize_qa_array_types(qa_array: list[dict]) -> list[dict]:
    """Map model-generated question types to canonical types so validation passes."""
    out = []
    for item in qa_array:
        row = dict(item)
        if row.get("type") and row["type"] in _TYPE_ALIASES:
            row["type"] = _TYPE_ALIASES[row["type"]]
        out.append(row)
    return out

router = APIRouter(prefix="/validate_repair", tags=["qa_validation"])


class ValidateRepairRequest(BaseModel):
    """Request model for validation and repair."""

    qa_array: list[dict] = Field(..., description="Q&A items as array of dictionaries")
    model: str | None = Field(
        None, description="Ollama model for repair (None = use default)"
    )
    style_profile_name: str | None = Field(
        None, description="Style profile name (None = canonical)"
    )
    passage: str | None = Field(None, description="Source passage for repair")
    expected_count: int | None = Field(
        None, description="Expected number of items (None = auto-detect)"
    )
    use_critic: bool = Field(False, description="Whether to use critic pass")
    max_iterations: int = Field(2, ge=1, le=5, description="Maximum repair iterations")


class ValidationErrorDetailModel(BaseModel):
    """Validation error detail model."""

    item_index: int | None = None
    field: str | None = None
    error_type: str
    message: str
    severity: str = "error"


class ValidateRepairResponse(BaseModel):
    """Response model for validation and repair."""

    is_valid: bool
    errors: list[ValidationErrorDetailModel] = []
    warnings: list[ValidationErrorDetailModel] = []
    repaired_qa_set: dict | None = None
    iterations: int = 0
    errors_fixed: int = 0
    report: dict = {}


@router.post("/", response_model=ValidateRepairResponse)
def validate_repair(request: ValidateRepairRequest) -> ValidateRepairResponse:
    """Validate and repair Q&A set.

    Args:
        request: Validate/repair request

    Returns:
        Validation and repair response
    """
    try:
        validator = QAValidator(style_profile_name=request.style_profile_name)

        # Normalize question types so model variants (e.g. 人物做法或目的) map to canonical types
        qa_data = _normalize_qa_array_types(request.qa_array)

        # Validate
        is_valid, error_details = validator.validate(
            qa_data=qa_data, expected_count=request.expected_count
        )

        errors = [
            ValidationErrorDetailModel(
                item_index=err.item_index,
                field=err.field,
                error_type=err.error_type,
                message=err.message,
                severity=err.severity,
            )
            for err in error_details
            if err.severity == "error"
        ]

        warnings = [
            ValidationErrorDetailModel(
                item_index=err.item_index,
                field=err.field,
                error_type=err.error_type,
                message=err.message,
                severity=err.severity,
            )
            for err in error_details
            if err.severity == "warning"
        ]

        # If valid, return normalized data when we fixed types so UI can display
        if is_valid and not errors:
            type_was_normalized = any(
                i < len(request.qa_array)
                and qa_data[i].get("type") != request.qa_array[i].get("type")
                for i in range(len(qa_data))
            )
            repaired_qa_set = None
            if type_was_normalized:
                total_marks = sum(item.get("marks", 1) for item in qa_data)
                repaired_qa_set = {"items": qa_data, "total_marks": total_marks}
            return ValidateRepairResponse(
                is_valid=True,
                errors=errors,
                warnings=warnings,
                repaired_qa_set=repaired_qa_set,
                iterations=0,
                errors_fixed=0,
                report={"status": "valid", "message": "Q&A set is valid"},
            )

        # Attempt repair if passage provided
        repaired_set = None
        repair_iterations = 0
        errors_fixed = 0

        if request.passage and errors:
            model = request.model or "qwen3:8b"
            repairer = QARepairer(model=model, max_repair_iterations=request.max_iterations)
            repair_result = repairer.repair(
                qa_set=qa_data,
                passage=request.passage,
                expected_count=request.expected_count,
                use_critic=request.use_critic,
            )

            repaired_set = (
                repair_result["repaired_qa_set"].model_dump()
                if repair_result.get("repaired_qa_set")
                else None
            )
            repair_iterations = repair_result.get("iterations", 0)
            errors_fixed = repair_result.get("errors_fixed", 0)

            # Re-validate repaired set
            if repaired_set:
                is_valid_after, error_details_after = validator.validate(
                    qa_data=repaired_set.get("items", []),
                    expected_count=request.expected_count,
                )
                is_valid = is_valid_after
                errors = [
                    ValidationErrorDetailModel(
                        item_index=err.item_index,
                        field=err.field,
                        error_type=err.error_type,
                        message=err.message,
                        severity=err.severity,
                    )
                    for err in error_details_after
                    if err.severity == "error"
                ]

        report = {
            "status": "repaired" if repaired_set else "validation_only",
            "original_errors": len(error_details),
            "repair_iterations": repair_iterations,
            "errors_fixed": errors_fixed,
            "final_valid": is_valid,
        }

        return ValidateRepairResponse(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            repaired_qa_set=repaired_set,
            iterations=repair_iterations,
            errors_fixed=errors_fixed,
            report=report,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation/repair failed: {str(e)}")
