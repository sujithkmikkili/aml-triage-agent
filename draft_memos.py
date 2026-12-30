from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUDIT_LOG_PATH = Path("outputs/audit_log.json")
DRAFTS_DIR = Path("outputs/drafts")


def build_draft_memo(record: dict[str, Any]) -> str:
    case_id = record["case_id"]
    customer = record["customer_name"]
    reason = record["alert_reason"]
    exposure = float(record.get("exposure_usd", 0.0))
    missing_docs = record.get("missing_docs") or []
    disposition = record.get("disposition", "HOLD_FOR_COMPLIANCE_REVIEW")
    draft_type = "SAR_DRAFT" if disposition == "ESCALATE_SAR_DRAFT" else "RFI_DRAFT"

    lines = [
        f"STATUS: DRAFT ONLY - REQUIRES MANUAL COMPLIANCE SIGN-OFF (NO AUTO-FILING / NO AUTO-SEND)",
        f"DRAFT_TYPE: {draft_type}",
        f"GENERATED_UTC: {datetime.now(timezone.utc).isoformat()}",
        f"CASE_ID: {case_id}",
        f"CUSTOMER: {customer}",
        f"ALERT_REASON: {reason}",
        f"EXPOSURE_USD: {exposure:,.2f}",
        f"RISK_TIER: {record.get('risk_tier', 'HIGH')}",
        f"HOLD_GATE_REQUIRED: {record.get('hold_gate_required', True)}",
        f"MISSING_DOCS: {', '.join(missing_docs) if missing_docs else 'None'}",
        "",
        "POLICY RATIONALE:",
        record.get("rationale", ""),
        "",
        "ANALYST TRIAGE MEMO (DRAFT):",
        record.get("analyst_memo_draft", ""),
        "",
        "NEXT HUMAN ACTION:",
        "1. Verify source alerts, UBO/KYC records, and transaction history in core systems.",
        "2. Confirm RFI outreach or SAR escalation scope with MLRO/Compliance Officer.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    if not AUDIT_LOG_PATH.exists():
        raise FileNotFoundError("outputs/audit_log.json not found. Run python aml_agent.py first.")

    records = json.loads(AUDIT_LOG_PATH.read_text(encoding="utf-8-sig"))
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)

    written = 0
    for rec in records:
        disposition = rec.get("disposition")
        missing_docs = rec.get("missing_docs") or []
        if disposition == "ESCALATE_SAR_DRAFT" or len(missing_docs) > 0:
            prefix = "SAR_DRAFT" if disposition == "ESCALATE_SAR_DRAFT" else "RFI_DRAFT"
            out_path = DRAFTS_DIR / f"{prefix}_{rec['case_id']}.txt"
            content = build_draft_memo(rec)
            out_path.write_text(content, encoding="utf-8")
            written += 1

    print(f"Wrote {written} draft-only memo(s) -> {DRAFTS_DIR}")


if __name__ == "__main__":
    main()