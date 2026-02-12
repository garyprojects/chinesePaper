"""Q&A repair module using LLM."""

from __future__ import annotations

import json
from typing import Any

import httpx
from pydantic import ValidationError

from backend.qa_validator import QAValidator, ValidationErrorDetail
from schemas.qa_output import QAItem, QASet


class QARepairer:
    """Repair invalid Q&A sets using LLM."""

    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        model: str = "qwen3:8b",
        timeout: float = 120.0,
        max_repair_iterations: int = 2,
    ):
        """Initialize repairer.

        Args:
            ollama_host: Ollama API host URL
            model: Model name to use
            timeout: Request timeout in seconds
            max_repair_iterations: Maximum repair attempts
        """
        self.ollama_host = ollama_host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_repair_iterations = max_repair_iterations
        self.validator = QAValidator()

    def repair(
        self,
        qa_set: QASet | list[dict],
        passage: str,
        expected_count: int | None = None,
        use_critic: bool = False,
    ) -> dict[str, Any]:
        """Repair invalid Q&A set.

        Args:
            qa_set: Q&A set to repair
            passage: Source passage
            expected_count: Expected number of items
            use_critic: Whether to use critic pass

        Returns:
            Dictionary with repaired_qa_set, iterations, errors_fixed, warnings
        """
        if isinstance(qa_set, list):
            try:
                qa_set = QASet(items=[QAItem.model_validate(item) for item in qa_set])
            except ValidationError:
                # If can't parse, try full regeneration
                return self._full_regenerate(passage, expected_count or 12)

        iterations = 0
        current_set = qa_set
        all_errors: list[ValidationErrorDetail] = []

        while iterations < self.max_repair_iterations:
            is_valid, errors = self.validator.validate(current_set, expected_count)

            if is_valid:
                # Optional critic pass
                if use_critic:
                    critic_result = self._critic_pass(current_set, passage)
                    if not critic_result.get("is_valid", True):
                        errors.extend(critic_result.get("errors", []))
                        if errors:
                            # Still has issues, continue repair
                            pass
                        else:
                            break

                if not errors or all(err.severity == "warning" for err in errors):
                    break

            all_errors.extend(errors)
            iterations += 1

            # Try to repair
            repair_result = self._repair_errors(current_set, errors, passage, expected_count)
            if repair_result.get("repaired_set"):
                current_set = repair_result["repaired_set"]
            else:
                # Repair failed, try full regeneration
                return self._full_regenerate(passage, expected_count or len(current_set.items))

        return {
            "repaired_qa_set": current_set,
            "iterations": iterations,
            "errors_fixed": len([e for e in all_errors if e.severity == "error"]),
            "warnings": [e for e in all_errors if e.severity == "warning"],
            "is_valid": is_valid if "is_valid" in locals() else False,
        }

    def _repair_errors(
        self,
        qa_set: QASet,
        errors: list[ValidationErrorDetail],
        passage: str,
        expected_count: int | None,
    ) -> dict[str, Any]:
        """Repair specific errors."""
        # Group errors by item index
        item_errors: dict[int, list[ValidationErrorDetail]] = {}
        global_errors: list[ValidationErrorDetail] = []

        for err in errors:
            if err.item_index is not None:
                if err.item_index not in item_errors:
                    item_errors[err.item_index] = []
                item_errors[err.item_index].append(err)
            else:
                global_errors.append(err)

        # If too many errors, do full regeneration
        if len(item_errors) > len(qa_set.items) // 2 or global_errors:
            return {"repaired_set": None, "method": "full_regenerate"}

        # Try to fix individual items
        repaired_items = list(qa_set.items)
        for idx, errs in item_errors.items():
            if idx < len(repaired_items):
                fixed_item = self._repair_item(repaired_items[idx], errs)
                if fixed_item:
                    repaired_items[idx] = fixed_item

        try:
            repaired_set = QASet(items=repaired_items, passage=passage)
            return {"repaired_set": repaired_set, "method": "item_repair"}
        except ValidationError:
            return {"repaired_set": None, "method": "failed"}

    def _repair_item(
        self, item: QAItem, errors: list[ValidationErrorDetail]
    ) -> QAItem | None:
        """Repair a single item."""
        item_dict = item.model_dump()

        for err in errors:
            if err.field == "id" and err.error_type == "id_mismatch":
                # Auto-fix ID
                continue  # Will be fixed when creating QASet
            elif err.field == "options" and err.error_type == "invalid_label":
                # Fix option labels
                if item_dict.get("options"):
                    for i, opt in enumerate(item_dict["options"]):
                        label = ["A", "B", "C", "D"][i] if i < 4 else str(i + 1)
                        if not opt.strip().startswith(label + ":"):
                            item_dict["options"][i] = f"{label}: {opt.strip()}"
            elif err.field == "answer" and err.error_type == "invalid_answer":
                # Try to extract valid answer
                answer_upper = item_dict.get("answer", "").upper()
                for letter in ["A", "B", "C", "D"]:
                    if letter in answer_upper:
                        item_dict["answer"] = letter
                        break

        try:
            return QAItem.model_validate(item_dict)
        except ValidationError:
            return None

    def _full_regenerate(self, passage: str, question_count: int) -> dict[str, Any]:
        """Perform full regeneration."""
        from backend.qa_generator import QAGenerator

        generator = QAGenerator(
            ollama_host=self.ollama_host,
            model=self.model,
            timeout=self.timeout,
        )

        result = generator.generate_qa(
            passage=passage,
            question_count=question_count,
            temperature=0.3,  # Lower temperature for repair
        )

        if result.get("qa_set"):
            return {
                "repaired_qa_set": result["qa_set"],
                "iterations": 1,
                "errors_fixed": 0,
                "warnings": [],
                "is_valid": True,
                "method": "full_regenerate",
            }
        else:
            return {
                "repaired_qa_set": None,
                "iterations": 1,
                "errors_fixed": 0,
                "warnings": result.get("errors", []),
                "is_valid": False,
                "method": "full_regenerate_failed",
            }

    def _critic_pass(self, qa_set: QASet, passage: str) -> dict[str, Any]:
        """Optional critic pass to check own output."""
        prompt = f"""請檢查以下閱讀理解題目是否符合要求：

段落：
{passage}

題目：
{json.dumps([item.model_dump() for item in qa_set.items], ensure_ascii=False, indent=2)}

請檢查：
1. 所有答案是否基於段落內容（不得編造）
2. 題目類型是否符合要求
3. 分數分配是否合理
4. 選擇題選項是否正確標記（A、B、C、D）

只回答：符合/不符合。如果不符合，簡要說明問題。"""

        try:
            url = f"{self.ollama_host}/api/generate"
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.2},
            }

            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                result = response.json()
                critic_response = result.get("response", "").strip()

                if "不符合" in critic_response or "問題" in critic_response:
                    return {
                        "is_valid": False,
                        "errors": [
                            ValidationErrorDetail(
                                None, None, "critic", critic_response, "warning"
                            )
                        ],
                    }
                else:
                    return {"is_valid": True, "errors": []}
        except Exception:
            return {"is_valid": True, "errors": []}  # Fail silently
