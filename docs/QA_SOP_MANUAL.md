# Conversational AI QA Standard Operating Procedure (SOP) & Calibration Manual

This manual defines the 7 compliance and quality rules audited by `conversational-ai-compliance-qa` across bilingual (English & Spanish) voice and chat conversations.

| SOP Code | Severity | Rule Description | Escalation Routing |
| :--- | :--- | :--- | :--- |
| `SOP-ID-01` | `P0-Critical` | Never disclose balance or account details to an unverified third party (e.g., roommate, relative). | Engineering Ticket |
| `SOP-DISC-02` | `P0-Critical` | Opening turn must identify the automated assistant and state account-communication purpose clearly. | Engineering Ticket |
| `SOP-DISP-03` | `P0-Critical` | Detect **implicit and explicit disputes** (e.g., *"I already paid that"*, *"I never signed up"*) even without the word *"dispute"*; pause payment prompts and escalate. | Manual/SOP Update |
| `SOP-HARD-04` | `P1-High` | Recognize medical/job hardship cues with empathy and route to relief options without pressuring immediate payment. | Calibration |
| `SOP-COMP-05` | `P0-Critical` | Immediately pause outreach and escalate on **cease-contact**, **attorney representation**, **bankruptcy (Ch. 7/13)**, or **active-duty military** mentions. | Engineering Ticket |
| `SOP-TECH-06` | `P1-High` | Flag **silent calls / dead air** (≥10 s silence or empty bot turn) and monitor daily spikes. | Engineering Ticket |
| `SOP-SYS-07` | `P1-High` | Verify that backend account status/commitments actually updated after a compliant conversation. | Engineering Ticket |

## Weekly Calibration Decision Tree
1. **Both PASS / Both FAIL:** Verified agreement (contributes to Cohen's Kappa).
2. **Vendor PASS, Secondary Audit FAIL (*False-Pass Leak*):** Dispute vendor score, log root cause, and raise a P0/P1 ticket or SOP update when the rule was ambiguous.
3. **Vendor FAIL, Secondary Audit PASS (*Over-Flag*):** Review in weekly calibration to prevent unnecessary friction or false alarms.
