# Aura-Risk: System Architecture

## Overview

Aura-Risk is a multi-agent financial intelligence platform that combines autonomous AI agents, secure PII-masking, RAG pipelines, and a spatial 3D UI to deliver deep-dive risk analysis on financial documents.

---

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          CLIENT (Next.js 15)                            │
│                                                                         │
│  ┌──────────────┐    ┌────────────────────┐    ┌─────────────────────┐ │
│  │  Upload PDF  │    │  Agent Thought Log  │    │   3D Risk Orb       │ │
│  │  or URL      │    │  (SSE stream)       │    │   (React Three      │ │
│  │              │    │                     │    │    Fiber + GLSL)    │ │
│  └──────┬───────┘    └─────────┬──────────┘    └─────────┬───────────┘ │
│         │                      │ ← real-time events       │ ← risk score│
└─────────┼──────────────────────┼──────────────────────────┼────────────┘
          │ HTTP POST            │ SSE /stream              │ JSON
          ▼                      ▼                          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend (Python 3.12)                    │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  POST /api/v1/analyze                                            │  │
│  │  ┌──────────────────────────────────────────────────────────┐   │  │
│  │  │  1. PRIVACY FIREWALL  (security.py)                      │   │  │
│  │  │     ├─ PDF Text Extraction (PyMuPDF)                     │   │  │
│  │  │     ├─ spaCy NER  → mask PERSON, ORG, GPE entities       │   │  │
│  │  │     └─ Regex      → mask account#, SSN, card numbers     │   │  │
│  │  └────────────────────────┬─────────────────────────────────┘   │  │
│  │                           │ anonymized text                      │  │
│  │  ┌────────────────────────▼─────────────────────────────────┐   │  │
│  │  │  2. VECTOR INGESTION  (rag.py)                           │   │  │
│  │  │     ├─ Chunk text (RecursiveCharacterTextSplitter)        │   │  │
│  │  │     ├─ Embed  (OpenAI text-embedding-3-small)            │   │  │
│  │  │     └─ Upsert → Supabase pgvector                        │   │  │
│  │  └────────────────────────┬─────────────────────────────────┘   │  │
│  │                           │ collection_id                        │  │
│  │  ┌────────────────────────▼─────────────────────────────────┐   │  │
│  │  │  3. AGENTIC MESH  (agents.py  via CrewAI)                │   │  │
│  │  │                                                           │   │  │
│  │  │   ┌─────────────────────────────────────────────────┐   │   │  │
│  │  │   │  Manager Agent                                  │   │   │  │
│  │  │   │  • Decomposes user query into sub-tasks         │   │   │  │
│  │  │   │  • Assigns tasks to Researcher & Auditor        │   │   │  │
│  │  │   │  • Collects results → Synthesis Agent           │   │   │  │
│  │  │   └────────┬──────────────────────┬────────────────┘   │   │  │
│  │  │            │                      │                     │   │  │
│  │  │   ┌────────▼───────┐    ┌─────────▼──────────┐        │   │  │
│  │  │   │ Research Agent │    │   Audit Agent       │        │   │  │
│  │  │   │ • Serper/Tavily│    │   • RAG on vectors  │        │   │  │
│  │  │   │   web search   │    │   • Supabase query  │        │   │  │
│  │  │   │ • Market news  │    │   • Red flag detect │        │   │  │
│  │  │   │   retrieval    │    │   • D/E ratio, etc  │        │   │  │
│  │  │   └────────┬───────┘    └─────────┬──────────┘        │   │  │
│  │  │            │                      │                     │   │  │
│  │  │   ┌────────▼──────────────────────▼────────────────┐   │   │  │
│  │  │   │  Synthesis Agent                                │   │   │  │
│  │  │   │  • Merges market + audit findings               │   │   │  │
│  │  │   │  • Calculates Confidence Score (0–100)          │   │   │  │
│  │  │   │  • Assigns Risk Level (LOW/MEDIUM/HIGH/CRITICAL)│   │   │  │
│  │  │   │  • Generates executive summary                  │   │   │  │
│  │  │   └─────────────────────────────────────────────────┘   │   │  │
│  │  └────────────────────────────────────────────────────────  │   │  │
│  └──────────────────────────────────────────────────────────────┘  │  │
└─────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    Supabase (PostgreSQL + pgvector)                      │
│                                                                         │
│  tables:                                                                │
│  ├─ documents       (id, user_id, filename, created_at, status)        │
│  ├─ chunks          (id, doc_id, content, embedding vector(1536))      │
│  └─ analyses        (id, doc_id, risk_level, score, summary, agents)   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Module Responsibilities

