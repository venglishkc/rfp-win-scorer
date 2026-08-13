from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.analyzers import OfflineSignalAnalyzer
from app.main import app
from app.models import DocumentAssessment, ScoreRequest
from app.scoring import build_response, recommendation, score_context


ROOT = Path(__file__).resolve().parents[1]


class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture = json.loads((ROOT / "examples" / "sample_request.json").read_text(encoding="utf-8"))
        cls.request = ScoreRequest.model_validate(cls.fixture)

    def test_context_rubric_has_61_points_available(self) -> None:
        score, breakdown = score_context(self.request.context)
        self.assertEqual(sum(item.maximum for item in breakdown), 61)
        self.assertEqual(score, 50)

    def test_offline_analyzer_is_explainable_and_in_range(self) -> None:
        result = OfflineSignalAnalyzer().analyze(self.request.rfp_text)
        self.assertTrue(result.evidence)
        self.assertGreaterEqual(result.fit_industry_score, 4)
        self.assertEqual(result.comp_field_score, 6)

    def test_full_score_is_100_point_rubric_without_probability(self) -> None:
        assessment = OfflineSignalAnalyzer().analyze(self.request.rfp_text)
        result = build_response(self.request.opportunity_name, self.request.context, assessment, "offline_signals")
        self.assertEqual(sum(item.maximum for item in result.breakdown), 100)
        self.assertIsNone(result.win_probability)
        self.assertEqual(result.status, "scored")

    def test_invalid_document_assessment_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            DocumentAssessment(
                fit_industry_score=99, comp_field_score=3, comp_diff_score=3,
                doc_criteria_specificity_score=3, doc_wired_score=3,
                doc_timeline_score=3, cap_qa_score=2, narrative="invalid",
            )

    def test_thresholds_are_deterministic(self) -> None:
        self.assertEqual(recommendation(80)[0], "strong_pursuit")
        self.assertEqual(recommendation(65)[0], "pursue")
        self.assertEqual(recommendation(50)[0], "conditional")
        self.assertEqual(recommendation(49)[0], "pass")

    def test_api_health_and_fixture_score(self) -> None:
        client = TestClient(app)
        self.assertEqual(client.get("/health").json()["status"], "ok")
        response = client.post("/api/v1/score", json=self.fixture)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "scored")

    def test_missing_llm_configuration_fails_closed(self) -> None:
        client = TestClient(app)
        with patch.dict(os.environ, {"RFP_ANALYZER_MODE": "llm", "RFP_LLM_ENDPOINT": "", "RFP_LLM_API_KEY": "", "RFP_LLM_MODEL": ""}, clear=False):
            body = client.post("/api/v1/score", json=self.fixture).json()
        self.assertEqual(body["status"], "document_analysis_unavailable")
        self.assertIsNone(body["score"])
        self.assertIsNone(body["recommendation"])


if __name__ == "__main__":
    unittest.main()
