"""Q&A generator using Ollama."""

from __future__ import annotations

import json
import re
from typing import Any, Callable

import httpx
from pydantic import ValidationError

from backend.qa_prompt_builder import QAPromptBuilder
from schemas.qa_output import QAItem, QASet

# Alternative keys some models (e.g. GLM) may return
_ITEM_KEY_ALIASES = {
    "題目": "question",
    "题目": "question",
    "答案": "answer",
    "類型": "type",
    "类型": "type",
    "分數": "marks",
    "分数": "marks",
}

# Map model-generated type strings to canonical style_profile question_types (so validation passes and results display)
_TYPE_ALIASES = {
    "人物做法或目的": "概括/主旨/作者態度",
    "人物/作者的 做法或目的": "概括/主旨/作者態度",
    "人物/作者的做法或目的": "概括/主旨/作者態度",
    "人物心情/態度": "概括/主旨/作者態度",
    "人物心情/态度": "概括/主旨/作者態度",
    "内容理解(直接取材)": "內容理解（直接取材）",
    "內容理解(直接取材)": "內容理解（直接取材）",
    "詞語解釋(劃線字詞)": "詞語解釋（劃線字詞）",
    "词语解释(划线字词)": "詞語解釋（劃線字詞）",
    "用自己的話說(過程/原因)": "用自己的話說（轉述能力）",
    "用自己的話說(過程/原 因)": "用自己的話說（轉述能力）",
    "指代/虛詞用法": "指代/虛詞用法（之、以、其…）",
    "推論/感受/啟示": "推論/感受/啟示（現代意義）",
}


