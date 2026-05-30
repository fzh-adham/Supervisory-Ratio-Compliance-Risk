# Supervisory Ratio Compliance Risk

### Automated Rule Extraction and Compliance-Risk Scoring for Banking Supervisory Ratios

A Streamlit application that reads a banking-supervision guideline and a time series of an institution's prudential ratios, automatically extracts the numeric threshold rules from the regulation text, evaluates each reported ratio against those rules, and produces a scored compliance-risk assessment with a written narrative.

It is bilingual (Persian/Farsi and English): it understands regulatory wording such as *حداقل / نباید کمتر از* (a floor, "≥") and *حداکثر / نباید تجاوز نماید* (a cap, "≤"), maps regulatory ratio names to spreadsheet columns despite spelling variants, and normalizes Persian/Arabic digits.

> **Note on data.** The files in `data/` — `sample_ratios.xlsx` and `sample_guideline.txt` — are **synthetic examples for demonstration only**, not real institutional figures or an official directive. Replace them with your own files for real use.

---

## Motivation and Relevance to Financial Economics

Prudential supervision rests on a small set of ratios — capital adequacy, liquidity coverage, non-performing loans, leverage, loan-to-deposit — each governed by regulatory thresholds. In practice, checking compliance means reading dense regulatory text, translating it into precise numeric rules, and applying those rules to reported data, repeatedly and at scale.

This project automates that pipeline. It frames regulatory interpretation as structured information extraction (turning prose into machine-checkable rules), pairs it with deterministic evaluation of the reported ratios, and quantifies how close each observation sits to its threshold as a risk margin. The separation between language-model rule extraction and rule-based, auditable evaluation speaks directly to questions in financial economics and RegTech about measuring, monitoring, and reducing the cost of prudential compliance.

---

## Features

- **Automatic rule extraction.** Reads a guideline (TXT / Markdown / PDF) and extracts threshold rules — ratio, operator (`>=`, `<=`, `==`), threshold, severity, and the supporting source sentence.
- **Two extraction paths.** A GPT-based extractor (via the OpenAI API) with a built-in local rule parser as an automatic fallback, so the app works even without an API key.
- **Bilingual understanding.** Handles Persian/Farsi and English regulatory phrasing, ratio-name spelling variants, and Persian/Arabic digit normalization.
- **Editable rules.** Extracted rules are shown in an editable table before evaluation.
- **Deterministic risk scoring.** Each ratio observation is checked for compliance, scored by its margin to the threshold, and labeled Low / Medium / High risk.
- **Narrative summary.** Generates a supervisory-style written assessment (LLM-assisted, with a deterministic local fallback).
- **Trend view and export.** Visualizes a selected ratio over time and exports the full assessment (summary, rules, results) to Excel.

---

## How It Works

1. **Inputs.** Upload a guideline file and a ratio time-series file (Excel/CSV).
2. **Rule extraction.** The guideline text is parsed into threshold rules, matched to the ratio columns present in the data.
3. **Evaluation.** Each ratio value is compared against its rule; a margin-to-threshold percentage and a risk score (0–100) are computed.
4. **Summary and narrative.** Results are aggregated into an overall risk level and a written assessment.
5. **Output.** Interactive tables, a trend chart, and a downloadable Excel report.

---

## Project Structure

```
.
├── app.py                       # Streamlit entry point
├── requirements.txt
├── .env.example                 # Template for OpenAI configuration
├── data/
│   ├── sample_ratios.xlsx       # Example ratio time series (synthetic)
│   └── sample_guideline.txt     # Example supervisory guideline (synthetic)
└── src/
    ├── config.py                # App configuration and secret/env loading
    ├── models.py                # Rule data model
    ├── parsers.py               # Read uploaded guideline text and ratio tables
    ├── text_utils.py            # Persian/English normalization and sentence splitting
    ├── local_extractor.py       # Offline rule parser (regex + ratio-name inference)
    ├── openai_client.py         # OpenAI chat wrapper and JSON extraction
    ├── rule_extractor.py        # GPT rule extraction with local fallback
    ├── evaluator.py             # Compliance check, margin, and risk scoring
    ├── narrative.py             # Compliance-risk narrative (LLM + local fallback)
    └── ui.py                    # Streamlit interface and assessment export
```

---

## Data Format

The ratio file is an Excel or CSV with a date column and one column per ratio. The example uses the following columns (Persian names matched by the rule extractor):

- `Date`
- `نسبت کفایت سرمایه` — Capital Adequacy Ratio
- `نسبت پوشش نقدینگی` — Liquidity Coverage Ratio
- `نسبت مطالبات غیر جاری` — Non-Performing Loan Ratio
- `نسبت اهرمی` — Leverage Ratio
- `نسبت تسهیلات به سپرده ها` — Loan-to-Deposit Ratio

Column names in the data should correspond to the ratios named in the guideline so the extractor can match rules to columns.

---

## Setup

```powershell
python -m venv venv
.\venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
```

Then edit `.env` and add a real OpenAI API key (optional — the local parser runs without one). Keys that start with `sk-None` are invalid placeholders and are rejected.

---

## Running

```powershell
streamlit run app.py
```

In the app, upload `data/sample_guideline.txt` as the guideline and `data/sample_ratios.xlsx` as the ratio file to see a full assessment.

---

## Notes

- The bundled `data/` files are synthetic and for demonstration only.
- Never commit a real `.env` or API key; only `.env.example` is tracked.
- Without an API key, GPT extraction and narrative gracefully fall back to the deterministic local components.

---

## Possible Extensions

- Add more ratios and richer severity logic.
- Calibrate risk-margin scoring against historical supervisory outcomes.
- Support multi-institution batches and period-over-period trend analysis.
