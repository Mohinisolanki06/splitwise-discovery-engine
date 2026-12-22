"""Populate evaluation/claim_verification.csv with exact AI claim, root cause, evidence quote & full source excerpt.

Safety rule: Preserves any existing human `support_label` and `reviewer_note` values;
NEVER auto-fills fake human approvals. Unreviewed rows remain blank so evaluate.py
honestly reports 'Not evaluated' until a human completes them.
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
V2_CSV = ROOT / "data" / "validated" / "groq_extracted_v2.csv"
CLAIM_CSV = ROOT / "evaluation" / "claim_verification.csv"

COLS = [
    "feedback_id",
    "prompt_version",
    "model",
    "theme",
    "country",
    "severity",
    "ai_claim",
    "root_cause_status",
    "evidence_quote",
    "quote_exact_match",
    "source_excerpt",
    "support_label",
    "reviewer_note",
]


def main() -> None:
    clean = {
        r["feedback_id"]: r
        for r in csv.DictReader(CLEAN_CSV.open("r", encoding="utf-8", newline=""))
    }
    v2_rows = list(csv.DictReader(V2_CSV.open("r", encoding="utf-8", newline="")))

    existing = {}
    if CLAIM_CSV.exists():
        for r in csv.DictReader(CLAIM_CSV.open("r", encoding="utf-8", newline="")):
            if r.get("feedback_id"):
                existing[r["feedback_id"]] = {
                    "support_label": r.get("support_label", "").strip(),
                    "reviewer_note": r.get("reviewer_note", "").strip(),
                }

    out_rows = []
    for g in v2_rows:
        fid = g["feedback_id"]
        src = clean.get(fid, {})
        full_src = f"{src.get('title', '')} {src.get('review_text_clean', '')}".strip()
        prob = g.get("problem_statement", "").strip()
        rc_val = g.get("root_cause_value", "").strip()
        rc_st = g.get("root_cause_status", "").strip()
        ai_claim = f"Problem: {prob or '(none)'} | Root cause: {rc_val or '(none)'} [{rc_st}] | Severity: {g.get('severity', 'unknown')}"
        prev = existing.get(fid, {"support_label": "", "reviewer_note": ""})
        out_rows.append({
            "feedback_id": fid,
            "prompt_version": g.get("prompt_version", "v2.0"),
            "model": g.get("model", "openai/gpt-oss-120b"),
            "theme": g.get("theme", ""),
            "country": g.get("country", ""),
            "severity": g.get("severity", ""),
            "ai_claim": ai_claim,
            "root_cause_status": rc_st,
            "evidence_quote": g.get("evidence_quote", ""),
            "quote_exact_match": g.get("quote_exact_match", ""),
            "source_excerpt": full_src[:450],
            "support_label": prev["support_label"],
            "reviewer_note": prev["reviewer_note"],
        })

    with CLAIM_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out_rows)

    reviewed_n = sum(1 for r in out_rows if r["support_label"])
    print(f"Updated {CLAIM_CSV}: {len(out_rows)} rows populated with quote + source excerpt ({reviewed_n} human-reviewed, {len(out_rows) - reviewed_n} pending).")


if __name__ == "__main__":
    main()
