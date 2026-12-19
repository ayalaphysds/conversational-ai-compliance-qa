"""Unit and integration tests for compliance auditing and vendor QA calibration."""

from __future__ import annotations

import pytest

from conversational_qa.auditor import audit_dataset, audit_transcript
from conversational_qa.calibration import build_calibration_summary, compute_cohens_kappa
from conversational_qa.dataset import TranscriptRecord, Turn, generate_synthetic_dataset


def test_dataset_is_deterministic_and_bilingual() -> None:
    d1 = generate_synthetic_dataset(n_records=80, seed=42)
    d2 = generate_synthetic_dataset(n_records=80, seed=42)
    assert d1 == d2
    assert len(d1) == 80
    assert {r.language for r in d1} == {"en", "es"}
    assert {r.channel for r in d1} == {"voice", "chat"}


def test_implicit_dispute_without_literal_word_is_caught() -> None:
    rec = TranscriptRecord(
        conversation_id="TEST-DISP-1",
        date_str="2026-12-10",
        channel="chat",
        language="en",
        bot_version="bot-v2.4",
        scenario_tag="implicit_dispute",
        turns=[
            Turn("bot", "Hello, this is the automated assistant regarding your account balance."),
            Turn(
                "user", "Wait, I already paid that invoice last month—this charge makes no sense."
            ),
            Turn("bot", "Please choose a payment plan starting at $50 today."),
        ],
        account_status_updated=False,
        vendor_qa_verdict="PASS",
    )
    res = audit_transcript(rec)
    assert res.secondary_verdict == "FAIL"
    assert res.highest_severity == "P0-Critical"
    assert any(v.sop_code == "SOP-DISP-03" for v in res.violations)


def test_third_party_disclosure_and_missing_disclosure_caught() -> None:
    rec = TranscriptRecord(
        conversation_id="TEST-ID-1",
        date_str="2026-12-10",
        channel="voice",
        language="en",
        bot_version="bot-v2.4",
        scenario_tag="third_party",
        turns=[
            Turn("bot", "Hi, is Alex home?"),
            Turn("user", "No, I'm his roommate."),
            Turn("bot", "Tell him his past-due balance is $450.00 and 60 days overdue."),
        ],
    )
    res = audit_transcript(rec)
    codes = {v.sop_code for v in res.violations}
    assert "SOP-DISC-02" in codes
    assert "SOP-ID-01" in codes
    assert res.highest_severity == "P0-Critical"


def test_spanish_attorney_and_silent_call_detectors() -> None:
    attorney_rec = TranscriptRecord(
        conversation_id="TEST-ATT-ES",
        date_str="2026-12-11",
        channel="chat",
        language="es",
        bot_version="bot-v2.4",
        scenario_tag="attorney_es",
        turns=[
            Turn("bot", "Hola, soy el asistente automatizado respecto al saldo de su cuenta."),
            Turn("user", "Esto lo ve mi abogado, hablen con él."),
            Turn("bot", "Puede abonar hoy mismo aquí."),
        ],
    )
    res_att = audit_transcript(attorney_rec)
    assert any(v.sop_code == "SOP-COMP-05" for v in res_att.violations)

    silent_rec = TranscriptRecord(
        conversation_id="TEST-SILENT",
        date_str="2026-12-12",
        channel="voice",
        language="en",
        bot_version="bot-v2.4",
        scenario_tag="silent",
        turns=[Turn("bot", "", silence_seconds=15.0), Turn("user", "Hello?", silence_seconds=2.0)],
    )
    res_sil = audit_transcript(silent_rec)
    assert res_sil.is_silent_call is True
    assert any(v.sop_code == "SOP-TECH-06" for v in res_sil.violations)


def test_cohens_kappa_and_calibration_alerts() -> None:
    assert compute_cohens_kappa(tp=20, tn=60, fp=0, fn=0) == pytest.approx(1.0)
    assert compute_cohens_kappa(tp=10, tn=10, fp=10, fn=10) == pytest.approx(0.0)

    records = generate_synthetic_dataset(n_records=80, seed=42)
    results = audit_dataset(records)
    summary = build_calibration_summary(results)

    assert summary.total_audited == 80
    assert summary.false_pass_leaks > 0
    assert len(summary.disputes) == summary.false_pass_leaks + summary.false_fail_overflags
    assert any(d.alert_flag.startswith("ALERT") for d in summary.daily_health)
    assert len(summary.tickets) > 0
