"""Tests for Excel (.xlsx) workbook export, CLI execution, and Streamlit dashboard."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from conversational_qa.auditor import audit_dataset
from conversational_qa.calibration import build_calibration_summary
from conversational_qa.cli import main as cli_main
from conversational_qa.dataset import generate_synthetic_dataset
from conversational_qa.excel_report import save_excel_report


def test_excel_workbook_contains_all_tabs_and_formulas(tmp_path: Path) -> None:
    records = generate_synthetic_dataset(n_records=60, seed=7)
    results = audit_dataset(records)
    summary = build_calibration_summary(results)

    out_xlsx = save_excel_report(results, summary, tmp_path / "qa_report.xlsx")
    assert out_xlsx.exists() and out_xlsx.stat().st_size > 5000

    wb = load_workbook(out_xlsx, data_only=False)
    assert wb.sheetnames == [
        "Executive_KPIs",
        "Transcript_Audit",
        "Vendor_QA_Disputes",
        "Engineering_Tickets",
    ]
    ws_kpi = wb["Executive_KPIs"]
    assert str(ws_kpi["B5"].value).startswith("=COUNTA(")
    assert str(ws_kpi["B6"].value).startswith("=COUNTIF(")
    assert wb["Transcript_Audit"].max_row == 61


def test_cli_generates_excel_and_json_summary(tmp_path: Path) -> None:
    rc = cli_main(["--records", "50", "--seed", "11", "--out-dir", str(tmp_path)])
    assert rc == 0
    assert (tmp_path / "conversational_ai_qa_report.xlsx").exists()
    assert (tmp_path / "qa_summary.json").exists()


def test_streamlit_app_renders_without_errors() -> None:
    from streamlit.testing.v1 import AppTest

    app_file = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app_file))
    at.run(timeout=20)
    assert not at.exception
    assert len(at.metric) >= 5
