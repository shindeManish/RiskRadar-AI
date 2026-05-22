-- Aura-Risk · supabase/schema.sql
-- Run in Supabase SQL editor or via `supabase db push`

-- Enable pgvector extension
create extension if not exists vector;

-- ── analyses ──────────────────────────────────────────────────────────────────
create table if not exists analyses (
  id                          uuid primary key default gen_random_uuid(),
  filename                    text        not null,
  status                      text        not null default 'processing',
  confidence_score            int,
  risk_level                  text,
  top_risk_factors            jsonb,
  executive_summary           text,
  mitigation_recommendations  jsonb,
  created_at                  timestamptz not null default now(),
  updated_at                  timestamptz not null default now()
);

create index if not exists analyses_status_idx on analyses (status);

-- ── chunks ────────────────────────────────────────────────────────────────────
create table if not exists chunks (
  id          bigserial   primary key,
  analysis_id uuid        not null references analyses(id) on delete cascade,
  content     text        not null,
  embedding   vector(1536),
  created_at  timestamptz not null default now()
);

create index if not exists chunks_analysis_id_idx on chunks (analysis_id);
create index if not exists chunks_embedding_idx   on chunks using ivfflat (embedding vector_cosine_ops);

-- ── RPC: similarity search ────────────────────────────────────────────────────
create or replace function match_chunks (
  query_embedding      vector(1536),
  match_count          int,
  filter_analysis_id   uuid
)
returns table (
  id      bigint,
  content text,
  similarity float
)
language sql stable
as $$
  select
    id,
    content,
    1 - (embedding <=> query_embedding) as similarity
  from chunks
  where analysis_id = filter_analysis_id
  order by embedding <=> query_embedding
  limit match_count;
$$;

-- ── Row Level Security ────────────────────────────────────────────────────────
alter table analyses enable row level security;
alter table chunks    enable row level security;

-- Service-role bypass (backend uses service key, no JWT needed)
create policy "service role full access on analyses"
  on analyses for all
  using (true)
  with check (true);

create policy "service role full access on chunks"
  on chunks for all
  using (true)
  with check (true);
