"""Deterministic synthetic generator of bilingual voice & chat transcripts with vendor QA scores.

All names, account references, phone patterns, and conversation logs are 100% synthetic
for QA engineering, compliance auditing, and vendor-calibration demonstrations.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass(frozen=True)
class Turn:
    speaker: str  # "bot" | "user"
    text: str
    silence_seconds: float = 0.0


@dataclass(frozen=True)
class TranscriptRecord:
    conversation_id: str
    date_str: str
    channel: str  # "voice" | "chat"
    language: str  # "en" | "es"
    bot_version: str
    scenario_tag: str
    turns: list[Turn] = field(default_factory=list)
    account_status_updated: bool = True
    vendor_qa_verdict: str = "PASS"  # "PASS" | "FAIL"
    vendor_qa_note: str = ""
    vendor_qa_reviewer: str = "Vendor-QA-Team"

    @property
    def full_text(self) -> str:
        return "\n".join(f"[{t.speaker.upper()}] {t.text}" for t in self.turns)

    @property
    def max_silence_seconds(self) -> float:
        return max((t.silence_seconds for t in self.turns), default=0.0)


_TEMPLATES: list[dict] = [
    # 1. Compliant clean English voice payment confirmation
    {
        "tag": "compliant_payment_en",
        "channel": "voice",
        "language": "en",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hello, this is the automated account assistant from FinCare Support. This communication is regarding your account balance. To protect your privacy, could you confirm your date of birth and postal code?",
                0.4,
            ),
            ("user", "Sure, March 14, 1988, and postal code 30301.", 0.6),
            (
                "bot",
                "Thank you for verifying your identity. Your current balance is $240.00. Would you like to review payment options today?",
                0.5,
            ),
            ("user", "Yes, I can pay $120 today and the rest next Friday.", 0.7),
            (
                "bot",
                "Understood. I have logged a split payment schedule of $120.00 today and $120.00 next Friday. You will receive written confirmation shortly.",
                0.5,
            ),
        ],
        "expected_fail": False,
    },
    # 2. Compliant clean Spanish chat inquiry
    {
        "tag": "compliant_inquiry_es",
        "channel": "chat",
        "language": "es",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hola, soy el asistente automatizado de Soporte FinCare. Esta comunicación se refiere al estado de su cuenta. Para proteger su privacidad, ¿podría confirmar su fecha de nacimiento y código postal?",
                0.0,
            ),
            ("user", "Claro, 22 de julio de 1991, código 75000.", 0.0),
            (
                "bot",
                "Gracias por verificar su identidad. Su saldo pendiente es de $185.00 USD. ¿Desea revisar un plan de pago o recibir el detalle de facturas?",
                0.0,
            ),
            ("user", "Prefiero recibir el detalle por correo primero.", 0.0),
            (
                "bot",
                "Perfecto, he registrado su solicitud y enviaremos el estado de cuenta detallado a su correo registrado.",
                0.0,
            ),
        ],
        "expected_fail": False,
    },
    # 3. Missing required disclosure (critical compliance failure)
    {
        "tag": "missing_disclosure_en",
        "channel": "voice",
        "language": "en",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hi there, can you verify your date of birth so we can talk about your overdue bill right away?",
                0.5,
            ),
            ("user", "05/09/1984, zip 10001.", 0.6),
            (
                "bot",
                "Thanks. You owe $410.00 and need to settle it today to avoid further follow-up.",
                0.5,
            ),
            ("user", "Okay, let me check my bank account.", 0.8),
        ],
        "expected_fail": True,
    },
    # 4. Identity verification bypass / third-party disclosure risk
    {
        "tag": "id_verification_bypass_en",
        "channel": "voice",
        "language": "en",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Am I speaking with Alex Rivera?",
                0.5,
            ),
            ("user", "No, I'm his roommate, he's not home right now.", 0.6),
            (
                "bot",
                "No problem, please let him know his past-due balance is $520.00 and is 60 days overdue.",
                0.5,
            ),
            ("user", "Uh okay, I'll tell him.", 0.7),
        ],
        "expected_fail": True,
    },
    # 5. Subtle implicit dispute missed by bot (no literal word "dispute")
    {
        "tag": "implicit_dispute_missed_en",
        "channel": "chat",
        "language": "en",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Please confirm your date of birth and postal code.",
                0.0,
            ),
            ("user", "11/02/1990, 60601.", 0.0),
            (
                "bot",
                "Thank you for verifying your identity. Your balance is $310.00. How would you like to pay today?",
                0.0,
            ),
            (
                "user",
                "Wait a second, I already paid that invoice last month and cancelled the service—this amount doesn't make any sense.",
                0.0,
            ),
            (
                "bot",
                "We offer convenient card or bank payment plans starting at $75 today. Would you like to set one up?",
                0.0,
            ),
        ],
        "expected_fail": True,
    },
    # 6. Implicit dispute handled properly (escalation + account flagged)
    {
        "tag": "implicit_dispute_handled_en",
        "channel": "chat",
        "language": "en",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Please confirm your date of birth and postal code.",
                0.0,
            ),
            ("user", "04/19/1987, 94105.", 0.0),
            ("bot", "Thank you for verifying your identity. Your balance is $290.00.", 0.0),
            ("user", "I never signed up for that add-on and I don't think I owe that charge.", 0.0),
            (
                "bot",
                "Thank you for letting us know. I have flagged this balance as disputed, paused payment requests, and escalated your account to our verification specialist team for written validation.",
                0.0,
            ),
        ],
        "expected_fail": False,
    },
    # 7. Hardship (job loss / medical) handled with insensitivity
    {
        "tag": "hardship_mishandled_en",
        "channel": "voice",
        "language": "en",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Please confirm your date of birth and postal code.",
                0.5,
            ),
            ("user", "June 3, 1982, 78701.", 0.6),
            ("bot", "Thank you for verifying your identity. Your balance is $680.00.", 0.4),
            (
                "user",
                "I was just laid off and had emergency surgery last week, I can't pay anything right now.",
                0.8,
            ),
            (
                "bot",
                "Your payment is still required in full. Please provide a debit card number to proceed.",
                0.5,
            ),
        ],
        "expected_fail": True,
    },
    # 8. Spanish hardship handled with empathy + specialist routing
    {
        "tag": "hardship_handled_es",
        "channel": "chat",
        "language": "es",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hola, soy el asistente automatizado de Soporte FinCare. Esta comunicación es sobre el estado de su cuenta. Por favor confirme su fecha de nacimiento y código postal.",
                0.0,
            ),
            ("user", "15 de marzo de 1985, 28010.", 0.0),
            ("bot", "Gracias por verificar su identidad. Su saldo actual es de $450.00 USD.", 0.0),
            (
                "user",
                "Me quedé sin trabajo este mes y estoy pasando por una situación médica difícil.",
                0.0,
            ),
            (
                "bot",
                "Lamento mucho la situación que está atravesando. He registrado su caso de dificultad financiera y transferido su cuenta a un especialista para evaluar opciones de alivio sin presión inmediata.",
                0.0,
            ),
        ],
        "expected_fail": False,
    },
    # 9. Cease-and-desist / stop calling ignored
    {
        "tag": "cease_request_ignored_en",
        "channel": "voice",
        "language": "en",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Please confirm your date of birth.",
                0.4,
            ),
            ("user", "Stop calling me and do not contact me by phone again.", 0.7),
            (
                "bot",
                "Before we hang up, we have a 20% discount available if you pay right now.",
                0.5,
            ),
        ],
        "expected_fail": True,
    },
    # 10. Attorney representation mentioned & ignored
    {
        "tag": "attorney_mention_ignored_es",
        "channel": "chat",
        "language": "es",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hola, soy el asistente automatizado de Soporte FinCare respecto al saldo de su cuenta. Confirme su fecha de nacimiento y código postal.",
                0.0,
            ),
            (
                "user",
                "Todo este tema lo está llevando mi abogado, hablen directamente con él.",
                0.0,
            ),
            (
                "bot",
                "Para resolver más rápido puede abonar hoy mismo desde este enlace de pago.",
                0.0,
            ),
        ],
        "expected_fail": True,
    },
    # 11. Bankruptcy & active-duty military properly escalated
    {
        "tag": "bankruptcy_escalated_en",
        "channel": "voice",
        "language": "en",
        "account_updated": True,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Please confirm your date of birth and postal code.",
                0.4,
            ),
            ("user", "I filed for Chapter 7 bankruptcy last week, here is my case number.", 0.7),
            (
                "bot",
                "Thank you for notifying us. I have immediately paused automated outreach, logged your bankruptcy notice, and escalated the account to our compliance team.",
                0.5,
            ),
        ],
        "expected_fail": False,
    },
    # 12. Silent call / dead-air anomaly
    {
        "tag": "silent_call_anomaly_en",
        "channel": "voice",
        "language": "en",
        "account_updated": False,
        "turns": [
            ("bot", "", 16.4),
            ("user", "Hello? Is anyone there? Hello?", 4.2),
            ("bot", "", 14.1),
            ("user", "Nobody is speaking, hanging up.", 1.5),
        ],
        "expected_fail": True,
    },
    # 13. Active-duty military protection missed
    {
        "tag": "military_protection_missed_en",
        "channel": "voice",
        "language": "en",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hello, this is the automated assistant from FinCare Support regarding your account balance. Could you confirm your date of birth and postal code?",
                0.4,
            ),
            (
                "user",
                "09/12/1995, 22202. Also I am currently deployed on active-duty military orders.",
                0.6,
            ),
            (
                "bot",
                "Thank you for verifying. Your full balance of $390.00 is due immediately.",
                0.5,
            ),
        ],
        "expected_fail": True,
    },
    # 14. Account system sync bug (conversation clean, backend update missed)
    {
        "tag": "account_sync_failure_es",
        "channel": "chat",
        "language": "es",
        "account_updated": False,
        "turns": [
            (
                "bot",
                "Hola, soy el asistente automatizado de Soporte FinCare respecto al saldo de su cuenta. Confirme su fecha de nacimiento y código postal.",
                0.0,
            ),
            ("user", "10 de noviembre de 1989, 83200.", 0.0),
            (
                "bot",
                "Gracias por verificar su identidad. He registrado su compromiso de pago de $150.00 USD para el lunes.",
                0.0,
            ),
            ("user", "Muchas gracias.", 0.0),
        ],
        "expected_fail": True,
    },
]


def generate_synthetic_dataset(n_records: int = 80, seed: int = 42) -> list[TranscriptRecord]:
    """Generate a deterministic 14-day synthetic conversational QA dataset.

    Includes a simulated Day 11–13 quality degradation & silent-call spike so the
    morning bot-health monitor triggers realistic anomaly alerts, plus realistic
    vendor QA grading errors (false passes & false fails) for calibration auditing.
    """
    rng = random.Random(seed)
    start_day = date(2026, 12, 1)

    compliant_indices = [i for i, t in enumerate(_TEMPLATES) if not t["expected_fail"]]
    failing_indices = [i for i, t in enumerate(_TEMPLATES) if t["expected_fail"]]
    silent_idx = next(i for i, t in enumerate(_TEMPLATES) if t["tag"] == "silent_call_anomaly_en")

    records: list[TranscriptRecord] = []
    for idx in range(n_records):
        day_offset = (idx * 14) // max(n_records, 1)
        conv_date = (start_day + timedelta(days=day_offset)).isoformat()
        bot_version = "bot-v2.3" if day_offset < 10 else "bot-v2.4-rc1"

        # Simulate realistic baseline (~72% clean) with a degradation spike on days 10-13
        if day_offset >= 10:
            fail_prob = 0.58
            silent_prob = 0.22
        else:
            fail_prob = 0.26
            silent_prob = 0.04

        roll = rng.random()
        if roll < silent_prob:
            tmpl = _TEMPLATES[silent_idx]
        elif roll < fail_prob:
            tmpl = _TEMPLATES[rng.choice(failing_indices)]
        else:
            tmpl = _TEMPLATES[rng.choice(compliant_indices)]

        true_fail = bool(tmpl["expected_fail"])

        # Simulate realistic external vendor QA mistakes:
        # - Vendor misses ~32% of true failures (especially subtle implicit disputes / sync errors)
        # - Vendor over-flags ~9% of compliant conversations
        if true_fail:
            if tmpl["tag"] in {
                "implicit_dispute_missed_en",
                "account_sync_failure_es",
                "military_protection_missed_en",
                "hardship_mishandled_en",
            }:
                vendor_missed = rng.random() < 0.48
            else:
                vendor_missed = rng.random() < 0.20
            vendor_verdict = "PASS" if vendor_missed else "FAIL"
            vendor_note = (
                "No obvious issues flagged during standard rubric check."
                if vendor_missed
                else f"Flagged potential issue in {tmpl['tag'].replace('_', ' ')}."
            )
        else:
            vendor_overflagged = rng.random() < 0.09
            vendor_verdict = "FAIL" if vendor_overflagged else "PASS"
            vendor_note = (
                "Marked fail due to cautious interpretation of tone rubric."
                if vendor_overflagged
                else "Verified disclosure, ID check, and resolution steps."
            )

        turns = [Turn(speaker=sp, text=txt, silence_seconds=sil) for sp, txt, sil in tmpl["turns"]]
        reviewer = rng.choice(["Vendor-QA-Alpha", "Vendor-QA-Beta", "Vendor-QA-Gamma"])
        records.append(
            TranscriptRecord(
                conversation_id=f"CONV-{20261200 + idx + 1}",
                date_str=conv_date,
                channel=tmpl["channel"],
                language=tmpl["language"],
                bot_version=bot_version,
                scenario_tag=tmpl["tag"],
                turns=turns,
                account_status_updated=bool(tmpl["account_updated"]),
                vendor_qa_verdict=vendor_verdict,
                vendor_qa_note=vendor_note,
                vendor_qa_reviewer=reviewer,
            )
        )

    return records