### `backend/security.py` — Privacy Firewall
- Extracts raw text from uploaded PDFs via PyMuPDF
- Runs spaCy `en_core_web_trf` NER to detect `PERSON`, `ORG`, `GPE`, `MONEY`, `CARDINAL`
- Applies regex patterns for: SSNs, credit card numbers, IBANs, account numbers, phone numbers, email addresses
- Replaces each detected entity with a typed placeholder: `[PERSON_1]`, `[ACCT_XXXX]`
- Returns anonymized text + a redaction manifest for audit logging

### `backend/rag.py` — Vector Store Ingestion
- Chunks anonymized text with `RecursiveCharacterTextSplitter` (chunk_size=512, overlap=64)
- Generates embeddings with OpenAI `text-embedding-3-small`
- Upserts into Supabase `chunks` table using `pgvector`
- Provides `similarity_search()` for Audit Agent's RAG queries

### `backend/agents.py` — CrewAI Agentic Mesh
| Agent | Role | Tools |
|-------|------|-------|
| Manager | Orchestrator | `decompose_query`, `delegate_task` |
| Researcher | Web intelligence | `SerperDevTool`, `TavilySearchTool` |
| Auditor | Document RAG | `SupabaseRAGTool`, `RedFlagDetector` |
| Synthesizer | Score + summary | `ConfidenceScorer`, `LLMSummarizer` |

### `backend/main.py` — FastAPI Gateway
- `POST /api/v1/analyze` — Accepts multipart PDF or URL, returns `analysis_id`
- `GET /api/v1/stream/{analysis_id}` — Server-Sent Events stream of agent thoughts
- `GET /api/v1/result/{analysis_id}` — Final JSON payload with risk score + summary
- `GET /api/v1/health` — Liveness probe

### `frontend/components/RiskOrb.tsx`
- React Three Fiber canvas with custom GLSL vertex shader
- Uniform `uRiskScore` drives displacement amplitude (smooth sphere → jagged spikes)
- Uniform `uRiskColor` interpolates `#00FF88` → `#FFD700` → `#FF003C`
- Pulsing `pointLight` simulates bio-luminescent heartbeat

### `frontend/dashboard/page.tsx`
- Bento grid layout: Orb (left 40%) + Agent Log (top-right) + Metrics (bottom-right)
- SSE consumer via `EventSource` updates agent thought log in real time
- Framer Motion `AnimatePresence` for card stagger and camera transition after analysis

---

## Security Model

1. **PII never persists** — raw uploaded text is anonymized in-memory before any DB write
2. **Redaction manifest** is stored encrypted (AES-256) separately from chunks
3. **API keys** injected via environment variables, never logged
4. **Supabase RLS** (Row-Level Security) enforces per-user data isolation
5. **CORS** restricted to frontend origin in production

---

## Environment Variables

```bash
# AI
OPENAI_API_KEY=
SERPER_API_KEY=
TAVILY_API_KEY=

# Database
SUPABASE_URL=
SUPABASE_SERVICE_KEY=

# Security
REDACTION_SECRET_KEY=        # AES key for encrypting manifests
ALLOWED_ORIGINS=https://aura-risk.vercel.app

# App
ENVIRONMENT=production
LOG_LEVEL=INFO
```

---

## Scalability Notes

- FastAPI runs with `uvicorn --workers 4` behind an Nginx reverse proxy
- CrewAI tasks execute in an `asyncio` thread pool to avoid blocking the event loop
- Supabase connection pooled via `asyncpg` + PgBouncer
- Frontend deployed on Vercel Edge Network; API on Railway or Fly.io
