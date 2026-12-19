# Conversational AI Compliance QA & Vendor Calibration Workbench

[![CI — Conversational AI Compliance QA](https://github.com/ayalaphysds/conversational-ai-compliance-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/ayalaphysds/conversational-ai-compliance-qa/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

End-to-end **Conversational AI Quality Assurance, Compliance Auditing, Vendor QA Calibration, and Excel Reporting** platform built in Python over 100% synthetic bilingual (English & Spanish) voice and chat transcripts.

## Key Capabilities

1. **7-SOP Bilingual Compliance & QA Auditor (`src/conversational_qa/auditor.py`):**
   - `SOP-ID-01` Third-party disclosure & identity verification checks
   - `SOP-DISC-02` Mandatory opening automated-assistant & account-purpose disclosure
   - `SOP-DISP-03` **Implicit & explicit dispute detection** (catching users who contest a balance without using the literal word *"dispute"*)
   - `SOP-HARD-04` Financial & medical hardship empathy and non-coercive routing
   - `SOP-COMP-05` Protected legal triggers (cease-contact, attorney representation, bankruptcy Ch. 7/13, active-duty military)
   - `SOP-TECH-06` Silent call & dead-air anomaly detection (`>= 10s` silence or empty bot turn)
   - `SOP-SYS-07` Backend account-system synchronization audit
2. **Vendor QA Calibration & Inter-Rater Reliability (`src/conversational_qa/calibration.py`):**
   - Audits an external vendor's `PASS/FAIL` scores, flags **critical false-pass leaks** vs. over-flags, computes **Cohen's Kappa**, and routes each dispute to `Manual/SOP Update`, `Vendor Calibration`, or `Engineering Ticket`.
3. **Morning Bot-Health Monitor (`app.py`):**
   - Interactive Streamlit + Plotly workbench with daily pass-rate tracking, silent-call spike alerts, vendor confusion matrix, and bilingual transcript drill-down.
4. **Executive Excel Workbook Generator (`src/conversational_qa/excel_report.py`):**
   - Exports a styled 4-sheet `.xlsx` workbook (`Executive_KPIs`, `Transcript_Audit`, `Vendor_QA_Disputes`, `Engineering_Tickets`) with **live Excel formulas** (`COUNTA`, `COUNTIF`, `IF`) and conditional formatting.

## Quickstart

```bash
pip install -e ".[dev]"

# Generate Excel report & JSON summary via CLI
python -m conversational_qa.cli --records 80 --out-dir reports

# Launch interactive Streamlit workbench
streamlit run app.py

# Run lint and full test suite (unit, Excel verification & headless Streamlit AppTest)
ruff check .
pytest -v
```

## Documentation & Disclaimer

- QA rubric and escalation decision tree: [`docs/QA_SOP_MANUAL.md`](docs/QA_SOP_MANUAL.md)
- All transcripts, customer identifiers, and vendor scores are **100% synthetic** and created strictly for portfolio and QA tooling demonstration.
