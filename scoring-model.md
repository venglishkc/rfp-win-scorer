# Scoring model

The scorer distributes 100 points across five categories. Two are scored by deterministic rules (deal context the user supplies); three are scored with LLM inference over the RFP text. The total maps to a calibrated win probability.

> All weights and calibration numbers below are illustrative placeholders for the demo. Replace them with values derived from your own closed-deal history.

## Category weights (100 points)

| Category | Weight | Scored by | Rationale |
|---|---:|---|---|
| Lead Source & Relationship | 30 | Rules | Strongest predictor in the sample data (warm/direct deals won far more often than cold "house account" RFPs). |
| Strategic & Industry Fit | 20 | LLM + rules | Deal size in the sweet spot, industry alignment, service match. |
| Competitive Position | 20 | LLM + rules | Incumbency, size of the competitor field, differentiation hooks. |
| RFP Document Quality | 15 | LLM | Specificity of criteria, wired-vendor signals, timeline realism. |
| Response Capacity | 15 | Rules + LLM | Champion access, Q&A engagement, internal bandwidth. |

## LLM prompt contract

The document-content criteria are scored by asking the model to read the RFP text and return **only** a single valid JSON object with integer scores in fixed ranges. Keys:

| Key | Range | Meaning |
|---|---|---|
| `fit_industry_score` | 0–8 | How well the RFP scope matches core strengths. 8 = perfect fit, 0 = unrelated. |
| `comp_field_score` | 0–6 | Inferred competitive field. 6 = limited/late-stage, 4 = standard 3–5 vendors, 2 = wide-open, 0 = many vendors + price-driven. |
| `comp_diff_score` | 0–6 | Differentiation opportunity. 6 = explicit needs that play to known strengths, 0 = no clear hooks. |
| `doc_criteria_specificity_score` | 0–5 | How specific and scoreable the evaluation criteria are. |
| `doc_wired_score` | 0–5 | 5 = no red flags, 0 = clearly wired for an incumbent. |
| `doc_timeline_score` | 0–5 | Realism of the response timeline. |
| `cap_qa_score` | 0–4 | Quality/availability of a Q&A or clarification channel. |

Design rule: the prompt demands JSON only (no preamble, no markdown) so the output parses deterministically. If parsing fails, the document half of the score is treated as unavailable rather than guessed.

## Score → probability calibration

The 100-point total is mapped to a win probability anchored on a historical baseline win rate (in the demo, a ~20% baseline). The mapping is recalibrated as more closed deals accumulate, so early on it behaves like a prior nudged by the score, and over time it tightens toward observed frequencies.

## Why split rules vs. LLM

Putting the single strongest predictor (lead source / relationship) under deterministic rules keeps the total stable and explainable, while reserving the LLM for the genuinely prose-reading judgments (is this wired, is the timeline real, does the scope fit) where it adds the most value.
