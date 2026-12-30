from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types
from google.genai.errors import APIError

from policy_rules import AMLCase, PolicyHold

OUTPUTS_DIR = Path("outputs")
ARCHIVE_DIR = OUTPUTS_DIR / "archive"
AUDIT_LOG_PATH = OUTPUTS_DIR / "audit_log.json"


def rotate_audit_log_if_needed(today_utc: str | None = None) -> None:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    if not AUDIT_LOG_PATH.exists():
        return
    current_day = today_utc or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    try:
        records = json.loads(AUDIT_LOG_PATH.read_text(encoding="utf-8-sig"))
    except Exception:
        return
    if not records:
        return
    first_day = str(records[0].get("logged_utc", ""))[:10]
    if first_day and first_day != current_day:
        archive_path = ARCHIVE_DIR / f"audit_log_{first_day}.json"
        AUDIT_LOG_PATH.replace(archive_path)


def load_audit_records() -> list[dict[str, Any]]:
    if not AUDIT_LOG_PATH.exists():
        return []
    return json.loads(AUDIT_LOG_PATH.read_text(encoding="utf-8-sig"))


def call_gemini_with_backoff(
    client: genai.Client,
    model: str,
    prompt: str,
    max_attempts: int = 4,
) -> str:
    delays = [1, 2, 4]
    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.1),
            )
            return (response.text or "").strip()
        except APIError as exc:
            status = getattr(exc, "code", None)
            if status == 503 and attempt < max_attempts - 1:
                time.sleep(delays[attempt])
                continue
            raise
    return ""


def triage_case(case: AMLCase, hold: PolicyHold) -> dict[str, Any]:
    rotate_audit_log_if_needed()
    existing = load_audit_records()
    existing_by_id = {r["case_id"]: r for r in existing if "case_id" in r}
    if case.case_id in existing_by_id:
        return existing_by_id[case.case_id]

    api_key = os.getenv("GEMINI_API_KEY")
    memo = "Deterministic hold memo; GEMINI_API_KEY not set for narrative synthesis."
    if api_key:
        client = genai.Client(api_key=api_key)
        prompt = (
            "Write a concise 2-sentence compliance review memo for a human analyst. "
            "Do NOT recommend auto-approval or auto-filing.\n"
            f"Case: {case.model_dump_json()}\n"
            f"PolicyHold: {hold.model_dump_json()}"
        )
        memo = call_gemini_with_backoff(client, "gemini-2.5-flash", prompt) or memo

    record = {
        "logged_utc": datetime.now(timezone.utc).isoformat(),
        "case_id": case.case_id,
        "customer_name": case.customer_name,
        "alert_reason": case.alert_reason,
        "exposure_usd": case.exposure_usd,
        "missing_docs": case.missing_docs,
        "risk_tier": hold.risk_tier,
        "disposition": hold.disposition,
        "hold_gate_required": True,
        "rationale": hold.rationale,
        "analyst_memo_draft": memo,
    }

    existing.append(record)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_LOG_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return record
