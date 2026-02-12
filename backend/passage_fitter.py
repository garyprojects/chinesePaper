"""Passage fitting module to crop/edit passages to ~200 Chinese characters."""

from __future__ import annotations

import re
from enum import Enum
from typing import Literal

try:
    import opencc
except ImportError:
    opencc = None


class FitMethod(str, Enum):
    """Method used for fitting passage."""

    HEURISTIC = "heuristic"
    LLM_COMPRESS = "llm"
    ACCEPT_SHORT = "accept_short"
    EXPAND = "expand"


class PassageFitter:
    """Fits Chinese passages to target length (~200 chars)."""

    # Chinese punctuation marks for sentence segmentation
    CHINESE_PUNCTUATION = r"[。！？；、，：]"
    SENTENCE_ENDINGS = r"[。！？]"
    SENTENCE_DELIMITERS = r"[。！？；]"

    def __init__(
        self,
        target_chars: int = 200,
        range_chars: tuple[int, int] = (180, 220),
        allow_llm_compress: bool = True,
        normalize_trad_simp: bool = False,
    ):
        """Initialize passage fitter.

        Args:
            target_chars: Target character count (default 200)
            range_chars: Acceptable range (min, max)
            allow_llm_compress: Whether to use LLM compression for long passages
            normalize_trad_simp: Whether to normalize Traditional/Simplified Chinese
        """
        self.target_chars = target_chars
        self.range_min, self.range_max = range_chars
        self.allow_llm_compress = allow_llm_compress
        self.normalize_trad_simp = normalize_trad_simp
        self.converter = None
        if normalize_trad_simp and opencc:
            # Default: Traditional to Simplified (can be changed)
            self.converter = opencc.OpenCC("t2s")

    def normalize_text(self, text: str) -> str:
        """Normalize text: full-width punctuation, trim spaces/newlines.

        Args:
            text: Original text

        Returns:
            Normalized text
        """
        # Remove excessive whitespace (keep single spaces)
        text = re.sub(r"\s+", " ", text)
        # Remove leading/trailing whitespace
        text = text.strip()
        # Normalize line breaks to spaces
        text = re.sub(r"\n+", " ", text)
        # Remove excessive spaces again
        text = re.sub(r" +", " ", text)

        # Optional: Traditional/Simplified normalization
        if self.normalize_trad_simp and self.converter:
            text = self.converter.convert(text)

        return text

    def count_chars(self, text: str, exclude_whitespace: bool = False) -> int:
        """Count Unicode characters in text.

        Args:
            text: Text to count
            exclude_whitespace: Whether to exclude whitespace characters

        Returns:
            Character count
        """
        if exclude_whitespace:
            return len(re.sub(r"\s", "", text))
        return len(text)

    def segment_sentences(self, text: str) -> list[tuple[str, int]]:
        """Segment text into sentences with their start positions.

        Args:
            text: Text to segment

        Returns:
            List of (sentence, start_pos) tuples
        """
        sentences = []
        start = 0

        # Find sentence boundaries
        for match in re.finditer(self.SENTENCE_DELIMITERS, text):
            end = match.end()
            sentence = text[start:end].strip()
            if sentence:
                sentences.append((sentence, start))
            start = end

        # Add remaining text if any
        if start < len(text):
            remaining = text[start:].strip()
            if remaining:
                sentences.append((remaining, start))

        return sentences

    def heuristic_crop(
        self,
        text: str,
        target: int | None = None,
    ) -> tuple[str, FitMethod, list[str]]:
        """Heuristically crop text to target length.

        Args:
            text: Text to crop
            target: Target character count (defaults to self.target_chars)

        Returns:
            Tuple of (cropped_text, method, notes)
        """
        if target is None:
            target = self.target_chars

        char_count = self.count_chars(text)
        notes = []

        # Case 1: Already in range
        if self.range_min <= char_count <= self.range_max:
            notes.append(f"Passage already in range ({char_count} chars)")
            return text, FitMethod.ACCEPT_SHORT, notes

        # Case 2: Too short (< 160)
        if char_count < 160:
            notes.append(
                f"Passage is short ({char_count} chars, target {target}). "
                "Consider expansion or accept as-is."
            )
            return text, FitMethod.ACCEPT_SHORT, notes

        # Case 3: Slightly over (200-240): trim to nearest sentence boundary
        if 200 <= char_count <= 240:
            sentences = self.segment_sentences(text)
            if not sentences:
                # No sentence boundaries found, trim at word boundary
                trimmed = text[:target]
                notes.append(f"Trimmed without sentence boundaries ({len(trimmed)} chars)")
                return trimmed, FitMethod.HEURISTIC, notes

            # Find best cutoff point
            best_text = text
            best_diff = abs(char_count - target)
            accumulated = ""

            for sentence, _ in sentences:
                test_text = accumulated + sentence
                test_count = self.count_chars(test_text)
                diff = abs(test_count - target)

                if test_count > target and accumulated:
                    # This sentence would exceed target, use previous accumulation
                    break

                accumulated = test_text
                if diff < best_diff:
                    best_diff = diff
                    best_text = test_text

            final_count = self.count_chars(best_text)
            notes.append(
                f"Trimmed from {char_count} to {final_count} chars "
                f"at sentence boundary (target {target})"
            )
            return best_text, FitMethod.HEURISTIC, notes

        # Case 4: Way over (> 240): needs LLM compression or aggressive trim
        if char_count > 240:
            if self.allow_llm_compress:
                notes.append(
                    f"Passage is long ({char_count} chars). "
                    "LLM compression recommended (not implemented in heuristic mode)."
                )
                # Fall back to aggressive trim for now
                sentences = self.segment_sentences(text)
                accumulated = ""
                for sentence, _ in sentences:
                    test_text = accumulated + sentence
                    if self.count_chars(test_text) > self.range_max:
                        break
                    accumulated = test_text

                if accumulated:
                    notes.append(f"Aggressively trimmed to {self.count_chars(accumulated)} chars")
                    return accumulated, FitMethod.HEURISTIC, notes
            else:
                # Aggressive trim without LLM
                sentences = self.segment_sentences(text)
                accumulated = ""
                for sentence, _ in sentences:
                    test_text = accumulated + sentence
                    if self.count_chars(test_text) > self.range_max:
                        break
                    accumulated = test_text

                if accumulated:
                    notes.append(f"Aggressively trimmed to {self.count_chars(accumulated)} chars")
                    return accumulated, FitMethod.HEURISTIC, notes

        # Fallback: return original
        notes.append(f"Could not fit passage (current: {char_count} chars)")
        return text, FitMethod.ACCEPT_SHORT, notes

    def quality_check(
        self,
        original: str,
        fitted: str,
    ) -> tuple[bool, list[str]]:
        """Check quality of fitted passage.

        Args:
            original: Original passage
            fitted: Fitted passage

        Returns:
            Tuple of (is_valid, warnings)
        """
        warnings = []
        is_valid = True

        # Check for dangling sentences (ends mid-sentence)
        fitted_sentences = self.segment_sentences(fitted)
        if fitted_sentences:
            last_sentence = fitted_sentences[-1][0]
            # Check if last sentence ends properly
            if not re.search(self.SENTENCE_ENDINGS, last_sentence):
                warnings.append("Last sentence may be incomplete (no ending punctuation)")
                # Not necessarily invalid, just a warning

        # Check character count is in range
        char_count = self.count_chars(fitted)
        if char_count < self.range_min:
            warnings.append(f"Passage is shorter than minimum ({char_count} < {self.range_min})")
        elif char_count > self.range_max:
            warnings.append(f"Passage exceeds maximum ({char_count} > {self.range_max})")
            is_valid = False

        # Check for consistency (basic check: no obvious truncation artifacts)
        if fitted and not original.startswith(fitted[:10]):
            warnings.append("Fitted passage may have been heavily edited")

        return is_valid, warnings

    def fit_passage(
        self,
        original_text: str,
        target_range: tuple[int, int] | None = None,
        register_hint: str | None = None,
    ) -> dict:
        """Fit passage to target length.

        Args:
            original_text: Original passage text
            target_range: Override range (min, max)
            register_hint: Hint about register/style (e.g., "classical", "modern")

        Returns:
            Dictionary with fitted_passage, char_count, method_used, notes, warnings
        """
        if target_range:
            self.range_min, self.range_max = target_range

        # Normalize
        normalized = self.normalize_text(original_text)
        notes = [f"Normalized text (original: {self.count_chars(original_text)} chars)"]

        # Fit
        fitted, method, fit_notes = self.heuristic_crop(normalized)
        notes.extend(fit_notes)

        # Quality check
        is_valid, warnings = self.quality_check(original_text, fitted)
        char_count = self.count_chars(fitted)

        result = {
            "fitted_passage": fitted,
            "char_count": char_count,
            "method_used": method.value,
            "notes": notes,
            "warnings": warnings,
            "is_valid": is_valid,
            "original_char_count": self.count_chars(original_text),
        }

        if register_hint:
            result["register_hint"] = register_hint

        return result
