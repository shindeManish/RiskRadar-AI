"""
Aura-Risk · backend/models.py
Pydantic v2 data models shared across the application.
"""
from __future__ import annotations
from enum import StrEnum
from pydantic import BaseModel, Field


class RiskLevel(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RedFlag(BaseModel):
    title: str
    severity: str
    detail: str


class AnalysisResult(BaseModel):
    analysis_id: str
    filename: str
    confidence_score: int = Field(..., ge=0, le=100)
    risk_level: RiskLevel
    top_risk_factors: list[RedFlag]
    executive_summary: str
    mitigation_recommendations: list[str]


class AnalysisRequest(BaseModel):
    user_query: str = "Perform a comprehensive financial risk assessment."


class HealthResponse(BaseModel):
    status: str
    version: str
