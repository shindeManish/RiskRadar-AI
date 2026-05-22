"""
Aura-Risk · backend/database.py
Async Supabase client — document storage, vector search, analysis persistence.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from supabase._async.client import AsyncClient, create_client

from config import settings
from models import AnalysisResult, RiskLevel, RedFlag

logger = logging.getLogger("aura_risk.database")

_client: AsyncClient | None = None


class Database:
    @classmethod
    async def connect(cls) -> None:
        global _client
        _client = await create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
        logger.info("Supabase connection established.")

    @classmethod
    async def disconnect(cls) -> None:
        logger.info("Supabase connection closed.")

    @classmethod
    def _get(cls) -> AsyncClient:
        if _client is None:
            raise RuntimeError("Database not connected — call Database.connect() first.")
        return _client

    # ── Document lifecycle ────────────────────────────────────────────────────

    @classmethod
    async def create_analysis_record(cls, analysis_id: str, filename: str) -> None:
        await cls._get().table("analyses").insert({
            "id": analysis_id,
            "filename": filename,
            "status": "processing",
        }).execute()

    @classmethod
    async def save_result(cls, analysis_id: str, result: AnalysisResult) -> None:
        await cls._get().table("analyses").update({
            "status": "complete",
            "confidence_score": result.confidence_score,
            "risk_level": result.risk_level.value,
            "top_risk_factors": json.dumps([f.model_dump() for f in result.top_risk_factors]),
            "executive_summary": result.executive_summary,
            "mitigation_recommendations": json.dumps(result.mitigation_recommendations),
        }).eq("id", analysis_id).execute()

    @classmethod
    async def get_result(cls, analysis_id: str) -> AnalysisResult | None:
        response = await cls._get().table("analyses").select("*").eq("id", analysis_id).single().execute()
        if not response.data:
            return None
        row: dict[str, Any] = response.data
        if row.get("status") != "complete":
            return None
        return AnalysisResult(
            analysis_id=row["id"],
            filename=row["filename"],
            confidence_score=row["confidence_score"],
            risk_level=RiskLevel(row["risk_level"]),
            top_risk_factors=[RedFlag(**f) for f in json.loads(row["top_risk_factors"] or "[]")],
            executive_summary=row["executive_summary"] or "",
            mitigation_recommendations=json.loads(row["mitigation_recommendations"] or "[]"),
        )

    # ── Vector store ──────────────────────────────────────────────────────────

    @classmethod
    async def upsert_chunks(
        cls, analysis_id: str, chunks: list[dict[str, Any]]
    ) -> None:
        """Insert text chunks with their embeddings into the vector store."""
        rows = [{"analysis_id": analysis_id, **chunk} for chunk in chunks]
        await cls._get().table("chunks").insert(rows).execute()

    @classmethod
    async def similarity_search(
        cls, analysis_id: str, query_vector: list[float], k: int = 8
    ) -> list[str]:
        """Return top-k most similar chunks for a given query embedding."""
        response = await cls._get().rpc(
            "match_chunks",
            {
                "query_embedding": query_vector,
                "match_count": k,
                "filter_analysis_id": analysis_id,
            },
        ).execute()
        return [row["content"] for row in (response.data or [])]
