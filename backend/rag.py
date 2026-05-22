"""
Aura-Risk · backend/rag.py
LangChain RAG pipeline — chunk, embed, upsert, and retrieve document content.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings

from config import settings
from database import Database

logger = logging.getLogger("aura_risk.rag")


@dataclass
class IngestResult:
    analysis_id: str
    chunk_count: int
    token_estimate: int


class RAGPipeline:
    """Chunking → embedding → pgvector upsert pipeline."""

    def __init__(self) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=512,
            chunk_overlap=64,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self._embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.OPENAI_API_KEY,
        )

    async def ingest(self, analysis_id: str, text: str) -> IngestResult:
        """Chunk text, embed, and upsert to Supabase pgvector."""
        chunks = self._splitter.split_text(text)
        logger.info("Split into %d chunks for analysis %s", len(chunks), analysis_id)

        # Embed in batches of 32 to respect rate limits
        batch_size = 32
        all_embeddings: list[list[float]] = []
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            vecs = await asyncio.to_thread(self._embeddings.embed_documents, batch)
            all_embeddings.extend(vecs)

        rows = [
            {"content": c, "embedding": e}
            for c, e in zip(chunks, all_embeddings)
        ]

        await Database.upsert_chunks(analysis_id, rows)
        logger.info("Upserted %d vectors for analysis %s", len(rows), analysis_id)

        token_estimate = sum(len(c.split()) for c in chunks)
        return IngestResult(
            analysis_id=analysis_id,
            chunk_count=len(chunks),
            token_estimate=token_estimate,
        )

    async def similarity_search(
        self, analysis_id: str, query: str, k: int = 8
    ) -> list[str]:
        query_vec = await asyncio.to_thread(self._embeddings.embed_query, query)
        return await Database.similarity_search(analysis_id, query_vec, k)