class QAGenerator:
    """Generate Q&A pairs using Ollama LLM."""

    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        model: str = "qwen3:8b",
        timeout: float = 300.0,
    ):
        """Initialize Q&A generator.

        Args:
            ollama_host: Ollama API host URL
            model: Model name to use
            timeout: Request timeout in seconds (longer for slow models e.g. glm-4.7)
        """
        self.ollama_host = ollama_host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.prompt_builder = QAPromptBuilder()

    def generate_qa(
        self,
        passage: str,
        question_count: int = 12,
        temperature: float = 0.4,
        max_tokens: int | None = None,
        style_profile_name: str | None = None,
        progress_callback: Callable[[str, str], None] | None = None,
    ) -> dict[str, Any]:
        """Generate Q&A pairs from passage.

        Args:
            passage: Fitted passage text (~200 chars)
            question_count: Number of questions to generate (10-13)
            temperature: Temperature for generation (default 0.4)
            max_tokens: Maximum tokens for response (auto-calculated if None)
            style_profile_name: Style profile name (None = canonical)
            progress_callback: Optional (step_id, message) for progress updates

        Returns:
            Dictionary with qa_set, raw_response, errors, warnings
        """
        def report(step_id: str, message: str) -> None:
            if progress_callback:
                progress_callback(step_id, message)

        if question_count < 10 or question_count > 13:
            raise ValueError(f"question_count must be between 10 and 13, got {question_count}")

        # Calculate max_tokens if not provided (rough estimate: ~400 tokens per Q&A for safety)
        # Chinese characters can be tokenized differently, so we need more headroom
        if max_tokens is None:
            max_tokens = question_count * 400 + 2000  # Much larger buffer for Chinese text

        report("building_prompt", "正在組題與準備提示…")
        # Build prompt
        prompt = self.prompt_builder.build_prompt(
            passage=passage,
            question_count=question_count,
            temperature=temperature,
        )
        report("calling_ollama", f"正在連接模型並發送請求（{question_count} 題，max_tokens≈{max_tokens}）…")

        # Call Ollama with retry logic
        max_retries = 2
        last_error = None
        
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    report("retry", f"正在重試（第 {attempt + 1} 次）…")
                report("waiting_ollama", "正在等待模型回應（約 10–60 秒）…")
                raw_response = self._call_ollama(prompt, temperature, max_tokens)
                report("received", f"已收到回應（{len(raw_response)} 字），正在解析…")
                
                # Check if response seems truncated (very short or incomplete JSON)
                # For Chinese text, each Q&A item is typically 200-400 chars
                min_expected_length = question_count * 150
                if len(raw_response) < min_expected_length:
                    if attempt < max_retries - 1:
                        # Significantly increase max_tokens and retry
                        max_tokens = int(max_tokens * 2.0)
                        continue
                
                # Also check if JSON appears incomplete (no closing bracket)
                if raw_response.count("[") > raw_response.count("]"):
                    if attempt < max_retries - 1:
                        max_tokens = int(max_tokens * 2.0)
                        continue
                
                report("parsing", "正在解析 JSON 並驗證題目格式…")
                qa_items = self._parse_response(raw_response, question_count)

                report("validating", "正在組裝題目集…")
                # Validate and create QASet
                qa_set = QASet(items=qa_items, passage=passage)
                qa_set.total_marks = qa_set.calculate_total_marks()

                report("done", "完成")
                return {
                    "qa_set": qa_set,
                    "raw_response": raw_response,  # Keep full response for debugging
                    "errors": [],
                    "warnings": [],
                }

            except httpx.TimeoutException as e:
                last_error = f"Model request timed out after {self.timeout}s. Try again or use a faster model (e.g. qwen3:8b)."
                break  # Don't retry on timeout
            except ValueError as e:
                last_error = str(e)
                # If it's a count mismatch and we have retries left, try again
                if "Expected" in str(e) and "got" in str(e) and attempt < max_retries - 1:
                    continue
                break
            except ValidationError as e:
                return {
                    "qa_set": None,
                    "raw_response": raw_response if "raw_response" in locals() else "",
                    "errors": [f"Validation error: {str(e)}"],
                    "warnings": [],
                }
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    continue
                break
        
        # All retries failed
        error_msg = f"Generation error after {max_retries} attempts: {last_error}"
        if "raw_response" in locals() and raw_response:
            # Include response length and snippet in error
            error_msg += f" | Response length: {len(raw_response)} chars"
            error_msg += f" | Response preview: {raw_response[:300]}"
        
        return {
            "qa_set": None,
            "raw_response": raw_response if "raw_response" in locals() else "",
            "errors": [error_msg],
            "warnings": [],
        }

    def _call_ollama(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Call Ollama API for generation."""
        url = f"{self.ollama_host}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "repeat_penalty": 1.1,  # Mild repetition penalty
                "num_predict": max_tokens,  # Explicitly set prediction length
                "stop": [],  # Don't stop early
            },
            # Note: Some Ollama versions may not support "format": "json"
            # So we'll parse manually
        }

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()

            if "response" in result:
                return result["response"]
            else:
                raise ValueError(f"Unexpected Ollama response: {result}")

    @staticmethod
    def _normalize_item_dict(item_data: dict) -> None:
        """Normalize item dict so keys match QAItem schema and required fields have defaults."""
        for alt_key, std_key in _ITEM_KEY_ALIASES.items():
            if std_key not in item_data and alt_key in item_data:
                item_data[std_key] = item_data.pop(alt_key)
        # Map model-generated question types to canonical types (so validator accepts and results display)
        if item_data.get("type") and item_data["type"] in _TYPE_ALIASES:
            item_data["type"] = _TYPE_ALIASES[item_data["type"]]
        # Some models omit marks; default to 1 so validation does not fail
        if "marks" not in item_data or item_data.get("marks") is None:
            item_data["marks"] = 1
        # Ensure marks is int and in valid range
        try:
            m = item_data["marks"]
            if not isinstance(m, int):
                item_data["marks"] = int(m) if m is not None else 1
            if item_data["marks"] < 1:
                item_data["marks"] = 1
            if item_data["marks"] > 10:
                item_data["marks"] = min(10, item_data["marks"])
        except (TypeError, ValueError):
            item_data["marks"] = 1

    def _parse_response(self, response: str, expected_count: int) -> list[QAItem]:
        """Parse LLM response into QAItem list.

        Args:
            response: Raw response from LLM
            expected_count: Expected number of Q&A items

        Returns:
            List of QAItem objects
        """
        # Clean response
        original_response = response
        response = response.strip()

        # Normalize fullwidth brackets so we can find JSON array (some models output ［ ］)
        response = response.replace("\uff3b", "[").replace("\uff3d", "]")
        response = response.replace("［", "[").replace("］", "]")

        # Strip common model preambles (e.g. GLM "以下是...") so we start at [
        for prefix in ("以下是", "以下為", "Here is the JSON", "Here are the questions"):
            if response.startswith(prefix):
                rest = response.split("\n", 1)[-1].strip() if "\n" in response else response[len(prefix):].strip()
                if rest.startswith("["):
                    response = rest
                    break
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            parts = response.split("```")
            for part in parts:
                if "[" in part and "]" in part:
                    response = part.strip()
                    break
                if "{" in part and part.strip().startswith("{"):
                    response = part.strip()
                    break

        # Find the start of JSON array
        start_idx = response.find("[")
        if start_idx < 0:
            # No array: try to extract standalone JSON objects (e.g. model output {"id":1,...} {"id":2,...})
            objects = self._extract_objects_without_array(response, expected_count)
            if objects and len(objects) >= expected_count:
                data = objects[:expected_count]
                qa_items = []
                for i, item_data in enumerate(data):
                    try:
                        if "id" not in item_data:
                            item_data["id"] = i + 1
                        if "language" not in item_data:
                            item_data["language"] = "Traditional Chinese"
                        self._normalize_item_dict(item_data)
                        qa_items.append(QAItem.model_validate(item_data))
                    except ValidationError as e:
                        raise ValueError(f"Invalid Q&A item at index {i}: {e}\nItem: {item_data}")
                return qa_items
            # Build clear error with response info (length + snippet so UI shows something)
            snippet = (response[:500] + "..." if len(response) > 500 else response) or "(empty)"
            raise ValueError(
                f"No JSON array found in response. Length: {len(original_response)} chars. "
                f"Response snippet: {snippet}"
            )

        json_start = response[start_idx:]
        
        # Try to find complete array first
        bracket_count = 0
        in_string = False
        escape_next = False
        end_idx = -1
        
        for i, char in enumerate(json_start):
            if escape_next:
                escape_next = False
                continue
            
            if char == "\\":
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if not in_string:
                if char == "[":
                    bracket_count += 1
                elif char == "]":
                    bracket_count -= 1
                    if bracket_count == 0:
                        end_idx = i + 1
                        break
        
        if end_idx > 0:
            # Found complete array
            response = json_start[:end_idx]
        else:
            # Array is incomplete - extract complete objects
            complete_objects = self._extract_complete_objects_from_text(json_start, expected_count)
            if complete_objects and len(complete_objects) > 0:
                # Use extracted objects directly - skip JSON parsing
                if len(complete_objects) < expected_count:
                    # Partial success - return what we have with warning
                    data = complete_objects
                else:
                    data = complete_objects[:expected_count]
                
                # Convert to QAItem objects
                qa_items = []
                for i, item_data in enumerate(data):
                    try:
                        if "id" not in item_data:
                            item_data["id"] = i + 1
                        if "language" not in item_data:
                            item_data["language"] = "Traditional Chinese"
                        self._normalize_item_dict(item_data)
                        qa_item = QAItem.model_validate(item_data)
                        qa_items.append(qa_item)
                    except ValidationError as e:
                        raise ValueError(f"Invalid Q&A item at index {i}: {e}\nItem: {item_data}")
                
                # If we got fewer than expected, raise error with helpful message
                if len(qa_items) < expected_count:
                    raise ValueError(
                        f"Response was truncated. Expected {expected_count} items, "
                        f"but only extracted {len(qa_items)} complete items from response. "
                        f"Original response length: {len(original_response)} chars. "
                        f"Try increasing max_tokens or check if Ollama response was cut off."
                    )
                
                return qa_items
            else:
                # No complete objects found - try to fix and parse
                response = json_start

        # Parse JSON
        try:
            data = json.loads(response)
        except json.JSONDecodeError as e:
            # Try to fix common JSON issues
            response_fixed = self._fix_json_issues(response)
            
            try:
                data = json.loads(response_fixed)
            except json.JSONDecodeError as e2:
                # Last resort: try to extract individual complete objects
                data = self._extract_complete_objects_from_text(response, expected_count)
                if not data:
                    # Show both errors for debugging
                    raise ValueError(
                        f"Failed to parse JSON after fixing attempts.\n"
                        f"First error: {e}\n"
                        f"Second error: {e2}\n"
                        f"Original response length: {len(original_response)} chars\n"
                        f"Extracted JSON length: {len(response)} chars\n"
                        f"Extracted JSON (first 1000 chars): {response[:1000]}"
                    )
                # If we got data from extraction, use it (will be handled below)

        # Handle case where data might already be a list from extraction
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            # Data is already extracted - convert to QAItems
            qa_items = []
            for i, item_data in enumerate(data):
                try:
                    if "id" not in item_data:
                        item_data["id"] = i + 1
                    if "language" not in item_data:
                        item_data["language"] = "Traditional Chinese"
                    self._normalize_item_dict(item_data)
                    qa_item = QAItem.model_validate(item_data)
                    qa_items.append(qa_item)
                except ValidationError as e:
                    raise ValueError(f"Invalid Q&A item at index {i}: {e}\nItem: {item_data}")
            
            if len(qa_items) < expected_count:
                raise ValueError(
                    f"Expected {expected_count} items, got {len(qa_items)}. "
                    f"Response was truncated. Successfully extracted {len(qa_items)} complete items."
                )
            elif len(qa_items) > expected_count:
                qa_items = qa_items[:expected_count]
            
            return qa_items

        if not isinstance(data, list):
            raise ValueError(
                f"Expected JSON array, got {type(data)}. "
                f"Response: {response[:500]}"
            )

        if len(data) != expected_count:
            # If we got fewer items, check if response was truncated
            if len(data) < expected_count:
                # Try to see if there's more JSON after what we parsed
                remaining_text = original_response[len(response):] if len(response) < len(original_response) else ""
                error_msg = (
                    f"Expected {expected_count} items, got {len(data)}. "
                    f"Response may be truncated or incomplete.\n"
                    f"Full response length: {len(original_response)} chars.\n"
                    f"Parsed JSON length: {len(response)} chars.\n"
                    f"Items parsed: {len(data)}.\n"
                )
                if data:
                    error_msg += f"First item keys: {list(data[0].keys()) if isinstance(data[0], dict) else 'not a dict'}.\n"
                if remaining_text:
                    error_msg += f"Remaining text (first 200 chars): {remaining_text[:200]}"
                else:
                    error_msg += f"Parsed JSON (first 500 chars): {response[:500]}"
                raise ValueError(error_msg)
            else:
                # Got more items than expected - take first N
                data = data[:expected_count]

        # Convert to QAItem objects
        qa_items = []
        for i, item_data in enumerate(data):
            try:
                # Ensure id is set
                if "id" not in item_data:
                    item_data["id"] = i + 1

                # Ensure language is set
                if "language" not in item_data:
                    item_data["language"] = "Traditional Chinese"

                self._normalize_item_dict(item_data)
                qa_item = QAItem.model_validate(item_data)
                qa_items.append(qa_item)
            except ValidationError as e:
                raise ValueError(f"Invalid Q&A item at index {i}: {e}\nItem: {item_data}")

        return qa_items

    def _extract_complete_objects(self, json_text: str, expected_count: int) -> str:
        """Extract complete JSON objects from potentially truncated text."""
        # Find all complete JSON objects
        objects = []
        start_idx = json_text.find("[")
        if start_idx < 0:
            return json_text
        
        current_pos = start_idx + 1  # Skip opening bracket
        bracket_depth = 0
        in_string = False
        escape_next = False
        obj_start = current_pos
        
        for i in range(current_pos, len(json_text)):
            char = json_text[i]
            
            if escape_next:
                escape_next = False
                continue
            
            if char == "\\":
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if not in_string:
                if char == "{":
                    if bracket_depth == 0:
                        obj_start = i
                    bracket_depth += 1
                elif char == "}":
                    bracket_depth -= 1
                    if bracket_depth == 0:
                        # Found complete object
                        obj_text = json_text[obj_start:i+1]
                        objects.append(obj_text)
                        if len(objects) >= expected_count:
                            break
                elif char == "," and bracket_depth == 0:
                    # Skip commas between objects
                    continue
        
        if objects:
            # Reconstruct array
            return "[" + ",".join(objects) + "]"
        return json_text

    def _fix_json_issues(self, json_text: str) -> str:
        """Fix common JSON issues."""
        # Remove trailing commas
        fixed = re.sub(r",\s*}", "}", json_text)
        fixed = re.sub(r",\s*]", "]", fixed)
        
        # Fix unterminated strings at the end
        # Count unclosed quotes
        quote_count = fixed.count('"')
        if quote_count % 2 != 0:
            # Odd number of quotes - string is unterminated
            # Find the last quote and close the string
            last_quote_idx = fixed.rfind('"')
            if last_quote_idx >= 0:
                # Check if it's inside a value (not a key)
                before_quote = fixed[:last_quote_idx]
                if ':' in before_quote:
                    # Likely an unterminated value, close it
                    fixed = fixed[:last_quote_idx + 1] + '"'
        
        # Fix incomplete objects at the end
        open_braces = fixed.count("{")
        close_braces = fixed.count("}")
        if open_braces > close_braces:
            # Add missing closing braces
            fixed += "}" * (open_braces - close_braces)
        
        # Fix incomplete array
        open_brackets = fixed.count("[")
        close_brackets = fixed.count("]")
        if open_brackets > close_brackets:
            fixed += "]"
        
        return fixed

    def _extract_complete_objects_from_text(self, text: str, expected_count: int) -> list[dict]:
        """Extract complete JSON objects from text, even if array is incomplete."""
        objects = []
        start_idx = text.find("[")
        if start_idx < 0:
            return []
        
        # Find complete objects using bracket matching
        current_pos = start_idx + 1
        bracket_depth = 0
        in_string = False
        escape_next = False
        obj_start = None
        
        for i in range(current_pos, len(text)):
            char = text[i]
            
            if escape_next:
                escape_next = False
                continue
            
            if char == "\\":
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if not in_string:
                if char == "{":
                    if bracket_depth == 0:
                        obj_start = i
                    bracket_depth += 1
                elif char == "}":
                    bracket_depth -= 1
                    if bracket_depth == 0 and obj_start is not None:
                        # Found complete object
                        try:
                            obj_text = text[obj_start:i+1]
                            obj = json.loads(obj_text)
                            objects.append(obj)
                            if len(objects) >= expected_count:
                                break
                        except json.JSONDecodeError:
                            # Skip invalid object
                            pass
                        obj_start = None
        
        return objects

    def _extract_objects_without_array(self, text: str, expected_count: int) -> list[dict]:
        """Extract complete JSON objects from text when no '[' array wrapper is present."""
        objects = []
        i = 0
        while i < len(text) and len(objects) < expected_count:
            start_idx = text.find("{", i)
            if start_idx < 0:
                break
            bracket_depth = 0
            in_string = False
            escape_next = False
            end_idx = -1
            for j in range(start_idx, len(text)):
                c = text[j]
                if escape_next:
                    escape_next = False
                    continue
                if c == "\\":
                    escape_next = True
                    continue
                if c == '"' and not escape_next:
                    in_string = not in_string
                    continue
                if not in_string:
                    if c == "{":
                        bracket_depth += 1
                    elif c == "}":
                        bracket_depth -= 1
                        if bracket_depth == 0:
                            end_idx = j + 1
                            break
            if end_idx > start_idx:
                try:
                    obj = json.loads(text[start_idx:end_idx])
                    if isinstance(obj, dict) and ("question" in obj or "題目" in obj or "id" in obj):
                        objects.append(obj)
                except json.JSONDecodeError:
                    pass
                i = end_idx
            else:
                i = start_idx + 1
        return objects
