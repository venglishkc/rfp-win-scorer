from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Protocol

from pydantic import ValidationError

from .models import DocumentAssessment


class AnalysisUnavailable(RuntimeError):
    pass


class Analyzer(Protocol):
    mode: str

    def analyze(self, text: str) -> DocumentAssessment: ...


def _hits(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in phrases if phrase in lowered]


class OfflineSignalAnalyzer:
    mode = "offline_signals"

    def analyze(self, text: str) -> DocumentAssessment:
        fit = _hits(text, ("customer service", "contact center", "omnichannel", "multilingual", "outsourcing"))
        differentiation = _hits(text, ("automation", "ai", "analytics", "quality assurance", "multilingual"))
        criteria = _hits(text, ("evaluation criteria", "weighted", "scoring", "technical proposal", "oral presentation"))
        qa = _hits(text, ("questions due", "vendor questions", "conference", "demonstration", "oral presentation"))
        wired = _hits(text, ("must use incumbent", "proprietary platform", "brand-name only", "no substitutions"))
        price = _hits(text, ("lowest price", "lowest cost", "reverse auction"))
        vendor_match = re.search(r"(?:invite|shortlist|select)\w*\s+(\d{1,2})\s+vendor", text, re.IGNORECASE)
        field_score = 3
        if vendor_match:
            count = int(vendor_match.group(1))
            field_score = 6 if count <= 3 else 4 if count <= 5 else 1
        if price:
            field_score = min(field_score, 2)

        timeline_score = 3
        days = [int(value) for value in re.findall(r"(\d{1,3})\s+(?:calendar\s+)?days", text, re.IGNORECASE)]
        if days:
            shortest = min(days)
            timeline_score = 1 if shortest < 7 else 3 if shortest < 21 else 5

        evidence = [f"matched '{item}'" for item in (fit + differentiation + criteria + qa + wired + price)[:12]]
        risks = []
        if wired:
            risks.append("The document contains incumbent- or product-specific language.")
        if price:
            risks.append("The document signals price-led evaluation.")
        if timeline_score <= 1:
            risks.append("The shortest stated response interval is under seven days.")
        opportunities = []
        if fit:
            opportunities.append("The scope contains service terms aligned with the example offer.")
        if qa:
            opportunities.append("The process includes a visible buyer-engagement channel.")
        return DocumentAssessment(
            fit_industry_score=min(8, 2 + len(fit)),
            comp_field_score=field_score,
            comp_diff_score=min(6, 1 + len(differentiation)),
            doc_criteria_specificity_score=min(5, 1 + len(criteria)),
            doc_wired_score=max(0, 5 - 2 * len(wired)),
            doc_timeline_score=timeline_score,
            cap_qa_score=min(4, len(qa)),
            narrative="Offline signal mode scored only explicit terms and schedule cues. Review the evidence before using the recommendation.",
            evidence=evidence or ["No configured signal phrases were found."],
            risks=risks,
            opportunities=opportunities,
        )


PROMPT = """Score this RFP using the exact JSON schema supplied by the application. Return JSON only. Do not invent facts. Every score must be an integer in range, and evidence must quote or precisely identify document signals."""


class OpenAICompatibleAnalyzer:
    mode = "llm"

    def __init__(self, endpoint: str, api_key: str, model: str, timeout: float = 25.0):
        if not endpoint or not api_key or not model:
            raise AnalysisUnavailable("LLM mode requires endpoint, API key, and model.")
        self.endpoint = endpoint
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def analyze(self, text: str) -> DocumentAssessment:
        schema = DocumentAssessment.model_json_schema()
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": PROMPT + "\nSchema:\n" + json.dumps(schema)},
                {"role": "user", "content": text[:50_000]},
            ],
        }
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = json.loads(response.read().decode("utf-8"))
            content = raw["choices"][0]["message"]["content"]
            candidate = str(content).strip().removeprefix("```json").removesuffix("```").strip()
            return DocumentAssessment.model_validate_json(candidate)
        except (urllib.error.URLError, TimeoutError) as exc:
            raise AnalysisUnavailable(f"LLM request failed: {type(exc).__name__}") from exc
        except (KeyError, IndexError, json.JSONDecodeError, ValidationError, ValueError) as exc:
            raise AnalysisUnavailable("LLM response failed the document-assessment contract.") from exc


def configured_analyzer() -> Analyzer:
    mode = os.getenv("RFP_ANALYZER_MODE", "offline_signals").strip().lower()
    if mode == "offline_signals":
        return OfflineSignalAnalyzer()
    if mode == "llm":
        return OpenAICompatibleAnalyzer(
            os.getenv("RFP_LLM_ENDPOINT", ""),
            os.getenv("RFP_LLM_API_KEY", ""),
            os.getenv("RFP_LLM_MODEL", ""),
        )
    raise AnalysisUnavailable(f"Unsupported analyzer mode: {mode}")
