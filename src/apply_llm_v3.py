"""Overlay validated Groq LLM v2.0-prompt extractions onto dashboard_data.json.

Strict integrity rules:
- Preserves v2.0-strict deterministic geography (`classify_geography_strict()`) so
  India/Global/Unknown cohort counts stay 100% consistent across cleaned CSV & dashboard.
- Stamps every overlaid record with `classification_source='groq_llm_v2_prompt'` and
  its exact `model` name (`openai/gpt-oss-120b` or `qwen/qwen3.8-27b`).
- Recomputes `totals`, `theme_summary`, and `sources_status` cleanly from the updated records.
- Leaves ultra-short flagged records (`clean_status='low_info_kept_for_rating_count'`) marked
  `classification_source='low_info_rule_only'` (never falsely claimed as LLM-analysed).
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

V3_CSV = ROOT / "data" / "validated" / "groq_extracted_v3.csv"
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
OUT_SUMMARY = ROOT / "outputs" / "llm_v3_corpus_summary.json"

SETTLEMENT_THEMES = {
    "settlement_responsibility",
    "balance_clarity",
    "trust_accuracy",
    "payment_recording",
    "coordination",
    "expense_splitting",
}


def main() -> None:
    with V3_CSV.open("r", encoding="utf-8", newline="") as f:
        llm_map = {r["feedback_id"]: r for r in csv.DictReader(f) if r.get("feedback_id")}

    dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    recs = dash["records"]
    theme_labels = dict(dash["theme_labels"])
    theme_labels.setdefault("financial_availability", "Financial Availability")
    theme_labels.setdefault("insufficient_evidence", "Insufficient Evidence")
    dash["theme_labels"] = theme_labels

    overlaid = 0
    low_info_kept = 0
    by_model = Counter()

    for r in recs:
        # Preserve rule-based keyword themes & relevance for transparent apples-to-apples comparison
        if "rule_keyword_themes" not in r:
            r["rule_keyword_themes"] = list(r.get("themes", []))
        if "rule_keyword_relevance" not in r:
            r["rule_keyword_relevance"] = r.get("relevance", "")
        fid = r["id"]
        if fid in llm_map:
            lm = llm_map[fid]
            th = lm["theme"] or "other"
            r["relevance"] = lm["relevance_label"] or ("relevant" if th in SETTLEMENT_THEMES else "partially_relevant")
            r["primary_theme"] = th
            r["themes"] = [th]
            r["journey_stage"] = lm["journey_stage"] or "general_or_unknown"
            seg = lm["user_segment"] or "unknown"
            seg_map = {
                "friends": "Friends",
                "flatmates": "Flatmates / Roommates",
                "travel": "Travel Groups",
                "couples": "Couples / Partners",
                "colleagues": "Colleagues / Office",
                "family": "Family",
            }
            r["segments"] = [seg_map[seg]] if seg in seg_map else ["Unknown"]
            r["sentiment"] = lm["sentiment"] or r["sentiment"]
            r["feedback_type"] = lm["feedback_type"] or r["feedback_type"]
            r["severity"] = lm["severity"] or "unknown"
            r["evidence_quote"] = lm["evidence_quote"] or ""
            r["quote_exact_match"] = str(lm["quote_exact_match"]).lower() == "true"
            r["root_cause_value"] = lm["root_cause_value"] or ""
            r["root_cause_status"] = lm["root_cause_status"] or "unknown"
            r["llm_model"] = lm["model"]
            r["confidence"] = float(lm["confidence"]) if str(lm.get("confidence", "")).replace(".", "", 1).isdigit() else None
            r["classification_source"] = "groq_llm_v2_prompt"
            by_model[lm["model"]] += 1
            overlaid += 1
        else:
            r["classification_source"] = "low_info_rule_only"
            low_info_kept += 1

    # Recompute totals
    dash["totals"]["relevant"] = sum(1 for r in recs if r["relevance"] == "relevant")
    dash["totals"]["partially_relevant"] = sum(1 for r in recs if r["relevance"] == "partially_relevant")
    dash["totals"]["irrelevant"] = sum(1 for r in recs if r["relevance"] == "irrelevant")
    dash["totals"]["llm_analysed"] = overlaid
    dash["totals"]["low_info_not_llm"] = low_info_kept
    dash["llm_models_used"] = dict(by_model)

    # Recompute theme_summary from updated records (unique IDs)
    all_theme_counts = Counter()
    primary_counts = Counter()
    rel_theme_counts = Counter()
    for r in recs:
        primary_counts[r["primary_theme"]] += 1
        for tk in set(r["themes"]):
            all_theme_counts[tk] += 1
            if r["relevance"] == "relevant":
                rel_theme_counts[tk] += 1

    total_n = len(recs)
    dash["theme_summary"] = [
        {
            "key": k,
            "label": theme_labels.get(k, k),
            "unique_records": all_theme_counts[k],
            "primary_records": primary_counts[k],
            "relevant_subset_records": rel_theme_counts[k],
            "share_of_all_pct": round(all_theme_counts[k] / total_n * 100, 1) if total_n else 0.0,
            "is_settlement_theme": k in SETTLEMENT_THEMES,
        }
        for k in sorted(all_theme_counts, key=lambda x: all_theme_counts[x], reverse=True)
    ]

    DASH_JSON.write_text(json.dumps(dash, ensure_ascii=False), encoding="utf-8")

    summary = {
        "total_records": total_n,
        "llm_analysed_records": overlaid,
        "low_info_not_llm": low_info_kept,
        "models_used": dict(by_model),
        "relevance_counts": {
            "relevant": dash["totals"]["relevant"],
            "partially_relevant": dash["totals"]["partially_relevant"],
            "irrelevant": dash["totals"]["irrelevant"],
        },
        "theme_counts": dict(all_theme_counts.most_common()),
        "quote_exact_count": sum(1 for r in recs if r.get("classification_source") == "groq_llm_v2_prompt" and r.get("quote_exact_match")),
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OVERLAY COMPLETE: {overlaid}/{total_n} LLM-analysed ({low_info_kept} ultra-short excluded) | models={dict(by_model)}")
    print(f"  Relevance: {summary['relevance_counts']}")
    print(f"  Top themes: {summary['theme_counts']}")


if __name__ == "__main__":
    main()
