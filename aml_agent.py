from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from agent_loop import triage_case
from policy_rules import AMLCase, evaluate_policy_hold


def main() -> None:
    load_dotenv()
    input_path = Path("data/sample_cases.json")
    raw_cases = json.loads(input_path.read_text(encoding="utf-8-sig"))

    results = []
    for item in raw_cases:
        case = AMLCase.model_validate(item)
        hold = evaluate_policy_hold(case)
        record = triage_case(case, hold)
        results.append(record)

    df = pd.DataFrame(results)
    out_xlsx = Path("outputs/aml_triage_queue.xlsx")
    with pd.ExcelWriter(out_xlsx, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Hold_Queue", index=False)
        missing_df = df[df["missing_docs"].map(len) > 0]
        missing_df.to_excel(writer, sheet_name="Missing_KYC_Docs", index=False)
        summary_df = (
            df.groupby(["alert_reason", "risk_tier", "disposition"], as_index=False)
            .agg(cases=("case_id", "count"), total_exposure_usd=("exposure_usd", "sum"))
        )
        summary_df.to_excel(writer, sheet_name="Typology_Summary", index=False)

    print(f"Triaged {len(results)} cases -> {out_xlsx} & outputs/audit_log.json")


if __name__ == "__main__":
    main()
