from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DealContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lead_source: Literal["cold", "broker", "partner", "customer_expansion", "warm_direct"]
    relationship: Literal["none", "weeks", "months", "years"]
    deal_size: Literal["under_100k", "100k_500k", "500k_3m", "3m_5m", "over_5m"]
    champion: Literal["no", "maybe", "yes", "multiple"]
    incumbent: Literal["we_are", "weak", "strong", "greenfield"]
    document_type: Literal["rfp", "rfi", "rfq"] = "rfp"


class ScoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opportunity_name: str = Field(min_length=1, max_length=160)
    rfp_text: str = Field(min_length=200, max_length=50_000)
    context: DealContext


class DocumentAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fit_industry_score: int = Field(ge=0, le=8)
    comp_field_score: int = Field(ge=0, le=6)
    comp_diff_score: int = Field(ge=0, le=6)
    doc_criteria_specificity_score: int = Field(ge=0, le=5)
    doc_wired_score: int = Field(ge=0, le=5)
    doc_timeline_score: int = Field(ge=0, le=5)
    cap_qa_score: int = Field(ge=0, le=4)
    narrative: str = Field(min_length=1, max_length=1200)
    evidence: list[str] = Field(default_factory=list, max_length=12)
    risks: list[str] = Field(default_factory=list, max_length=6)
    opportunities: list[str] = Field(default_factory=list, max_length=6)


class CriterionResult(BaseModel):
    key: str
    label: str
    earned: int
    maximum: int
    source: Literal["rule", "document"]
    explanation: str


class ScoreResponse(BaseModel):
    status: Literal["scored", "document_analysis_unavailable"]
    opportunity_name: str
    analyzer_mode: str
    score: int | None
    context_score: int
    recommendation: str | None
    recommendation_reason: str
    win_probability: None = None
    calibration_status: Literal["not_calibrated"] = "not_calibrated"
    breakdown: list[CriterionResult]
    document_assessment: DocumentAssessment | None = None
    error: str | None = None
