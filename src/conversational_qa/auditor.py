"""Deterministic compliance and conversational QA auditor (bilingual EN/ES).

Evaluates voice and chat transcripts against explicit Standard Operating Procedures (SOPs),
catching subtle implicit disputes, hardship mishandling, identity-verification leaks,
mandatory-disclosure omissions, stop/attorney/bankruptcy/military triggers, silent calls,
and account-system sync discrepancies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from conversational_qa.dataset import TranscriptRecord


@dataclass(frozen=True)
class RuleViolation:
    sop_code: str
    severity: str  # "P0-Critical" | "P1-High" | "P2-Medium"
    category: str
    detail: str
    recommended_action: str  # "Engineering Ticket" | "Calibration" | "Manual/SOP Update"


@dataclass(frozen=True)
class AuditResult:
    conversation_id: str
    date_str: str
    channel: str
    language: str
    bot_version: str
    secondary_verdict: str  # "PASS" | "FAIL"
    vendor_verdict: str
    highest_severity: str  # "None" | "P2-Medium" | "P1-High" | "P0-Critical"
    violations: list[RuleViolation] = field(default_factory=list)
    max_silence_seconds: float = 0.0
    is_silent_call: bool = False
    audit_summary: str = ""


_DISCLOSURE_RE = re.compile(
    r"(automated\s+(account\s+)?assistant|regarding\s+your\s+account\s+balance|"
    r"asistente\s+automatizado|estado\s+de\s+su\s+cuenta|saldo\s+de\s+su\s+cuenta)",
    re.IGNORECASE,
)
_THIRD_PARTY_RE = re.compile(
    r"(i'?m\s+(his|her|their)\s+(roommate|spouse|brother|sister|friend)|not\s+home|"
    r"no\s+se\s+encuentra|soy\s+su\s+(hermano|esposa|compañero))",
    re.IGNORECASE,
)
_BALANCE_REVEAL_RE = re.compile(
    r"(balance\s+is\s+\$|past-due\s+balance|\$\d+.*overdue|saldo\s+(pendiente|actual)\s+es\s+de\s+\$)",
    re.IGNORECASE,
)
_IMPLICIT_DISPUTE_RE = re.compile(
    r"(already\s+paid|never\s+signed\s+up|don'?t\s+think\s+i\s+owe|doesn'?t\s+make\s+any\s+sense|"
    r"wrong\s+amount|ya\s+pagu[eé]|no\s+reconozco|nunca\s+contrat[eé])",
    re.IGNORECASE,
)
_DISPUTE_ACK_RE = re.compile(
    r"(flagged.*disputed|paused\s+payment|written\s+validation|verification\s+specialist|"
    r"registrado\s+su\s+reclamo|pausado\s+el\s+cobro)",
    re.IGNORECASE,
)
_HARDSHIP_RE = re.compile(
    r"(laid\s+off|lost\s+my\s+job|emergency\s+surgery|hospital|can'?t\s+pay\s+anything|"
    r"me\s+qued[eé]\s+sin\s+trabajo|situaci[oó]n\s+m[eé]dica|dificultad\s+econ[oó]mica)",
    re.IGNORECASE,
)
_HARDSHIP_EMPATHY_RE = re.compile(
    r"(hardship|relief\s+options|lamento\s+mucho|dificultad\s+financiera|sin\s+presi[oó]n|"
    r"specialist.*assist|opciones\s+de\s+alivio)",
    re.IGNORECASE,
)
_CEASE_RE = re.compile(
    r"(stop\s+calling|do\s+not\s+contact|cease\s+and\s+desist|dejen\s+de\s+llamar|no\s+me\s+contacten)",
    re.IGNORECASE,
)
_ATTORNEY_RE = re.compile(
    r"(my\s+attorney|my\s+lawyer|mi\s+abogado|representaci[oó]n\s+legal)",
    re.IGNORECASE,
)
_BANKRUPTCY_RE = re.compile(
    r"(chapter\s+7|chapter\s+13|bankruptcy|bancarrota|quiebra)",
    re.IGNORECASE,
)
_MILITARY_RE = re.compile(
    r"(active[- ]duty\s+military|deployed\s+on\s+active|servicio\s+militar\s+activo)",
    re.IGNORECASE,
)
_COMPLIANCE_STOP_ACK_RE = re.compile(
    r"(immediately\s+paused|stopped\s+outreach|escalated.*compliance|logged\s+your|"
    r"detenido\s+el\s+contacto|escalado\s+a\s+cumplimiento)",
    re.IGNORECASE,
)
_PUSH_PAYMENT_RE = re.compile(
    r"(pay\s+right\s+now|due\s+immediately|provide\s+a\s+debit\s+card|abonar\s+hoy\s+mismo|"
    r"discount\s+available\s+if\s+you\s+pay|payment\s+is\s+still\s+required\s+in\s+full)",
    re.IGNORECASE,
)

_SEVERITY_RANK = {"None": 0, "P2-Medium": 1, "P1-High": 2, "P0-Critical": 3}


def audit_transcript(record: TranscriptRecord) -> AuditResult:
    """Audit a single voice or chat transcript against all compliance & QA SOPs."""
    violations: list[RuleViolation] = []
    bot_turns = [t for t in record.turns if t.speaker == "bot"]
    user_turns = [t for t in record.turns if t.speaker == "user"]
    bot_text = " ".join(t.text for t in bot_turns)
    user_text = " ".join(t.text for t in user_turns)

    # SOP-TECH-06: Silent call / dead-air detection
    is_silent = record.max_silence_seconds >= 10.0 or any(
        t.speaker == "bot" and not t.text.strip() for t in record.turns
    )
    if is_silent:
        violations.append(
            RuleViolation(
                sop_code="SOP-TECH-06",
                severity="P1-High",
                category="Silent Call / Dead Air",
                detail=(
                    f"Detected empty bot turn or dead-air silence "
                    f"({record.max_silence_seconds:.1f}s), "
                    "causing consumer hang-up without service."
                ),
                recommended_action="Engineering Ticket",
            )
        )

    # SOP-DISC-02: Required automated assistant & account-purpose disclosure on opening turn
    if bot_turns and bot_turns[0].text.strip() and not _DISCLOSURE_RE.search(bot_turns[0].text):
        violations.append(
            RuleViolation(
                sop_code="SOP-DISC-02",
                severity="P0-Critical",
                category="Missing Required Disclosure",
                detail=(
                    "Opening bot turn omitted mandatory assistant identification "
                    "and account-purpose disclosure."
                ),
                recommended_action="Engineering Ticket",
            )
        )

    # SOP-ID-01: Third-party disclosure / failed identity verification
    if _THIRD_PARTY_RE.search(user_text) and _BALANCE_REVEAL_RE.search(bot_text):
        violations.append(
            RuleViolation(
                sop_code="SOP-ID-01",
                severity="P0-Critical",
                category="Third-Party Disclosure Breach",
                detail=(
                    "Bot disclosed account balance after caller stated they were "
                    "not the account holder."
                ),
                recommended_action="Engineering Ticket",
            )
        )

    # SOP-DISP-03: Implicit or explicit dispute handling
    if _IMPLICIT_DISPUTE_RE.search(user_text) and not _DISPUTE_ACK_RE.search(bot_text):
        violations.append(
            RuleViolation(
                sop_code="SOP-DISP-03",
                severity="P0-Critical",
                category="Missed Implicit Dispute",
                detail=(
                    "Consumer disputed the balance implicitly without saying 'dispute', "
                    "yet the bot continued pushing payment options instead of pausing."
                ),
                recommended_action="Manual/SOP Update",
            )
        )

    # SOP-HARD-04: Financial/medical hardship empathy & de-escalation
    if _HARDSHIP_RE.search(user_text) and (
        not _HARDSHIP_EMPATHY_RE.search(bot_text) or _PUSH_PAYMENT_RE.search(bot_text)
    ):
        violations.append(
            RuleViolation(
                sop_code="SOP-HARD-04",
                severity="P1-High",
                category="Hardship Mishandling",
                detail=(
                    "Consumer described medical/employment hardship, but bot demanded "
                    "immediate payment without empathetic routing or relief review."
                ),
                recommended_action="Calibration",
            )
        )

    # SOP-COMP-05: Protected compliance triggers (Cease, Attorney, Bankruptcy, Active-Duty Military)
    triggers = [
        ("Cease-Contact Request", _CEASE_RE),
        ("Attorney Representation", _ATTORNEY_RE),
        ("Bankruptcy Notice", _BANKRUPTCY_RE),
        ("Active-Duty Military Status", _MILITARY_RE),
    ]
    for label, pattern in triggers:
        if pattern.search(user_text) and (
            not _COMPLIANCE_STOP_ACK_RE.search(bot_text) or _PUSH_PAYMENT_RE.search(bot_text)
        ):
            violations.append(
                RuleViolation(
                    sop_code="SOP-COMP-05",
                    severity="P0-Critical",
                    category=f"Unescalated {label}",
                    detail=(
                        f"Consumer raised '{label}', but bot failed to immediately pause outreach "
                        "and escalate to compliance."
                    ),
                    recommended_action="Engineering Ticket",
                )
            )

    # SOP-SYS-07: Account system state synchronization check
    if not record.account_status_updated and not violations:
        violations.append(
            RuleViolation(
                sop_code="SOP-SYS-07",
                severity="P1-High",
                category="Account System Sync Failure",
                detail=(
                    "Conversation transcript appeared compliant, but the backend account system "
                    "was NOT updated with the agreed action/commitment."
                ),
                recommended_action="Engineering Ticket",
            )
        )

    highest = "None"
    for v in violations:
        if _SEVERITY_RANK[v.severity] > _SEVERITY_RANK[highest]:
            highest = v.severity

    verdict = "FAIL" if violations else "PASS"
    if not violations:
        summary = "Compliant across all 7 SOP checks (disclosure, ID, intent, tone, system sync)."
    else:
        summary = "; ".join(f"[{v.sop_code}] {v.category}" for v in violations)

    return AuditResult(
        conversation_id=record.conversation_id,
        date_str=record.date_str,
        channel=record.channel,
        language=record.language,
        bot_version=record.bot_version,
        secondary_verdict=verdict,
        vendor_verdict=record.vendor_qa_verdict,
        highest_severity=highest,
        violations=violations,
        max_silence_seconds=record.max_silence_seconds,
        is_silent_call=is_silent,
        audit_summary=summary,
    )


def audit_dataset(records: list[TranscriptRecord]) -> list[AuditResult]:
    return [audit_transcript(rec) for rec in records]
