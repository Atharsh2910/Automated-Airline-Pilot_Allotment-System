"""Pydantic models for Risk Assessment."""
from typing import Optional, Dict, List
from pydantic import BaseModel
from datetime import datetime


# ─── Risk Score ───────────────────────────────────────────────────────────────

class RiskScoreBase(BaseModel):
    score: float
    level: str
    pilot_id: int


class RiskScoreRecord(RiskScoreBase):
    risk_id: int
    calculated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─── Risk Calculation Request ─────────────────────────────────────────────────

class RiskCalculationRequest(BaseModel):
    pilot_id: int
    flight_id: Optional[int] = None
    route_id: Optional[int] = None


class BatchRiskRequest(BaseModel):
    pilot_ids: List[int]
    flight_id: Optional[int] = None


# ─── Risk Breakdown ───────────────────────────────────────────────────────────

class RiskBreakdown(BaseModel):
    fatigue_risk: float
    performance_risk: float
    recency_risk: float
    compliance_risk: float
    trend_risk: float


class DGCACompliance(BaseModel):
    weekly_hours_status: str          # PASS / WARN / FAIL
    rest_period_status: str
    consecutive_duty_status: str
    flight_frequency_status: str


# ─── Risk Calculation Response ────────────────────────────────────────────────

class RiskCalculationResponse(BaseModel):
    success: bool
    pilot_id: int
    pilot_name: Optional[str] = None
    overall_risk_score: float
    risk_category: str                # LOW / MODERATE / ELEVATED / HIGH
    allocatable: bool
    breakdown: RiskBreakdown
    dgca_compliance: DGCACompliance
    recommendations: List[str]
    calculated_at: str


# ─── Risk Thresholds ─────────────────────────────────────────────────────────

class RiskThreshold(BaseModel):
    level: str
    min_score: float
    max_score: float
    allocatable: bool
    color: str


# ─── NL Query Models ──────────────────────────────────────────────────────────

class NLQueryRequest(BaseModel):
    query: str
    max_results: int = 20


class NLQueryResponse(BaseModel):
    success: bool
    natural_query: str
    generated_sql: str
    explanation: str
    results: List[dict]
    result_count: int
    execution_time_ms: float


# ─── NL Pilot Search (NL → SQL → HitL Allot/Reject) ─────────────────────────

class NLPilotSearchRequest(BaseModel):
    """
    Request body for the unified NL-to-SQL + Human-in-the-Loop pilot search.
    The user provides a natural language description of the pilots they need.
    Optionally binds the search to a specific flight for allotment context.
    """
    query: str
    flight_id: Optional[int] = None      # If given, used for justification context
    managed_by: Optional[int] = None     # Supervisor's user_id for allotment
    max_results: int = 10


class NLPilotResult(BaseModel):
    """A single pilot result returned by the NL pilot search."""
    pilot_id: Optional[int] = None
    pilot_name: Optional[str] = None
    rank: Optional[str] = None
    license_no: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    allocatable: Optional[bool] = None
    justification: str = ""           # AI-generated justification from Groq
    raw_data: Optional[dict] = None   # Raw row from DB for reference


class NLPilotSearchResponse(BaseModel):
    """Response from the unified NL pilot search."""
    success: bool
    natural_query: str
    generated_sql: str
    query_explanation: str            # What the SQL query does in plain English
    flight_id: Optional[int] = None
    managed_by: Optional[int] = None
    pilots: List[NLPilotResult]
    pilot_count: int
    execution_time_ms: float
    # Instructions for the HitL endpoints the UI should call
    allot_endpoint: str = "POST /api/v1/allocations/nl-suggest"
    reject_note: str = "To reject, simply ignore or call POST /api/v1/allocations/decline/{allocation_id}"
