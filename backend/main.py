"""
Aura-Risk · backend/main.py
FastAPI gateway — upload, stream, result endpoints.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from agents import AnalysisOrchestrator
from config import settings
from database import Database
from models import AnalysisRequest, AnalysisResult, HealthResponse
from security import PrivacyFirewall

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("aura_risk")

# ─── In-memory event queues (swap for Redis in production) ────────────────────

_event_queues: dict[str, asyncio.Queue] = {}


# ─── Application lifespan ─────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    logger.info("🚀 Aura-Risk API starting up")
    await Database.connect()
    yield
    await Database.disconnect()
    logger.info("🛑 Aura-Risk API shut down")


# ─── App factory ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="Aura-Risk API",
    version="1.0.0",
    description="Multi-Agent Financial Intelligence & Secure Analytics Suite",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Dependencies ─────────────────────────────────────────────────────────────


def get_firewall() -> PrivacyFirewall:
    return PrivacyFirewall()


def get_orchestrator() -> AnalysisOrchestrator:
    return AnalysisOrchestrator()


# ─── Helpers ──────────────────────────────────────────────────────────────────


async def _emit(analysis_id: str, event_type: str, payload: dict) -> None:
    """Push a typed event onto the SSE queue for a given analysis."""
    queue = _event_queues.get(analysis_id)
    if queue:
        await queue.put({"type": event_type, "data": payload})


async def _run_pipeline(
    analysis_id: str,
    raw_bytes: bytes,
    filename: str,
    user_query: str,
    firewall: PrivacyFirewall,
    orchestrator: AnalysisOrchestrator,
) -> None:
    """Background task: anonymise → ingest → orchestrate → persist."""
    try:
        # 1 ── Privacy Firewall
        await _emit(analysis_id, "agent_log", {
            "agent": "Privacy Firewall",
            "message": "Scanning document for PII…",
            "status": "running",
        })
        anonymised_text, manifest = await asyncio.to_thread(
            firewall.process_pdf_bytes, raw_bytes
        )
        redaction_count = len(manifest["redactions"])
        await _emit(analysis_id, "agent_log", {
            "agent": "Privacy Firewall",
            "message": f"Masked {redaction_count} sensitive entities.",
            "status": "done",
        })

        # 2 ── Agentic Mesh
        async def on_agent_event(agent: str, message: str, status: str) -> None:
            await _emit(analysis_id, "agent_log", {
                "agent": agent,
                "message": message,
                "status": status,
            })

        result: AnalysisResult = await orchestrator.run(
            analysis_id=analysis_id,
            anonymised_text=anonymised_text,
            user_query=user_query,
            filename=filename,
            event_callback=on_agent_event,
        )

        # 3 ── Persist result
        await Database.save_result(analysis_id, result)

        # 4 ── Signal completion
        await _emit(analysis_id, "complete", result.model_dump())

    except Exception as exc:  # noqa: BLE001
        logger.exception("Pipeline failure for %s", analysis_id)
        await _emit(analysis_id, "error", {"detail": str(exc)})
    finally:
        # Sentinel: tell the SSE generator to close
        queue = _event_queues.get(analysis_id)
        if queue:
            await queue.put(None)


# ─── Routes ───────────────────────────────────────────────────────────────────


@app.get("/api/v1/health", response_model=HealthResponse, tags=["Meta"])
async def health() -> HealthResponse:
    return HealthResponse(status="ok", version="1.0.0")


@app.post(
    "/api/v1/analyze",
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Analysis"],
    summary="Upload a financial document and start analysis.",
)
async def analyze(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(None),
    url: str = Form(None),
    user_query: str = Form("Perform a comprehensive financial risk assessment."),
    firewall: PrivacyFirewall = Depends(get_firewall),
    orchestrator: AnalysisOrchestrator = Depends(get_orchestrator),
) -> JSONResponse:
    if not file and not url:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either a PDF file or a URL.",
        )

    analysis_id = str(uuid.uuid4())
    _event_queues[analysis_id] = asyncio.Queue()

    if file:
        raw_bytes = await file.read()
        filename = file.filename or "document.pdf"
    else:
        import httpx  # lazy import — only needed for URL mode
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url)
            response.raise_for_status()
        raw_bytes = response.content
        filename = url.split("/")[-1] or "document.pdf"

    await Database.create_analysis_record(analysis_id, filename)

    background_tasks.add_task(
        _run_pipeline,
        analysis_id=analysis_id,
        raw_bytes=raw_bytes,
        filename=filename,
        user_query=user_query,
        firewall=firewall,
        orchestrator=orchestrator,
    )

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={"analysis_id": analysis_id, "message": "Analysis started."},
    )


@app.get(
    "/api/v1/stream/{analysis_id}",
    tags=["Analysis"],
    summary="Server-Sent Events stream of agent thought logs.",
)
async def stream(analysis_id: str) -> StreamingResponse:
    queue = _event_queues.get(analysis_id)
    if not queue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active analysis for this ID.",
        )

    async def event_generator() -> AsyncGenerator[str, None]:
        while True:
            event = await queue.get()
            if event is None:
                break
            yield f"data: {json.dumps(event)}\n\n"
        # Clean up
        _event_queues.pop(analysis_id, None)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get(
    "/api/v1/result/{analysis_id}",
    response_model=AnalysisResult,
    tags=["Analysis"],
    summary="Retrieve the final analysis result.",
)
async def result(analysis_id: str) -> AnalysisResult:
    record = await Database.get_result(analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found or analysis still in progress.",
        )
    return record


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower(),
    )
