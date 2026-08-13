from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from .analyzers import AnalysisUnavailable, configured_analyzer
from .models import ScoreRequest, ScoreResponse
from .scoring import build_response


app = FastAPI(title="RFP Pursuit Scorer", version="1.0.0")
STATIC = Path(__file__).resolve().parent / "static"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "rfp-pursuit-scorer"}


@app.post("/api/v1/score", response_model=ScoreResponse)
def score(request: ScoreRequest) -> ScoreResponse:
    try:
        analyzer = configured_analyzer()
        assessment = analyzer.analyze(request.rfp_text)
        return build_response(request.opportunity_name, request.context, assessment, analyzer.mode)
    except AnalysisUnavailable as exc:
        mode = "llm" if "LLM" in str(exc) else "unavailable"
        return build_response(request.opportunity_name, request.context, None, mode, str(exc))


@app.get("/", response_class=FileResponse)
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")
