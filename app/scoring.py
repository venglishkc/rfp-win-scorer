from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .models import CriterionResult, DealContext, DocumentAssessment, ScoreResponse


@dataclass(frozen=True)
class Rule:
    key: str
    label: str
    maximum: int
    values: dict[str, int]
    field: Callable[[DealContext], str]


RULES = (
    Rule("lead_source", "Lead source", 18, {"cold": 2, "broker": 7, "partner": 12, "customer_expansion": 18, "warm_direct": 15}, lambda c: c.lead_source),
    Rule("relationship", "Pre-RFP relationship", 12, {"none": 1, "weeks": 4, "months": 8, "years": 12}, lambda c: c.relationship),
    Rule("deal_size", "Deal-size fit", 6, {"under_100k": 2, "100k_500k": 4, "500k_3m": 6, "3m_5m": 4, "over_5m": 2}, lambda c: c.deal_size),
    Rule("document_type", "Procurement document type", 6, {"rfp": 6, "rfi": 1, "rfq": 3}, lambda c: c.document_type),
    Rule("incumbent", "Incumbent position", 8, {"we_are": 8, "weak": 6, "strong": 2, "greenfield": 5}, lambda c: c.incumbent),
    Rule("champion", "Champion strength", 6, {"no": 1, "maybe": 3, "yes": 5, "multiple": 6}, lambda c: c.champion),
    Rule("bandwidth", "Response bandwidth fit", 5, {"under_100k": 5, "100k_500k": 5, "500k_3m": 4, "3m_5m": 3, "over_5m": 2}, lambda c: c.deal_size),
)

DOCUMENT_FIELDS = (
    ("fit_industry_score", "Industry and service fit", 8),
    ("comp_field_score", "Competitive field", 6),
    ("comp_diff_score", "Differentiation opportunity", 6),
    ("doc_criteria_specificity_score", "Evaluation specificity", 5),
    ("doc_wired_score", "Incumbent-bias risk", 5),
    ("doc_timeline_score", "Timeline realism", 5),
    ("cap_qa_score", "Buyer engagement access", 4),
)


def score_context(context: DealContext) -> tuple[int, list[CriterionResult]]:
    results: list[CriterionResult] = []
    for rule in RULES:
        raw = rule.field(context)
        earned = rule.values[raw]
        results.append(CriterionResult(
            key=rule.key,
            label=rule.label,
            earned=earned,
            maximum=rule.maximum,
            source="rule",
            explanation=f"Input '{raw}' maps to {earned}/{rule.maximum} in the published rubric.",
        ))
    return sum(item.earned for item in results), results


def recommendation(score: int) -> tuple[str, str]:
    if score >= 80:
        return "strong_pursuit", "High rubric score; validate capacity and executive sponsorship before committing resources."
    if score >= 65:
        return "pursue", "Positive profile with identifiable risks to address in the response plan."
    if score >= 50:
        return "conditional", "Pursue only with a documented strategic reason or a credible plan to close the largest gaps."
    return "pass", "The current evidence does not justify the response cost; re-score only if material facts change."


def build_response(name: str, context: DealContext, assessment: DocumentAssessment | None, mode: str, error: str | None = None) -> ScoreResponse:
    context_score, breakdown = score_context(context)
    if assessment is None:
        return ScoreResponse(
            status="document_analysis_unavailable",
            opportunity_name=name,
            analyzer_mode=mode,
            score=None,
            context_score=context_score,
            recommendation=None,
            recommendation_reason="A full decision is withheld because 39 document-analysis points are unavailable.",
            breakdown=breakdown,
            error=error,
        )

    for key, label, maximum in DOCUMENT_FIELDS:
        earned = int(getattr(assessment, key))
        breakdown.append(CriterionResult(
            key=key,
            label=label,
            earned=earned,
            maximum=maximum,
            source="document",
            explanation=f"Validated document assessment awarded {earned}/{maximum}.",
        ))
    total = context_score + sum(int(getattr(assessment, key)) for key, _, _ in DOCUMENT_FIELDS)
    decision, reason = recommendation(total)
    return ScoreResponse(
        status="scored",
        opportunity_name=name,
        analyzer_mode=mode,
        score=total,
        context_score=context_score,
        recommendation=decision,
        recommendation_reason=reason,
        breakdown=breakdown,
        document_assessment=assessment,
    )
