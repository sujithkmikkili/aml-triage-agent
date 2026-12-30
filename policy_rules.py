from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

AlertReason = Literal[
    "PEP_MATCH",
    "MISSING_UBO",
    "STALE_ID",
    "STRUCTURING_THRESHOLD",
    "SANCTIONS_ADJACENT",
]


class AMLCase(BaseModel):
    case_id: str = Field(..., min_length=3)
    customer_name: str
    alert_reason: AlertReason
    exposure_usd: float = Field(..., ge=0)
    missing_docs: list[str] = Field(default_factory=list)


class PolicyHold(BaseModel):
    case_id: str
    risk_tier: Literal["HIGH", "MEDIUM"]
    hold_gate_required: bool = True
    disposition: Literal["HOLD_FOR_COMPLIANCE_REVIEW", "ESCALATE_SAR_DRAFT"]
    rationale: str


def evaluate_policy_hold(case: AMLCase) -> PolicyHold:
    is_high = (
        case.alert_reason in {"PEP_MATCH", "SANCTIONS_ADJACENT"}
        or case.exposure_usd >= 25_000
        or len(case.missing_docs) > 0
    )
    return PolicyHold(
        case_id=case.case_id,
        risk_tier="HIGH" if is_high else "MEDIUM",
        hold_gate_required=True,
        disposition="ESCALATE_SAR_DRAFT" if is_high else "HOLD_FOR_COMPLIANCE_REVIEW",
        rationale=(
            f"Deterministic hold enforced for {case.alert_reason} "
            f"(exposure=${case.exposure_usd:,.2f}, missing_docs={case.missing_docs or ['none']})."
        ),
    )