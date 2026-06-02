# RFP Win-Probability Scorer

A single-file web app that scores an RFP and returns a weighted 100-point score, an estimated win probability, and a pursue/pass recommendation. It helps a sales team answer one question fast: **which RFPs are actually worth the effort?**

The scoring is **hybrid** — lightweight LLM inference reads the RFP document and scores the criteria that require reading prose, while deal-context criteria (lead source, relationship, capacity) are scored by a deterministic rules engine. Probabilities are calibrated against historical win/loss patterns.

> Sample/demo version. The company name (`Northstar CX`), win rates, and calibration numbers here are illustrative placeholders. Swap in your own rubric weights and calibration data.

## Demo

Open `index.html` in any modern browser — no build step, no server. Paste an RFP plus the deal context, and the app returns a score breakdown, a win-probability gauge, and a recommendation. History persists in `localStorage`.

> Add screenshots to `screenshots/` and embed them here.

## How it works

| Layer | Role |
|---|---|
| **Rules engine** | Scores deal-context criteria (lead source & relationship, response capacity) deterministically — these are the strongest, most reliable predictors. |
| **LLM inference** | Reads the RFP text and scores document-quality and fit criteria (industry fit, competitive field, wired-vendor red flags, timeline realism). |
| **Calibration** | Maps the 100-point score to a win probability anchored on a historical baseline win rate. |
| **Persistence** | Past scores are saved in `localStorage` so the history accumulates client-side. |

See [`scoring-model.md`](scoring-model.md) for the full rubric, weights, and the LLM prompt contract.

## Tech

- Plain HTML/CSS/JS, single file.
- [Chart.js](https://www.chartjs.org/) for the score visualization (CDN, SRI-pinned).
- LLM inference via a hosted model endpoint for document-content scoring.

## Why this design

- **Rules where rules win.** The biggest predictor (lead source / relationship) is structured data, so it should be deterministic — not left to an LLM.
- **LLM where judgment is needed.** Reading an RFP for "is this wired for an incumbent?" is exactly the fuzzy reading task an LLM is good at.
- **Calibrated, not vibes.** A raw score is meaningless without anchoring it to a real baseline win rate, so the model maps score → probability against history.

## Limitations

- Calibration is only as good as the historical sample behind it; recalibrate as more closed deals accumulate.
- LLM scores can vary run-to-run; the deterministic half keeps the total stable.
