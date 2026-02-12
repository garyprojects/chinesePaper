"""Q&A validation and repair module."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from backend.style_profile_validator import get_canonical_profile
from schemas.qa_output import QAItem, QASet


class ValidationErrorDetail:
    """Detail about a validation error."""

    def __init__(
        self,
        item_index: int | None,
        field: str | None,
        error_type: str,
        message: str,
        severity: str = "error",  # "error" or "warning"
    ):
        """Initialize validation error detail."""
        self.item_index = item_index
        self.field = field
        self.error_type = error_type
        self.message = message
        self.severity = severity

    def __repr__(self) -> str:
        """String representation."""
        loc = f"item[{self.item_index}]" if self.item_index is not None else "set"
        field_str = f".{self.field}" if self.field else ""
        return f"{self.severity.upper()}: {loc}{field_str} - {self.message}"


class QAValidator:
    """Validate Q&A sets against schema and style profile."""

    def __init__(self, style_profile_name: str | None = None):
        """Initialize validator.

        Args:
            style_profile_name: Style profile name (None = canonical)
        """
        self.style_profile = get_canonical_profile()

    def validate(
        self,
        qa_data: list[dict] | QASet,
        expected_count: int | None = None,
    ) -> tuple[bool, list[ValidationErrorDetail]]:
        """Validate Q&A data.

        Args:
            qa_data: Q&A data as list of dicts or QASet
            expected_count: Expected number of items (None = auto-detect)

        Returns:
            Tuple of (is_valid, list of error details)
        """
        errors: list[ValidationErrorDetail] = []

        # Check count first if expected_count is provided
        if isinstance(qa_data, list) and expected_count is not None:
            if len(qa_data) != expected_count:
                errors.append(
                    ValidationErrorDetail(
                        item_index=None,
                        field="items",
                        error_type="count",
                        message=f"Expected {expected_count} items, got {len(qa_data)}",
                    )
                )

        # Convert to QASet if needed
        if isinstance(qa_data, list):
            try:
                # Try to validate items individually first
                validated_items = []
                for i, item in enumerate(qa_data):
                    try:
                        validated_items.append(QAItem.model_validate(item))
                    except ValidationError as e:
                        for err in e.errors():
                            errors.append(
                                ValidationErrorDetail(
                                    item_index=i,
                                    field=".".join(str(loc) for loc in err.get("loc", [])),
                                    error_type="schema",
                                    message=err.get("msg", "Validation error"),
                                )
                            )

                # Only create QASet if we have valid items (or if count check already failed)
                if validated_items:
                    qa_set = QASet(items=validated_items)
                else:
                    return False, errors
            except ValidationError as e:
                for err in e.errors():
                    item_idx = err.get("loc", [])
                    if len(item_idx) > 1:
                        idx = item_idx[1] if isinstance(item_idx[1], int) else None
                    else:
                        idx = None
                    errors.append(
                        ValidationErrorDetail(
                            item_index=idx,
                            field=".".join(str(loc) for loc in err.get("loc", [])),
                            error_type="schema",
                            message=err.get("msg", "Validation error"),
                        )
                    )
                return False, errors
        else:
            qa_set = qa_data

        # Check count
        actual_count = len(qa_set.items)
        if expected_count is not None and actual_count != expected_count:
            errors.append(
                ValidationErrorDetail(
                    item_index=None,
                    field="items",
                    error_type="count",
                    message=f"Expected {expected_count} items, got {actual_count}",
                )
            )

        # Validate each item
        for i, item in enumerate(qa_set.items):
            item_errors = self._validate_item(item, i)
            errors.extend(item_errors)

        # Content checks
        content_errors = self._validate_content(qa_set)
        errors.extend(content_errors)

        is_valid = all(err.severity == "warning" for err in errors)
        return is_valid, errors

    def _validate_item(self, item: QAItem, index: int) -> list[ValidationErrorDetail]:
        """Validate a single Q&A item."""
        errors: list[ValidationErrorDetail] = []

        # Check ID matches index
        if item.id != index + 1:
            errors.append(
                ValidationErrorDetail(
                    item_index=index,
                    field="id",
                    error_type="id_mismatch",
                    message=f"ID should be {index + 1}, got {item.id}",
                    severity="warning",
                )
            )

        # Check type is valid
        valid_types = self.style_profile.question_types
        if item.type not in valid_types:
            errors.append(
                ValidationErrorDetail(
                    item_index=index,
                    field="type",
                    error_type="invalid_type",
                    message=f"Type '{item.type}' not in valid types: {valid_types}",
                )
            )

        # Check MCQ format
        if item.options is not None:
            if len(item.options) < 2 or len(item.options) > 4:
                errors.append(
                    ValidationErrorDetail(
                        item_index=index,
                        field="options",
                        error_type="invalid_options",
                        message=f"MCQ should have 2-4 options, got {len(item.options)}",
                    )
                )
            else:
                # Check options are labeled A-D
                expected_labels = ["A", "B", "C", "D"]
                for j, opt in enumerate(item.options):
                    if j < len(expected_labels):
                        if not opt.strip().startswith(expected_labels[j] + ":"):
                            errors.append(
                                ValidationErrorDetail(
                                    item_index=index,
                                    field=f"options[{j}]",
                                    error_type="invalid_label",
                                    message=f"Option {j+1} should start with '{expected_labels[j]}:', got '{opt[:20]}...'",
                                    severity="warning",
                                )
                            )

                # Check answer is valid option
                if item.answer.upper() not in expected_labels[: len(item.options)]:
                    errors.append(
                        ValidationErrorDetail(
                            item_index=index,
                            field="answer",
                            error_type="invalid_answer",
                            message=f"Answer '{item.answer}' is not a valid option (should be A-D)",
                        )
                    )

        # Check marks are reasonable
        if item.marks < 1 or item.marks > 10:
            errors.append(
                ValidationErrorDetail(
                    item_index=index,
                    field="marks",
                    error_type="invalid_marks",
                    message=f"Marks should be 1-10, got {item.marks}",
                    severity="warning",
                )
            )

        return errors

    def _validate_content(self, qa_set: QASet) -> list[ValidationErrorDetail]:
        """Validate content-level constraints."""
        errors: list[ValidationErrorDetail] = []

        # Check distribution requirements
        distribution = qa_set.get_distribution()

        # Check for required question types
        required_types = {
            "MCQ on particle usage or meaning": 1,
            "指代/虛詞用法（之、以、其…）": 1,
            "詞語解釋（劃線字詞）": 4,
        }

        for req_type, min_count in required_types.items():
            actual_count = distribution.get(req_type, 0)
            if actual_count < min_count:
                errors.append(
                    ValidationErrorDetail(
                        item_index=None,
                        field="distribution",
                        error_type="missing_type",
                        message=f"Need at least {min_count} '{req_type}' questions, got {actual_count}",
                        severity="warning",
                    )
                )

        # Check for overall question (主旨/感想/啟示)
        overall_types = [
            "概括/主旨/作者態度",
            "推論/感受/啟示（現代意義）",
        ]
        has_overall = any(qtype in distribution for qtype in overall_types)
        if not has_overall:
            errors.append(
                ValidationErrorDetail(
                    item_index=None,
                    field="distribution",
                    error_type="missing_overall",
                    message="Need at least 1 overall question (主旨/感想/啟示)",
                    severity="warning",
                )
            )

        # Check marks sum is reasonable
        total_marks = qa_set.calculate_total_marks()
        expected_range = self.style_profile.quality_checks.total_marks_range
        if total_marks < expected_range[0] or total_marks > expected_range[1]:
            errors.append(
                ValidationErrorDetail(
                    item_index=None,
                    field="total_marks",
                    error_type="marks_range",
                    message=f"Total marks {total_marks} outside expected range {expected_range}",
                    severity="warning",
                )
            )

        return errors
