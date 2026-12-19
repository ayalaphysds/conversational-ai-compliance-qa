"""Styled Excel (.xlsx) QA Audit, Vendor Calibration & Ticketing workbook generator."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from conversational_qa.auditor import AuditResult
from conversational_qa.calibration import CalibrationSummary

NAVY_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="E8EEF5", end_color="E8EEF5", fill_type="solid")
GREEN_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
RED_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
AMBER_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="1B365D")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
BODY_FONT = Font(name="Calibri", size=10, color="1E293B")
GREEN_FONT = Font(name="Calibri", size=10, bold=True, color="166534")
RED_FONT = Font(name="Calibri", size=10, bold=True, color="991B1B")


def _style_header_row(ws, row_idx: int, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = NAVY_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row_idx].height = 24


def _autofit_columns(ws, max_width: int = 52) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        longest = 10
        for cell in col:
            val = str(cell.value or "")
            if not val.startswith("="):
                longest = max(longest, min(len(val) + 3, max_width))
        ws.column_dimensions[col_letter].width = longest


def build_excel_workbook(results: list[AuditResult], summary: CalibrationSummary) -> Workbook:
    """Create a 4-tab executive Excel workbook with live formulas and conditional formatting."""
    wb = Workbook()

    # ── Tab 1: Executive_KPIs ────────────────────────────────────────────────
    ws_kpi = wb.active
    ws_kpi.title = "Executive_KPIs"
    ws_kpi["A1"] = "Conversational AI Compliance QA & Vendor Calibration Report"
    ws_kpi["A1"].font = TITLE_FONT
    ws_kpi["A2"] = "Automated secondary QA audit over synthetic bilingual voice & chat logs"
    ws_kpi["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    last_audit_row = len(results) + 1
    kpi_rows = [
        ("Metric", "Value", "Notes / Formula Source"),
        (
            "Total Conversations Audited",
            f"=COUNTA(Transcript_Audit!A2:A{last_audit_row})",
            "Dynamic COUNT of audited conversations",
        ),
        (
            "Secondary Audit Pass Count",
            f'=COUNTIF(Transcript_Audit!F2:F{last_audit_row},"PASS")',
            "Verified compliant across all 7 SOPs",
        ),
        (
            "Secondary Audit Fail Count",
            f'=COUNTIF(Transcript_Audit!F2:F{last_audit_row},"FAIL")',
            "Conversations with >= 1 SOP violation",
        ),
        ("Secondary Audit Pass Rate", "=IF(B5=0,0,B6/B5)", "Target threshold: >= 85%"),
        (
            "Vendor QA Reported Pass Rate",
            f'=IF(B5=0,0,COUNTIF(Transcript_Audit!G2:G{last_audit_row},"PASS")/B5)',
            "Pass rate reported by external vendor",
        ),
        (
            "Vendor vs. Audit Agreement Rate",
            summary.agreement_rate_pct / 100.0,
            "Exact verdict concordance",
        ),
        (
            "Inter-Rater Reliability (Cohen's Kappa)",
            summary.cohens_kappa,
            "Target calibration kappa >= 0.80",
        ),
        (
            "Vendor Missed Failures (False Passes)",
            summary.false_pass_leaks,
            "Vendor scored PASS; secondary audit found FAIL",
        ),
        (
            "Critical P0 False-Pass Leaks",
            summary.critical_false_pass_leaks,
            "Highest risk compliance misses",
        ),
        (
            "Silent Call / Dead-Air Incidents",
            f'=COUNTIF(Transcript_Audit!I2:I{last_audit_row},"YES")',
            "Dead-air >= 10s or empty bot turns",
        ),
        (
            "Actionable Tickets Logged",
            f"=MAX(0,COUNTA(Engineering_Tickets!A2:A{len(summary.tickets) + 1}))",
            "Tickets routed to Engineering / SOP update",
        ),
    ]

    start_row = 4
    for offset, row_vals in enumerate(kpi_rows):
        r = start_row + offset
        for c, val in enumerate(row_vals, 1):
            cell = ws_kpi.cell(row=r, column=c, value=val)
            cell.font = BOLD_FONT if c == 1 and offset > 0 else BODY_FONT
        if offset == 0:
            _style_header_row(ws_kpi, r, 3)
        elif offset in {4, 5, 6}:
            ws_kpi.cell(row=r, column=2).number_format = "0.0%"
        elif offset == 7:
            ws_kpi.cell(row=r, column=2).number_format = "0.000"

    # Daily bot-health mini-table on Executive_KPIs
    dh_start = start_row + len(kpi_rows) + 2
    ws_kpi.cell(
        row=dh_start - 1, column=1, value="Daily Bot Health & Anomaly Monitoring"
    ).font = TITLE_FONT
    dh_headers = [
        "Date",
        "Bot Version",
        "Volume",
        "Pass Rate (%)",
        "P0 Critical",
        "Silent Calls",
        "Status Alert",
    ]
    for c, h in enumerate(dh_headers, 1):
        ws_kpi.cell(row=dh_start, column=c, value=h)
    _style_header_row(ws_kpi, dh_start, len(dh_headers))

    for i, dp in enumerate(summary.daily_health, 1):
        r = dh_start + i
        vals = [
            dp.date_str,
            dp.bot_version,
            dp.total_conversations,
            dp.pass_rate_pct / 100.0,
            dp.p0_critical_count,
            dp.silent_call_count,
            dp.alert_flag,
        ]
        for c, v in enumerate(vals, 1):
            cell = ws_kpi.cell(row=r, column=c, value=v)
            cell.font = BODY_FONT
        ws_kpi.cell(row=r, column=4).number_format = "0.0%"
        alert_cell = ws_kpi.cell(row=r, column=7)
        if dp.alert_flag.startswith("ALERT"):
            alert_cell.fill = RED_FILL
            alert_cell.font = RED_FONT
        else:
            alert_cell.fill = GREEN_FILL
            alert_cell.font = GREEN_FONT

    _autofit_columns(ws_kpi)

    # ── Tab 2: Transcript_Audit ──────────────────────────────────────────────
    ws_tr = wb.create_sheet("Transcript_Audit")
    tr_headers = [
        "Conversation ID",
        "Date",
        "Channel",
        "Language",
        "Bot Version",
        "Secondary Audit",
        "Vendor QA",
        "Highest Severity",
        "Silent Call",
        "Max Silence (s)",
        "Audit Findings",
    ]
    ws_tr.append(tr_headers)
    _style_header_row(ws_tr, 1, len(tr_headers))
    ws_tr.freeze_panes = "A2"

    for res in results:
        ws_tr.append(
            [
                res.conversation_id,
                res.date_str,
                res.channel,
                res.language.upper(),
                res.bot_version,
                res.secondary_verdict,
                res.vendor_verdict,
                res.highest_severity,
                "YES" if res.is_silent_call else "NO",
                res.max_silence_seconds,
                res.audit_summary,
            ]
        )

    ws_tr.conditional_formatting.add(
        f"F2:G{last_audit_row}",
        CellIsRule(operator="equal", formula=['"PASS"'], fill=GREEN_FILL, font=GREEN_FONT),
    )
    ws_tr.conditional_formatting.add(
        f"F2:G{last_audit_row}",
        CellIsRule(operator="equal", formula=['"FAIL"'], fill=RED_FILL, font=RED_FONT),
    )
    _autofit_columns(ws_tr)

    # ── Tab 3: Vendor_QA_Disputes ────────────────────────────────────────────
    ws_disp = wb.create_sheet("Vendor_QA_Disputes")
    disp_headers = [
        "Conversation ID",
        "Date",
        "Channel",
        "Language",
        "Vendor Score",
        "Secondary Audit",
        "Dispute Type",
        "Severity",
        "Calibration Action",
        "Rationale",
    ]
    ws_disp.append(disp_headers)
    _style_header_row(ws_disp, 1, len(disp_headers))
    ws_disp.freeze_panes = "A2"

    for d in summary.disputes:
        ws_disp.append(
            [
                d.conversation_id,
                d.date_str,
                d.channel,
                d.language.upper(),
                d.vendor_verdict,
                d.secondary_verdict,
                d.dispute_type,
                d.highest_severity,
                d.calibration_action,
                d.audit_summary,
            ]
        )
    _autofit_columns(ws_disp)

    # ── Tab 4: Engineering_Tickets ───────────────────────────────────────────
    ws_tk = wb.create_sheet("Engineering_Tickets")
    tk_headers = [
        "Ticket ID",
        "Conversation ID",
        "Date",
        "Bot Version",
        "Channel",
        "Language",
        "Severity",
        "SOP Code",
        "Category",
        "Routing",
        "Reproducible Detail",
    ]
    ws_tk.append(tk_headers)
    _style_header_row(ws_tk, 1, len(tk_headers))
    ws_tk.freeze_panes = "A2"

    for t in summary.tickets:
        ws_tk.append(
            [
                t.ticket_id,
                t.conversation_id,
                t.date_str,
                t.bot_version,
                t.channel,
                t.language.upper(),
                t.severity,
                t.sop_code,
                t.category,
                t.routing,
                t.description,
            ]
        )
    _autofit_columns(ws_tk)

    return wb


def save_excel_report(
    results: list[AuditResult], summary: CalibrationSummary, out_path: Path
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb = build_excel_workbook(results, summary)
    wb.save(out_path)
    return out_path


def excel_report_bytes(results: list[AuditResult], summary: CalibrationSummary) -> bytes:
    buf = BytesIO()
    wb = build_excel_workbook(results, summary)
    wb.save(buf)
    return buf.getvalue()
