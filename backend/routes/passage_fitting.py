"""API routes for passage fitting."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.llm_compressor import LLMCompressor
from backend.passage_fitter import PassageFitter

router = APIRouter(prefix="/fit_passage", tags=["passage_fitting"])


class FitPassageRequest(BaseModel):
    """Request model for passage fitting."""

    original_text: str = Field(..., min_length=1, description="Original passage text")
    model: str | None = Field(
        None, description="Ollama model for LLM compression (None = use default)"
    )
    target_range: list[int] | None = Field(
        None, min_length=2, max_length=2, description="Target range [min, max]"
    )
    allow_llm_compress: bool = Field(
        True, description="Whether to allow LLM compression for long passages"
    )
    register_hint: str | None = Field(
        None, description="Register/style hint (e.g., 'classical', 'traditional')"
    )
    normalize_trad_simp: bool = Field(
        False, description="Whether to normalize Traditional/Simplified Chinese"
    )


class FitPassageResponse(BaseModel):
    """Response model for passage fitting."""

    fitted_passage: str
    char_count: int
    method_used: str
    notes: list[str]
    warnings: list[str]
    is_valid: bool
    original_char_count: int
    register_hint: str | None = None


@router.post("/", response_model=FitPassageResponse)
def fit_passage(request: FitPassageRequest) -> FitPassageResponse:
    """Fit a passage to target length (~200 chars).

    Args:
        request: Fit passage request

    Returns:
        Fitted passage response
    """
    try:
        # Determine target range
        if request.target_range:
            target_range = tuple(request.target_range)
            target_chars = (target_range[0] + target_range[1]) // 2
        else:
            target_range = (180, 220)
            target_chars = 200

        # Initialize fitter
        fitter = PassageFitter(
            target_chars=target_chars,
            range_chars=target_range,
            allow_llm_compress=request.allow_llm_compress,
            normalize_trad_simp=request.normalize_trad_simp,
        )

        # Fit passage
        result = fitter.fit_passage(
            original_text=request.original_text,
            target_range=target_range if request.target_range else None,
            register_hint=request.register_hint,
        )

        # If result is too long and LLM compression is allowed, try LLM compression
        if (
            request.allow_llm_compress
            and result["char_count"] > target_range[1]
            and result["method_used"] == "heuristic"
        ):
            try:
                model = request.model or "qwen3:8b"
                compressor = LLMCompressor(model=model)
                llm_result = compressor.compress_passage(
                    passage=result["fitted_passage"],
                    target_chars=target_chars,
                    target_range=target_range,
                    register_hint=request.register_hint,
                )

                if not llm_result.get("error"):
                    # Update result with LLM-compressed version
                    result["fitted_passage"] = llm_result["compressed_passage"]
                    result["char_count"] = llm_result["char_count"]
                    result["method_used"] = "llm"
                    result["notes"].extend(llm_result["notes"])
                else:
                    result["warnings"].append(
                        f"LLM compression failed: {llm_result['error']}, using heuristic result"
                    )
            except Exception as e:
                result["warnings"].append(f"LLM compression error: {str(e)}, using heuristic result")

        return FitPassageResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Passage fitting failed: {str(e)}")
