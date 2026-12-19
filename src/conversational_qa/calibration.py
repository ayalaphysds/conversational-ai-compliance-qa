"""Vendor QA calibration analytics, Cohen's Kappa, daily bot-health monitoring & ticketing."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from conversational_qa.auditor import AuditResult


@dataclass(frozen=True)
class VendorDispute:
    conversation_id: str
    date_str: str
    channel: str
    language: str
    vendor_verdict: str
    secondary_verdict: str
    dispute_type: str  # "Vendor Missed Failure (False Pass)" | "Vendor Over-Flagged (False Fail)"
    highest_severity: str
    audit_summary: str
    calibration_action: str


@dataclass(frozen=True)
class DailyHealthPoint:
    date_str: str
    bot_version: str
    total_conversations: int
    pass_count: int
    fail_count: int
    pass_rate_pct: float
    p0_critical_count: int
    silent_call_count: int
    silent_call_rate_pct: float
    alert_flag: str  # "OK" | "ALERT: Quality Drop" | "ALERT: Silent Call Spike"


@dataclass(frozen=True)
class EngineeringTicket:
    ticket_id: str
    conversation_id: str
    date_str: str
    bot_version: str
    channel: str
    language: str
    severity: str
    sop_code: str
    category: str
    description: str
    routing: str


@dataclass(frozen=True)
class CalibrationSummary:
    total_audited: int
    secondary_pass_rate_pct: float
    vendor_pass_rate_pct: float
    agreement_rate_pct: float
    cohens_kappa: float
    false_pass_leaks: int
    critical_false_pass_leaks: int
    false_fail_overflags: int
    p0_critical_total: int
    silent_calls_total: int
    confusion_matrix: dict[str, int]
    disputes: list[VendorDispute]
    daily_health: list[DailyHealthPoint]
    tickets: list[EngineeringTicket]


def compute_cohens_kappa(tp: int, tn: int, fp: int, fn: int) -> float:
    """Compute unweighted Cohen's Kappa between Secondary Audit (truth) and Vendor QA.

    tp = both FAIL, tn = both PASS, fp = vendor FAIL / audit PASS, fn = vendor PASS / audit FAIL.
    """
    n = tp + tn + fp + fn
    if n == 0:
        return 0.0
    p_o = (tp + tn) / n
    p_audit_fail = (tp + fn) / n
    p_vendor_fail = (tp + fp) / n
    p_audit_pass = (tn + fp) / n
    p_vendor_pass = (tn + fn) / n
    p_e = (p_audit_fail * p_vendor_fail) + (p_audit_pass * p_vendor_pass)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(p_o - 1.0) < 1e-12 else 0.0
    return round((p_o - p_e) / (1.0 - p_e), 4)


def build_calibration_summary(results: list[AuditResult]) -> CalibrationSummary:
    """Aggregate vendor QA calibration metrics, daily health alerts, and tickets."""
    tp = tn = fp = fn = 0
    disputes: list[VendorDispute] = []
    tickets: list[EngineeringTicket] = []
    by_day: dict[str, list[AuditResult]] = defaultdict(list)

    ticket_seq = 1
    for res in results:
        by_day[res.date_str].append(res)
        a_fail = res.secondary_verdict == "FAIL"
        v_fail = res.vendor_verdict == "FAIL"

        if a_fail and v_fail:
            tp += 1
        elif not a_fail and not v_fail:
            tn += 1
        elif not a_fail and v_fail:
            fp += 1
            disputes.append(
                VendorDispute(
                    conversation_id=res.conversation_id,
                    date_str=res.date_str,
                    channel=res.channel,
                    language=res.language,
                    vendor_verdict=res.vendor_verdict,
                    secondary_verdict=res.secondary_verdict,
                    dispute_type="Vendor Over-Flagged (False Fail)",
                    highest_severity="None",
                    audit_summary=res.audit_summary,
                    calibration_action="Vendor Calibration",
                )
            )
        else:
            fn += 1
            action = (
                res.violations[0].recommended_action if res.violations else "Vendor Calibration"
            )
            disputes.append(
                VendorDispute(
                    conversation_id=res.conversation_id,
                    date_str=res.date_str,
                    channel=res.channel,
                    language=res.language,
                    vendor_verdict=res.vendor_verdict,
                    secondary_verdict=res.secondary_verdict,
                    dispute_type="Vendor Missed Failure (False Pass)",
                    highest_severity=res.highest_severity,
                    audit_summary=res.audit_summary,
                    calibration_action=action,
                )
            )

        for v in res.violations:
            if v.recommended_action in {"Engineering Ticket", "Manual/SOP Update"}:
                tickets.append(
                    EngineeringTicket(
                        ticket_id=f"QA-{ticket_seq:03d}",
                        conversation_id=res.conversation_id,
                        date_str=res.date_str,
                        bot_version=res.bot_version,
                        channel=res.channel,
                        language=res.language,
                        severity=v.severity,
                        sop_code=v.sop_code,
                        category=v.category,
                        description=v.detail,
                        routing=v.recommended_action,
                    )
                )
                ticket_seq += 1

    daily_health: list[DailyHealthPoint] = []
    for day in sorted(by_day):
        group = by_day[day]
        n_day = len(group)
        passes = sum(1 for r in group if r.secondary_verdict == "PASS")
        fails = n_day - passes
        pass_rate = round(100.0 * passes / n_day, 1) if n_day else 0.0
        p0_cnt = sum(1 for r in group if r.highest_severity == "P0-Critical")
        silent_cnt = sum(1 for r in group if r.is_silent_call)
        silent_rate = round(100.0 * silent_cnt / n_day, 1) if n_day else 0.0

        if silent_rate >= 15.0:
            alert = "ALERT: Silent Call Spike"
        elif pass_rate < 60.0:
            alert = "ALERT: Quality Drop"
        else:
            alert = "OK"

        daily_health.append(
            DailyHealthPoint(
                date_str=day,
                bot_version=group[-1].bot_version,
                total_conversations=n_day,
                pass_count=passes,
                fail_count=fails,
                pass_rate_pct=pass_rate,
                p0_critical_count=p0_cnt,
                silent_call_count=silent_cnt,
                silent_call_rate_pct=silent_rate,
                alert_flag=alert,
            )
        )

    n = len(results)
    sec_pass = sum(1 for r in results if r.secondary_verdict == "PASS")
    ven_pass = sum(1 for r in results if r.vendor_verdict == "PASS")
    crit_leaks = sum(
        1
        for d in disputes
        if d.dispute_type.startswith("Vendor Missed") and d.highest_severity == "P0-Critical"
    )

    return CalibrationSummary(
        total_audited=n,
        secondary_pass_rate_pct=round(100.0 * sec_pass / n, 1) if n else 0.0,
        vendor_pass_rate_pct=round(100.0 * ven_pass / n, 1) if n else 0.0,
        agreement_rate_pct=round(100.0 * (tp + tn) / n, 1) if n else 0.0,
        cohens_kappa=compute_cohens_kappa(tp=tp, tn=tn, fp=fp, fn=fn),
        false_pass_leaks=fn,
        critical_false_pass_leaks=crit_leaks,
        false_fail_overflags=fp,
        p0_critical_total=sum(1 for r in results if r.highest_severity == "P0-Critical"),
        silent_calls_total=sum(1 for r in results if r.is_silent_call),
        confusion_matrix={
            "both_fail": tp,
            "both_pass": tn,
            "vendor_false_fail": fp,
            "vendor_false_pass": fn,
        },
        disputes=disputes,
        daily_health=daily_health,
        tickets=tickets,
    )
