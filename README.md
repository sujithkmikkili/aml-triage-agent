# aml-triage-agent

Human-in-the-Loop (HITL) AML/KYC exception-triage prototype built with Python, Pydantic v2, pandas, openpyxl, and Gemini narrative synthesis.

## Guardrails
- Mandatory hold gates: hold_gate_required is always enforced; no auto-approval or auto-filing.
- Idempotency: Deduplicates records in outputs/audit_log.json by case_id.
- Resilience: 503 exponential backoff (1s, 2s, 4s) on Gemini calls.
- Audit rotation: Rotates prior-day UTC logs into outputs/archive/audit_log_YYYY-MM-DD.json.
- Draft-only escalations: RFI/SAR memos are written to outputs/drafts/ for manual compliance sign-off.

## Runbook
python aml_agent.py
python draft_memos.py
