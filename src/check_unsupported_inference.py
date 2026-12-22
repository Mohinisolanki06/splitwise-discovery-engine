"""Deterministic heuristic checker for unsupported-inference risk in LLM extractions.

Purpose:
- Surfaces candidate unsupported inferences automatically from structured extraction fields
  vs. the original full source text (question-as-high-severity-problem, hedged root cause
  labelled 'directly_stated', non-verbatim quote, unsupported geography attribution).
- NEVER marks a record '0% unsupported' or replaces human claim-support verification.
  Human / verified claim verdicts live strictly in `evaluation/claim_verification.csv`.
  When no claim review exists, `taxonomy.compute_unsupported_inference_metrics()` returns
  `status='Not evaluated'` (rate=None, NEVER 0.0).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from taxonomy import check_quote_fidelity, classify_geography_strict

HEDGE_RE = re.compile(
    r"\b(?:i\s+think|might\s+be|maybe|possibly|not\s+sure|seems?\s+like|probably|perhaps|wonder\s+if)\b",
    re.IGNORECASE,
)
BARE_QUESTION_RE = re.compile(
    r"\b(?:why\s+no|is\s+there|can\s+you|could\s+you|any\s+option|when\s+will)\b",
    re.IGNORECASE,
)
NEG_PROBLEM_RE = re.compile(
    r"\b(?:bug|broken|crash|wrong|worst|terrible|useless|waste|scam|error|fail|cannot|can'?t|doesn'?t\s+work|stopped|missing)\b",
    re.IGNORECASE,
)


def inspect_extraction_record(record: dict, source_text: str) -> list[dict]:
    """Return concrete risk flags found by checking an extraction against full source text."""
    flags: list[dict] = []
    src = (source_text or "").strip()
    if not src:
        flags.append({
            "rule": "missing_source_text",
            "severity": "high",
            "detail": "Cannot verify any claim without original source text.",
        })
        return flags

    quote = (record.get("evidence_quote") or "").strip()
    if quote and not check_quote_fidelity(quote, src):
        if "..." in src or "…" in src:
            flags.append({
                "rule": "quote_check_ellipsis_in_source",
                "severity": "low",
                "detail": "Original source itself contains literal ellipses; verify manually that quote was not stitched.",
            })
        else:
            flags.append({
                "rule": "non_exact_evidence_quote",
                "severity": "high",
                "detail": "Extracted evidence_quote is not a single continuous verbatim substring of the source.",
            })

    # Rule 1a: Bare short feature question inflated into high/medium-severity problem
    word_count = len(src.split())
    problem_present = str(record.get("problem_present", "")).lower() == "true"
    severity = str(record.get("severity", "")).lower()
    feedback_type = str(record.get("feedback_type", "")).lower()
    if problem_present and severity in {"high", "medium"} and word_count <= 18:
        if BARE_QUESTION_RE.search(src) and not NEG_PROBLEM_RE.search(src):
            flags.append({
                "rule": "bare_question_inflated_to_problem",
                "severity": "high",
                "detail": (
                    f"Short bare question ({word_count} words) without explicit failure language "
                    f"was labelled problem_present=true, severity={severity}."
                ),
            })

    # Rule 1b: Feature request inflated to high-severity problem without explicit failure wording
    if feedback_type == "feature_request" and problem_present and severity == "high" and not NEG_PROBLEM_RE.search(src):
        flags.append({
            "rule": "feature_request_inflated_to_high_severity",
            "severity": "high",
            "detail": "Classified as feature_request yet marked problem_present=true & severity=high without failure language.",
        })

    # Rule 2: Hedged language in source labelled as 'directly_stated' root cause
    rc_status = str(record.get("root_cause_status", "")).lower()
    if rc_status == "directly_stated" and HEDGE_RE.search(src):
        m = HEDGE_RE.search(src)
        flags.append({
            "rule": "hedged_source_labelled_directly_stated",
            "severity": "medium",
            "detail": f"Source hedges ('{m.group(0)}') but root_cause_status was marked 'directly_stated'.",
        })

    # Rule 3: Geography claim not backed by strict v2.0 text evidence
    pred_geo = str(record.get("country", "Unknown"))
    strict_geo, strict_ev = classify_geography_strict(src)
    if pred_geo in {"India", "Global/other"} and pred_geo != strict_geo:
        flags.append({
            "rule": "unsupported_geography_claim",
            "severity": "high",
            "detail": f"Predicted country='{pred_geo}' lacks strict text evidence (strict check='{strict_geo}', {strict_ev}).",
        })

    return flags


def run_check(extracted_csv: Path, cleaned_csv: Path) -> dict:
    with cleaned_csv.open("r", encoding="utf-8", newline="") as f:
        src_map = {
            r["feedback_id"]: f"{r.get('title', '')} {r.get('review_text_clean', '')}".strip()
            for r in csv.DictReader(f)
        }
    with extracted_csv.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        return {
            "status": "Not evaluated",
            "total_checked": 0,
            "flagged_records": 0,
            "flagged_rate": None,
            "findings": [],
        }

    findings = []
    for row in rows:
        fid = row.get("feedback_id", "")
        src = src_map.get(fid, "")
        flags = inspect_extraction_record(row, src)
        if flags:
            findings.append({
                "feedback_id": fid,
                "flags": flags,
            })

    return {
        "status": "Heuristic screen completed (does not replace human claim review)",
        "total_checked": len(rows),
        "flagged_records": len(findings),
        "flagged_rate": round(len(findings) / len(rows), 4),
        "findings": findings,
    }


def main() -> None:
    ext_csv = ROOT / "data" / "validated" / "groq_extracted_v2.csv"
    cl_csv = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
    out_json = ROOT / "evaluation" / "unsupported_inference_screen.json"

    report = run_check(ext_csv, cl_csv)
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"UNSUPPORTED-INFERENCE SCREEN: {report['status']} | "
        f"checked={report['total_checked']} | flagged={report['flagged_records']} "
        f"({(report['flagged_rate'] or 0)*100:.1f}%)"
    )
    for item in report["findings"]:
        rules = ", ".join(f"{fl['rule']} [{fl['severity']}]" for fl in item["flags"])
        print(f"  - {item['feedback_id']}: {rules}")


if __name__ == "__main__":
    main()
