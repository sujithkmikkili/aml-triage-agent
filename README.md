# aml-triage-agent

![CI](https://github.com/sujithkmikkili/aml-triage-agent/actions/workflows/ci.yml/badge.svg)

Human-in-the-Loop (HITL) AML/KYC exception-triage prototype built with **Python**, **Pydantic v2**, **pandas**, **openpyxl**, and **Gemini** (`google-genai`) narrative synthesis.

AI is restricted to evidence-based narrative drafting. All policy decisions, risk tiers, and escalation gates are enforced deterministically, and no automated regulatory filings or outbound communications occur.

## Architecture & Pipeline
1. **`policy_rules.py`**: Validates cases with Pydantic v2 (`AMLCase`) and applies deterministic hold-gate logic (`evaluate_policy_hold`) to set risk tiers and dispositions.
2. **`agent_loop.py`**: Synthesizes concise analyst review memos using Gemini with `503` exponential backoff (`1s`, `2s`, `4s`), enforces idempotent `case_id` deduplication, and rotates prior-day UTC logs into `outputs/archive/`.
3. **`aml_agent.py`**: Orchestrates the batch run and exports the Excel triage queue (`Hold_Queue`, `Missing_KYC_Docs`, `Typology_Summary`) plus `outputs/audit_log.json`.
4. **`draft_memos.py`**: Reads `outputs/audit_log.json` and stages draft-only `SAR_DRAFT` / `RFI_DRAFT` memos in `outputs/drafts/` for manual compliance sign-off.

## Guardrails
- **Mandatory hold gates:** `hold_gate_required` is enforced on every case; no auto-approval or auto-filing.
- **Idempotency:** Deduplicates records in `outputs/audit_log.json` by `case_id`.
- **Resilience:** Exponential backoff (`1s`, `2s`, `4s`) for transient Gemini `503` errors.
- **Audit rotation:** Archives prior-day UTC logs to `outputs/archive/audit_log_YYYY-MM-DD.json`.
- **Draft-only escalations:** RFI/SAR memos are written strictly as local `.txt` drafts requiring manual MLRO/Compliance review.

## Runbook
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the triage pipeline
python aml_agent.py

# 3. Generate draft-only RFI/SAR memos
python draft_memos.py
```

## Outputs
- `outputs/aml_triage_queue.xlsx` — Multi-tab Excel queue (`Hold_Queue`, `Missing_KYC_Docs`, `Typology_Summary`)
- `outputs/audit_log.json` — Structured, idempotent audit trail
- `outputs/archive/` — Rotated daily UTC audit logs
- `outputs/drafts/` — Draft-only `SAR_DRAFT_*.txt` and `RFI_DRAFT_*.txt` memos

## CI Validation
GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request to `main` to verify Python syntax and execute a deterministic policy smoke test.