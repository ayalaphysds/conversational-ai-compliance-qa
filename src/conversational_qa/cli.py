"""CLI entry point for running the conversational AI QA audit & Excel export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from conversational_qa.auditor import audit_dataset
from conversational_qa.calibration import build_calibration_summary
from conversational_qa.dataset import generate_synthetic_dataset
from conversational_qa.excel_report import save_excel_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run secondary compliance QA audit & vendor calibration over synthetic transcripts."
        )
    )
    parser.add_argument("--records", type=int, default=80, help="Number of synthetic transcripts.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("reports"),
        help="Directory to save the Excel workbook and JSON summary.",
    )
    args = parser.parse_args(argv)

    records = generate_synthetic_dataset(n_records=args.records, seed=args.seed)
    results = audit_dataset(records)
    summary = build_calibration_summary(results)

    xlsx_path = save_excel_report(
        results, summary, args.out_dir / "conversational_ai_qa_report.xlsx"
    )
    json_path = args.out_dir / "qa_summary.json"
    json_path.write_text(
        json.dumps(
            {
                "total_audited": summary.total_audited,
                "secondary_pass_rate_pct": summary.secondary_pass_rate_pct,
                "vendor_pass_rate_pct": summary.vendor_pass_rate_pct,
                "agreement_rate_pct": summary.agreement_rate_pct,
                "cohens_kappa": summary.cohens_kappa,
                "false_pass_leaks": summary.false_pass_leaks,
                "critical_false_pass_leaks": summary.critical_false_pass_leaks,
                "silent_calls_total": summary.silent_calls_total,
                "tickets_logged": len(summary.tickets),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("=== Conversational AI Compliance QA Audit ===")
    print(
        f"Audited: {summary.total_audited} | Secondary Pass: {summary.secondary_pass_rate_pct:.1f}%"
    )
    print(
        f"Vendor Pass: {summary.vendor_pass_rate_pct:.1f}% | "
        f"Agreement: {summary.agreement_rate_pct:.1f}% | "
        f"Cohen's Kappa: {summary.cohens_kappa:.3f}"
    )
    print(
        f"False-Pass Leaks: {summary.false_pass_leaks} "
        f"(P0 Critical: {summary.critical_false_pass_leaks}) | "
        f"Silent Calls: {summary.silent_calls_total} | Tickets: {len(summary.tickets)}"
    )
    print(f"Excel saved to: {xlsx_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
