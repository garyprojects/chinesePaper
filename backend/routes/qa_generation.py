"""API routes for Q&A generation."""

from __future__ import annotations

import asyncio
import json
import threading
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.qa_generator import QAGenerator

router = APIRouter(prefix="/generate_qa", tags=["qa_generation"])


class GenerateQARequest(BaseModel):
    """Request model for Q&A generation."""

    fitted_passage: str = Field(..., min_length=1, description="Fitted passage text (~200 chars)")
    model: str | None = Field(
        None, description="Ollama model (None = use default from models profile)"
    )
    style_profile_name: str | None = Field(
        None, description="Style profile name (None = canonical)"
    )
    question_count: int = Field(
        12, ge=10, le=13, description="Number of questions to generate (10-13)"
    )
    temperature: float = Field(0.4, ge=0.0, le=1.0, description="Temperature for generation")
    max_tokens: int | None = Field(
        None, ge=100, description="Maximum tokens for response (auto-calculated if None)"
    )


class GenerateQAResponse(BaseModel):
    """Response model for Q&A generation."""

    qa_set: dict | None = None
    total_marks: int | None = None
    distribution: dict[str, int] | None = None
    errors: list[str] = []
    warnings: list[str] = []


@router.post("/", response_model=GenerateQAResponse)
def generate_qa(request: GenerateQARequest) -> GenerateQAResponse:
    """Generate Q&A pairs from fitted passage.

    Args:
        request: Generate QA request

    Returns:
        Generated Q&A set response
    """
    try:
        model = request.model or "qwen3:8b"
        generator = QAGenerator(model=model)

        result = generator.generate_qa(
            passage=request.fitted_passage,
            question_count=request.question_count,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            style_profile_name=request.style_profile_name,
        )

        if result["qa_set"] is None:
            error_detail = ', '.join(result['errors'])
            # Include raw response snippet for debugging
            if result.get("raw_response"):
                raw_snippet = result["raw_response"][:500] if len(result["raw_response"]) > 500 else result["raw_response"]
                error_detail += f" | Raw response snippet: {raw_snippet}"
            raise HTTPException(
                status_code=500,
                detail=f"Q&A generation failed: {error_detail}",
            )

        qa_set = result["qa_set"]

        return GenerateQAResponse(
            qa_set=qa_set.model_dump(),
            total_marks=qa_set.total_marks,
            distribution=qa_set.get_distribution(),
            errors=result["errors"],
            warnings=result["warnings"],
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Q&A generation failed: {str(e)}")


def _serialize_result(result: dict) -> dict:
    """Build JSON-serializable response from generator result."""
    qa_set = result.get("qa_set")
    if qa_set is None:
        return {"qa_set": None, "errors": result.get("errors", []), "warnings": result.get("warnings", [])}
    return {
        "qa_set": qa_set.model_dump(),
        "total_marks": qa_set.total_marks,
        "distribution": qa_set.get_distribution(),
        "errors": result.get("errors", []),
        "warnings": result.get("warnings", []),
    }


@router.post("/stream")
async def generate_qa_stream(request: GenerateQARequest) -> StreamingResponse:
    """Generate Q&A with Server-Sent Events for real progress updates."""
    async def event_stream() -> AsyncIterator[str]:
        loop = asyncio.get_event_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def progress_callback(step_id: str, message: str) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, ("progress", step_id, message))

        def run_generator() -> None:
            try:
                model = request.model or "qwen3:8b"
                generator = QAGenerator(model=model)
                result = generator.generate_qa(
                    passage=request.fitted_passage,
                    question_count=request.question_count,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                    style_profile_name=request.style_profile_name,
                    progress_callback=progress_callback,
                )
                loop.call_soon_threadsafe(queue.put_nowait, ("result", result))
            except Exception as e:
                loop.call_soon_threadsafe(queue.put_nowait, ("error", str(e)))

        thread = threading.Thread(target=run_generator)
        thread.start()

        while True:
            event = await queue.get()
            kind = event[0]
            if kind == "progress":
                _, step_id, message = event
                data = json.dumps({"step": step_id, "message": message}, ensure_ascii=False)
                yield f"event: progress\ndata: {data}\n\n"
            elif kind == "result":
                _, result = event
                payload = _serialize_result(result)
                if payload.get("qa_set") is None:
                    err = json.dumps({"error": "Generation failed", "errors": payload.get("errors", [])}, ensure_ascii=False)
                    yield f"event: error\ndata: {err}\n\n"
                else:
                    yield f"event: result\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                break
            elif kind == "error":
                _, err_msg = event
                yield f"event: error\ndata: {json.dumps({'error': err_msg}, ensure_ascii=False)}\n\n"
                break

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
