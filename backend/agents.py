"""
Aura-Risk · backend/agents.py
CrewAI multi-agent orchestration — Manager, Researcher, Auditor, Synthesizer.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Coroutine

from crewai import Agent, Crew, Process, Task
from crewai.tools import BaseTool
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel, Field

from config import settings
from database import Database
from models import AnalysisResult, RedFlag, RiskLevel

logger = logging.getLogger("aura_risk.agents")

# ─── Type alias ───────────────────────────────────────────────────────────────

EventCallback = Callable[[str, str, str], Coroutine[Any, Any, None]]

# ─── LLM shared instance ──────────────────────────────────────────────────────

_llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.1,
    api_key=settings.OPENAI_API_KEY,
)

# ─── Custom Tools ─────────────────────────────────────────────────────────────


class SupabaseRAGTool(BaseTool):
    """Retrieve relevant document chunks from the pgvector store."""

    name: str = "supabase_rag_retrieval"
    description: str = (
        "Search the uploaded financial document for information relevant to a query. "
        "Returns the top-k most semantically similar text chunks."
    )
    analysis_id: str = Field(..., description="The analysis session ID.")

    def _run(self, query: str, k: int = 8) -> str:  # type: ignore[override]
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.OPENAI_API_KEY,
        )
        query_vec = embeddings.embed_query(query)

        # Synchronous wrapper — runs inside CrewAI's thread
        loop = asyncio.new_event_loop()
        try:
            chunks = loop.run_until_complete(
                Database.similarity_search(
                    analysis_id=self.analysis_id,
                    query_vector=query_vec,
                    k=k,
                )
            )
        finally:
            loop.close()

        if not chunks:
            return "No relevant content found in the document."
        return "\n\n---\n\n".join(chunks)


class RedFlagDetectorTool(BaseTool):
    """Scan document context for quantitative financial red flags."""

    name: str = "red_flag_detector"
    description: str = (
        "Analyse a block of financial text to identify red flags such as: "
        "debt-to-equity ratio > 3, negative free cash flow, going-concern notes, "
        "revenue declining YoY > 20%, litigation provisions, or auditor qualifications."
    )

    def _run(self, text: str) -> str:  # type: ignore[override]
        red_flags: list[str] = []

        checks = [
            ("debt.{0,30}equity", "High debt-to-equity ratio detected"),
            (r"going.concern", "Going-concern note found"),
            (r"negative.{0,20}cash.flow|cash.flow.{0,20}negative", "Negative cash flow indicator"),
            (r"material.weakness", "Material weakness in internal controls"),
            (r"audit.{0,20}qualification|qualified.opinion", "Auditor qualification present"),
            (r"litigation|legal.proceedings|class.action", "Significant litigation exposure"),
            (r"impairment.{0,30}goodwill", "Goodwill impairment noted"),
            (r"revenue.{0,30}declin|declining.{0,30}revenue", "Revenue decline detected"),
            (r"covenant.{0,20}breach|default.{0,20}risk", "Covenant breach risk"),
            (r"related.party.transaction", "Related-party transactions present"),
        ]

        import re

        lower = text.lower()
        for pattern, label in checks:
            if re.search(pattern, lower):
                red_flags.append(label)

        if not red_flags:
            return "No quantitative red flags detected in this passage."
        return "RED FLAGS IDENTIFIED:\n" + "\n".join(f"• {f}" for f in red_flags)


class SerperWebSearchTool(BaseTool):
    """Real-time market intelligence via Serper API."""

    name: str = "serper_web_search"
    description: str = (
        "Search the web for recent financial news, market trends, and analyst reports "
        "relevant to a company, sector, or economic topic."
    )

    def _run(self, query: str) -> str:  # type: ignore[override]
        import httpx

        response = httpx.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": settings.SERPER_API_KEY, "Content-Type": "application/json"},
            json={"q": query, "num": 10},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

        results = data.get("organic", [])[:5]
        if not results:
            return "No search results found."

        formatted = []
        for r in results:
            formatted.append(
                f"**{r.get('title', 'N/A')}**\n"
                f"{r.get('snippet', '')}\n"
                f"Source: {r.get('link', '')}"
            )
        return "\n\n".join(formatted)


# ─── Agent Definitions ────────────────────────────────────────────────────────


def _build_manager_agent() -> Agent:
    return Agent(
        role="Chief Risk Intelligence Officer",
        goal=(
            "Decompose the user's financial risk query into precise sub-tasks, "
            "delegate them to the Research and Audit agents, then collate findings "
            "for the Synthesis agent to produce an actionable risk report."
        ),
        backstory=(
            "You are a former Goldman Sachs Managing Director with 20 years of experience "
            "in credit risk, M&A due diligence, and regulatory compliance across 40+ countries. "
            "You have an uncanny ability to identify which questions matter most and assign them "
            "to the right specialist. You communicate with clinical precision."
        ),
        llm=_llm,
        verbose=True,
        allow_delegation=True,
    )


def _build_researcher_agent() -> Agent:
    return Agent(
        role="Global Market Intelligence Analyst",
        goal=(
            "Retrieve and synthesise the latest financial news, sector trends, macro-economic "
            "indicators, and analyst sentiment relevant to the document's subject matter."
        ),
        backstory=(
            "You trained as a quantitative economist at the IMF before moving to Bloomberg's "
            "market intelligence desk. You have an obsessive eye for emerging macro risks — "
            "currency contagion, supply-chain disruption, central bank policy shifts — "
            "that traditional financial models miss. You ALWAYS cite your sources."
        ),
        tools=[SerperWebSearchTool()],
        llm=_llm,
        verbose=True,
    )


def _build_auditor_agent(analysis_id: str) -> Agent:
    return Agent(
        role="Forensic Financial Auditor",
        goal=(
            "Perform deep RAG retrieval on the uploaded document to surface hidden financial "
            "red flags, accounting irregularities, and covenant breaches. Quantify findings."
        ),
        backstory=(
            "You spent 15 years as a forensic accountant at the SEC's Enforcement Division, "
            "uncovering Enron-scale frauds. You read balance sheets the way poets read verse — "
            "finding meaning in what's absent as much as what's present. "
            "You never speculate; every finding must be traced to a source passage."
        ),
        tools=[
            SupabaseRAGTool(analysis_id=analysis_id),
            RedFlagDetectorTool(),
        ],
        llm=_llm,
        verbose=True,
    )


def _build_synthesizer_agent() -> Agent:
    return Agent(
        role="Risk Synthesis & Scoring Engine",
        goal=(
            "Integrate market intelligence and document audit findings to calculate "
            "a Confidence Score (0–100) and assign a Risk Level. "
            "Produce a concise, board-ready executive summary."
        ),
        backstory=(
            "You are a hybrid of a Moody's credit analyst and a McKinsey risk strategist. "
            "You distil complexity into signal. Your risk scores are calibrated on 10,000+ "
            "historical corporate defaults. You communicate in bullet-points and metrics — "
            "never vague prose."
        ),
        llm=_llm,
        verbose=True,
    )


# ─── Task Definitions ─────────────────────────────────────────────────────────


def _build_tasks(
    user_query: str,
    filename: str,
    manager: Agent,
    researcher: Agent,
    auditor: Agent,
    synthesizer: Agent,
) -> list[Task]:
    research_task = Task(
        description=(
            f"CONTEXT: Analysing financial document '{filename}'.\n"
            f"USER QUERY: {user_query}\n\n"
            "1. Identify the company/sector from any available context clues.\n"
            "2. Search for the latest news, analyst ratings, and macro risks for this entity.\n"
            "3. Summarise 5–7 key external risk factors with supporting evidence.\n"
            "4. Note any recent events (earnings misses, regulatory actions, debt downgrades)."
        ),
        agent=researcher,
        expected_output=(
            "A structured market intelligence report with numbered risk factors, "
            "source citations, and a brief macro-economic context section."
        ),
    )

    audit_task = Task(
        description=(
            f"CONTEXT: Analysing financial document '{filename}'.\n"
            f"USER QUERY: {user_query}\n\n"
            "1. Retrieve key financial passages: balance sheet, income statement, cash flow, notes.\n"
            "2. Run the red-flag detector on retrieved passages.\n"
            "3. Calculate or estimate: Debt/Equity ratio, Current Ratio, Interest Coverage.\n"
            "4. Flag any going-concern language, auditor qualifications, or material weaknesses.\n"
            "5. Note off-balance-sheet liabilities and related-party transactions."
        ),
        agent=auditor,
        expected_output=(
            "A forensic audit report listing all red flags with exact document references, "
            "quantified metrics where possible, and a severity rating (Low/Medium/High/Critical) "
            "for each finding."
        ),
    )

    synthesis_task = Task(
        description=(
            "Using the Market Intelligence Report and the Forensic Audit Report:\n\n"
            "1. Assign a Confidence Score (0–100) where 100 = maximum certainty of risk.\n"
            "   Formula hint: weight internal audit findings (60%) + external market risks (40%).\n"
            "2. Assign a Risk Level: LOW (<25), MEDIUM (25–50), HIGH (50–75), CRITICAL (>75).\n"
            "3. List the top 5 risk factors ranked by severity.\n"
            "4. Write a 150-word executive summary suitable for a CFO or board presentation.\n"
            "5. Provide 3 actionable mitigation recommendations.\n\n"
            "OUTPUT FORMAT (JSON):\n"
            "{\n"
            '  "confidence_score": <int 0-100>,\n'
            '  "risk_level": "<LOW|MEDIUM|HIGH|CRITICAL>",\n'
            '  "top_risk_factors": [{"title": "...", "severity": "...", "detail": "..."}],\n'
            '  "executive_summary": "...",\n'
            '  "mitigation_recommendations": ["...", "...", "..."]\n'
            "}"
        ),
        agent=synthesizer,
        expected_output="A valid JSON object matching the schema above.",
        context=[research_task, audit_task],
    )

    return [research_task, audit_task, synthesis_task]


# ─── Orchestrator ─────────────────────────────────────────────────────────────


class AnalysisOrchestrator:
    """Async wrapper around CrewAI that emits real-time agent events."""

    async def run(
        self,
        analysis_id: str,
        anonymised_text: str,
        user_query: str,
        filename: str,
        event_callback: EventCallback,
    ) -> AnalysisResult:
        manager = _build_manager_agent()
        researcher = _build_researcher_agent()
        auditor = _build_auditor_agent(analysis_id)
        synthesizer = _build_synthesizer_agent()

        tasks = _build_tasks(user_query, filename, manager, researcher, auditor, synthesizer)

        # Emit start events
        for agent_name in ["Research Agent", "Audit Agent"]:
            await event_callback(agent_name, "Task assigned by Manager.", "queued")

        await event_callback("Research Agent", "Fetching real-time market intelligence…", "running")
        await event_callback("Audit Agent", "Performing RAG retrieval on document…", "running")

        crew = Crew(
            agents=[manager, researcher, auditor, synthesizer],
            tasks=tasks,
            process=Process.sequential,
            verbose=True,
            manager_llm=_llm,
        )

        # Run in a thread to avoid blocking asyncio event loop
        raw_output: str = await asyncio.to_thread(crew.kickoff)

        await event_callback("Research Agent", "Market analysis complete.", "done")
        await event_callback("Audit Agent", "Document audit complete.", "done")
        await event_callback("Synthesis Agent", "Calculating risk score and writing summary…", "running")

        result = self._parse_output(raw_output, analysis_id, filename)

        await event_callback("Synthesis Agent", f"Risk Level: {result.risk_level} | Score: {result.confidence_score}", "done")

        return result

    @staticmethod
    def _parse_output(raw: str, analysis_id: str, filename: str) -> AnalysisResult:
        import json, re

        # Extract JSON block from crew output
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            logger.warning("Could not parse JSON from crew output; using fallback.")
            return AnalysisResult(
                analysis_id=analysis_id,
                filename=filename,
                confidence_score=50,
                risk_level=RiskLevel.MEDIUM,
                top_risk_factors=[],
                executive_summary=raw[:500],
                mitigation_recommendations=[],
            )

        data = json.loads(match.group())

        risk_map = {
            "LOW": RiskLevel.LOW,
            "MEDIUM": RiskLevel.MEDIUM,
            "HIGH": RiskLevel.HIGH,
            "CRITICAL": RiskLevel.CRITICAL,
        }

        return AnalysisResult(
            analysis_id=analysis_id,
            filename=filename,
            confidence_score=int(data.get("confidence_score", 50)),
            risk_level=risk_map.get(data.get("risk_level", "MEDIUM"), RiskLevel.MEDIUM),
            top_risk_factors=[
                RedFlag(**f) for f in data.get("top_risk_factors", [])
            ],
            executive_summary=data.get("executive_summary", ""),
            mitigation_recommendations=data.get("mitigation_recommendations", []),
        )
