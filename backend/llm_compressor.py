"""LLM-based passage compression using Ollama."""

from __future__ import annotations

import json
from typing import Any

import httpx


class LLMCompressor:
    """Compress passages using Ollama LLM."""

    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        model: str = "qwen3:8b",
        timeout: float = 60.0,
    ):
        """Initialize LLM compressor.

        Args:
            ollama_host: Ollama API host URL
            model: Model name to use
            timeout: Request timeout in seconds
        """
        self.ollama_host = ollama_host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def compress_passage(
        self,
        passage: str,
        target_chars: int = 200,
        target_range: tuple[int, int] = (180, 220),
        register_hint: str | None = None,
    ) -> dict[str, Any]:
        """Compress passage using LLM.

        Args:
            passage: Original passage
            target_chars: Target character count
            target_range: Acceptable range (min, max)
            register_hint: Register/style hint (e.g., "classical", "traditional")

        Returns:
            Dictionary with compressed_passage, char_count, notes, error (if any)
        """
        prompt = self._build_compression_prompt(
            passage, target_chars, target_range, register_hint
        )

        try:
            response = self._call_ollama(prompt)
            compressed = response.strip()

            # Extract JSON if wrapped
            if compressed.startswith("```json"):
                compressed = compressed.split("```json")[1].split("```")[0].strip()
            elif compressed.startswith("```"):
                compressed = compressed.split("```")[1].split("```")[0].strip()

            # Try to parse as JSON
            try:
                data = json.loads(compressed)
                if isinstance(data, dict) and "compressed_passage" in data:
                    compressed = data["compressed_passage"]
            except json.JSONDecodeError:
                pass  # Not JSON, use as-is

            char_count = len(compressed)

            return {
                "compressed_passage": compressed,
                "char_count": char_count,
                "notes": [
                    f"LLM compressed from {len(passage)} to {char_count} chars",
                    f"Target was {target_chars} (range {target_range[0]}-{target_range[1]})",
                ],
                "error": None,
            }
        except Exception as e:
            return {
                "compressed_passage": passage,  # Fallback to original
                "char_count": len(passage),
                "notes": [f"LLM compression failed: {str(e)}"],
                "error": str(e),
            }

    def _build_compression_prompt(
        self,
        passage: str,
        target_chars: int,
        target_range: tuple[int, int],
        register_hint: str | None,
    ) -> str:
        """Build compression prompt for LLM."""
        register_instruction = ""
        if register_hint:
            register_instruction = f" Maintain {register_hint} register/style."

        prompt = f"""請將以下中文段落壓縮至約{target_chars}字（範圍：{target_range[0]}-{target_range[1]}字），要求：
1. 保留所有關鍵事實和情節
2. 不得添加新內容或事實
3. 保持連貫性和可讀性
4. 保持原文的語體風格{register_instruction}
5. 只輸出壓縮後的段落，不要添加說明或註釋

原文：
{passage}

壓縮後的段落："""

        return prompt

    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API for generation."""
        url = f"{self.ollama_host}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,  # Lower temperature for more consistent compression
                "top_p": 0.9,
            },
        }

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()

            if "response" in result:
                return result["response"]
            else:
                raise ValueError(f"Unexpected Ollama response: {result}")
