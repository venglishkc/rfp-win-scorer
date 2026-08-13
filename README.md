# RFP Pursuit Scorer

A FastAPI application that turns an RFP plus deal context into an explainable 100-point pursuit score, a recommendation, and the evidence that drove each criterion. It combines deterministic commercial rules with either a configured LLM document analyzer or a transparent offline signal analyzer.

![Fixture score report](docs/rfp-score-report.png)

## Business problem

RFP teams often confuse a detailed document with a winnable deal. A useful bid decision must combine prose signals—evaluation clarity, incumbent bias, timeline, Q&A access—with commercial context such as relationship, deal size, and champion strength. This service makes those judgments explicit and fails closed when document analysis is unavailable.

## Architecture and data flow

```text
POST /api/v1/score
  RFP text + deal context
            |
     +------+------+
     |             |
rules engine   document analyzer
(61 points)    (39 points)
     |          |       |
     |       configured  offline signal
     |          LLM      analyzer
     +------v------+
        validated rubric
              |
              v
 score + breakdown + recommendation
 win_probability = null until calibrated
```

The LLM boundary accepts only a fixed JSON schema and rejects malformed or out-of-range responses. If a configured provider fails, the API returns `document_analysis_unavailable` and no full score or recommendation; it does not substitute midpoint values. The offline analyzer is a separate, explicitly labeled deterministic demo mode.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the frontend or `http://127.0.0.1:8000/docs` for the OpenAPI interface.

By default, the app uses `offline_signals`, a transparent keyword/schedule analyzer suitable for the included fixture. To use an OpenAI-compatible provider:

```text
RFP_ANALYZER_MODE=llm
RFP_LLM_ENDPOINT=https://provider.example/v1/chat/completions
RFP_LLM_API_KEY=...
RFP_LLM_MODEL=...
```

Credentials stay server-side. No live provider is required for tests.

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite covers deterministic scoring, threshold decisions, offline signal evidence, schema rejection, provider failure without midpoint fallback, API health, and API scoring.

## Failure handling

- RFP text shorter than 200 characters is rejected by request validation.
- Every document score is range-checked before it enters the rubric.
- Configured LLM timeouts, HTTP errors, invalid JSON, and schema drift return an unavailable state with no full score.
- The frontend renders API errors without inventing a result.
- Win probability remains `null` because this public repository contains no verified closed-deal calibration dataset.

## Verified case study

The fictional fixture produces a reproducible score and criterion breakdown in offline mode, and the automated suite verifies the scoring and fail-closed paths. The repository does not claim a historical win rate, calibrated probability, revenue lift, or improved bid conversion.

## Files

- `app/main.py` — FastAPI routes and static frontend.
- `app/scoring.py` — deterministic rubric and recommendation rules.
- `app/analyzers.py` — offline analyzer and optional LLM adapter.
- `app/models.py` — validated request and response contracts.
- `examples/sample_request.json` — fictional reproducible input.
- `tests/` — unit and API regression tests.
