# Aura-Risk — Multi-Agent Financial Intelligence & Secure Analytics Suite

> Autonomous deep-dive financial risk analysis, powered by a CrewAI multi-agent mesh, a LangChain RAG pipeline, a PII-masking Privacy Firewall, and a spatial 3D dashboard.

---

## Architecture

```
User Upload (PDF / URL)
       │
       ▼
┌─────────────────┐
│ Privacy Firewall│  spaCy NER + Regex — masks PII before any AI touch
└────────┬────────┘
         │ anonymised text
         ▼
┌─────────────────┐
│   RAG Ingest    │  LangChain chunker → OpenAI embeddings → Supabase pgvector
└────────┬────────┘
         │ collection_id
         ▼
┌──────────────────────────────────────────┐
│            CrewAI Agentic Mesh           │
│                                          │
│  Manager → Research Agent (Serper/web)   │
│          → Audit Agent (RAG + red flags) │
│          → Synthesis Agent (score+summary│
└────────┬─────────────────────────────────┘
         │ SSE thought stream
         ▼
┌─────────────────┐
│  Next.js 15 UI  │  Bento Grid + 3D Risk Orb (React Three Fiber)
└─────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- A [Supabase](https://supabase.com) project with pgvector enabled
- OpenAI API key
- Serper API key (https://serper.dev)

---

### 1. Supabase Setup

In the Supabase SQL editor, run:

```sql
-- supabase/schema.sql
```

This creates the `analyses` and `chunks` tables plus the `match_chunks` RPC function.

---

### 2. Backend

```bash
cd backend
cp .env.example .env
# Fill in OPENAI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY, SERPER_API_KEY

pip install -r requirements.txt
python -m spacy download en_core_web_sm

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API docs available at `http://localhost:8000/docs`

---

### 3. Frontend

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000
```

---

### 4. Docker (full stack)

```bash
cp backend/.env.example backend/.env  # fill in secrets
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend:  http://localhost:8000

---

## File Map

```
aura-risk/
├── system_architecture.md          # Full data-flow diagram
├── docker-compose.yml
├── supabase/
│   └── schema.sql                  # pgvector tables + RPC
├── backend/
│   ├── main.py                     # FastAPI server (upload, SSE, result)
│   ├── agents.py                   # CrewAI Manager / Research / Audit / Synthesis
│   ├── security.py                 # PII Firewall (spaCy NER + Regex)
│   ├── rag.py                      # LangChain RAG pipeline
│   ├── database.py                 # Supabase async client
│   ├── models.py                   # Pydantic schemas
│   ├── config.py                   # pydantic-settings
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
└── frontend/
    ├── app/
    │   ├── layout.tsx              # Root App Router layout
    │   └── globals.css             # Cyber-Minimalism tokens
    ├── dashboard/
    │   └── page.tsx                # Main Bento Grid dashboard
    ├── components/
    │   └── RiskOrb.tsx             # Three.js / R3F 3D Risk Orb (GLSL shaders)
    ├── tailwind.config.ts
    ├── next.config.ts
    ├── package.json
    └── Dockerfile
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/analyze` | Upload PDF or URL, returns `analysis_id` |
| `GET`  | `/api/v1/stream/{id}` | SSE stream of agent thought logs |
| `GET`  | `/api/v1/result/{id}` | Final JSON result |
| `GET`  | `/api/v1/health` | Liveness probe |

### Example

```bash
# Upload a PDF
curl -X POST http://localhost:8000/api/v1/analyze \
  -F "file=@annual_report.pdf" \
  -F "user_query=Identify all debt covenant risks"

# Stream agent logs
curl -N http://localhost:8000/api/v1/stream/<analysis_id>

# Fetch result
curl http://localhost:8000/api/v1/result/<analysis_id>
```

---

## Design Language

- **Palette**: Deep Obsidian `#050505` · Electric Cyan `#00F0FF` · Warning Crimson `#FF003C`
- **Layout**: Bento Grid + Cyber-Minimalism — 12-column responsive grid
- **Typography**: DM Sans (body) + Space Mono (data/code)
- **3D**: React Three Fiber orb with custom GLSL vertex shader — smooth sphere morphs to jagged spikes as risk increases

---

## Security Notes

1. Raw text is anonymised **in-memory** — no PII ever written to the database
2. Redaction manifest stored encrypted (AES-256) separately from embeddings
3. Supabase Row Level Security enforces data isolation
4. API keys are environment variables, never logged or serialised
