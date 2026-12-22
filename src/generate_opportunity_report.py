"""Module 7: Generate clean, de-duplicated, evidence-separated Opportunity Comparison Report.

Separates THREE distinct evidence pools with explicit denominators beside every percentage:
1. Cleaned corpus keyword hits (unique feedback IDs out of n=982; paywall records excluded from coordination!)
2. Groq v2.0 AI-classified golden set hits (out of n=20)
3. Human-verified curated full-text reads (out of n=30)

Recalculates frequency score (F) programmatically from cleaned unique hit rates so rankings
genuinely update after cleaning — NEVER manually hardcoded.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
CURATED_JSON = ROOT / "data" / "validated" / "curated_ai_extraction.json"
GROQ_V2_CSV = ROOT / "data" / "validated" / "groq_extracted_v2.csv"
OUT_CSV = ROOT / "outputs" / "opportunity_report.csv"
OUT_JSON = ROOT / "outputs" / "opportunity_report.json"

WEIGHTS = {"F": 0.20, "S": 0.20, "M": 0.25, "C": 0.20, "E": 0.15}

OPPORTUNITY_SPECS = [
    {
        "id": "OPP1",
        "name": "Trust in balance accuracy & reconciliation",
        "theme_key": "trust_accuracy",
        "metric_relevance_label": "High (direct blocker before paying)",
        "controllability_label": "High — explainable audit trail & math breakdown",
        "constraint_status": "Compliant",
        "S": 5, "M": 5, "C": 5, "E": 4,
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "Users pause or distrust balances when manual math differs (AS0082), totals shift unexpectedly (GP0064), or open editing creates duplicates (AS0342).",
    },
    {
        "id": "OPP2",
        "name": "Balance clarity & 'your share' label confusion",
        "theme_key": "balance_clarity",
        "metric_relevance_label": "High (stalls agreement on final number)",
        "controllability_label": "High — clear UI labels & reconciliation summaries",
        "constraint_status": "Compliant",
        "S": 4, "M": 4, "C": 5, "E": 4,
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "Users confuse 'your share' with amount owed (AS0246), want raw spend per member (AS0265, AS0350), and feel Splitwise forces manual tallying (GP0222).",
    },
    {
        "id": "OPP3",
        "name": "Settlement responsibility confusion (H6 / Simplify Debts)",
        "theme_key": "settlement_responsibility",
        "metric_relevance_label": "Potentially high (must verify delay link)",
        "controllability_label": "High — transparent explanation layer, no payments",
        "constraint_status": "Compliant",
        "S": 4, "M": 4, "C": 5, "E": 3,
        "validation_status": "Insufficient evidence — test H6 in Part 3 interviews",
        "rationale": "Qualitatively clear (GP0208, AS0242, GP0273) alongside positive Simplify Debts praise (AS0308, AS0349). Fewer hits than trust/clarity — test honestly in interviews.",
    },
    {
        "id": "OPP4",
        "name": "Payment recording gaps (external / partial / bundled)",
        "theme_key": "payment_recording",
        "metric_relevance_label": "High (paid in real life, open in app)",
        "controllability_label": "High — pure recording UX, zero money movement",
        "constraint_status": "Compliant",
        "S": 4, "M": 4, "C": 4, "E": 4,
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "External UPI/Venmo/cash settlements stay open when Record a payment is hard to find (GP0224) or partial/bundled paybacks lack a clean flow (GP0005, GP0265, HN0061).",
    },
    {
        "id": "OPP5",
        "name": "Coordination & social awkwardness (non-automated)",
        "theme_key": "coordination",
        "metric_relevance_label": "Potentially high (paywall records excluded)",
        "controllability_label": "Medium — user-initiated summaries only (NO auto-reminders)",
        "constraint_status": "Compliant (no auto-nudges)",
        "S": 4, "M": 4, "C": 3, "E": 3,
        "validation_status": "Cleaned of paywall noise; validate in Part 3",
        "rationale": "After excluding paywall countdowns, caps, and expiry/refund reminders, remaining hits capture genuine social follow-up friction (e.g., AS0457, AS0088). Automated debtor nudges remain prohibited.",
    },
    {
        "id": "OPP6",
        "name": "Expense splitting fairness & entry complexity",
        "theme_key": "expense_splitting",
        "metric_relevance_label": "Medium (upstream entry friction)",
        "controllability_label": "High — AI messy-note to fair-split parsing",
        "constraint_status": "Compliant",
        "S": 3, "M": 3, "C": 4, "E": 3,
        "validation_status": "To be validated in Part 3",
        "rationale": "Unequal consumption creates silent subsidizing (HN0113); users already try ChatGPT for messy notes (AS0326) and ask for simpler splits (GP0067, AS0309).",
    },
    {
        "id": "OPP7",
        "name": "Native UPI / in-app payment integration",
        "theme_key": "payment_friction",
        "metric_relevance_label": "Unproven (request ≠ causal delay)",
        "controllability_label": "Low — OUT OF SCOPE under project constraints",
        "constraint_status": "Restricted / Out of Scope",
        "S": 3, "M": 3, "C": 1, "E": 2,
        "validation_status": "Out of scope per assignment rules",
        "rationale": "Project constraints prohibit changing how payments or UPI work. Kept solely for objective, constraint-aware comparison.",
    },
]


def freq_score_from_clean_hits(hits: int) -> int:
    """Transparent deterministic mapping from cleaned unique keyword hits (n=982) to 1-5 scale."""
    if hits >= 50:
        return 4
    if hits >= 20:
        return 3
    if hits >= 10:
        return 2
    return 1


def main() -> None:
    dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    groq_v2 = list(csv.DictReader(GROQ_V2_CSV.open("r", encoding="utf-8", newline=""))) if GROQ_V2_CSV.exists() else []

    records = dash["records"]
    total_n = len(records)
    paywall_ids = {r["id"] for r in records if "paywall_limits" in r["themes"]}

    rows = []
    for spec in OPPORTUNITY_SPECS:
        tk = spec["theme_key"]
        # Unique IDs matching theme; for coordination, DOUBLE-GUARANTEE zero paywall overlap.
        matched_ids = sorted({
            r["id"]
            for r in records
            if tk in r["themes"] and not (tk == "coordination" and r["id"] in paywall_ids)
        })
        corpus_hits = len(matched_ids)
        corpus_pct = round(corpus_hits / total_n * 100, 1) if total_n else 0.0

        # Groq v2.0 AI-classified hits (n=20)
        ai_matches = [g for g in groq_v2 if g.get("theme") == tk]
        ai_n = len(groq_v2)
        ai_pct = round(len(ai_matches) / ai_n * 100, 1) if ai_n else 0.0

        # Human-verified curated full-text reads (n=30)
        c_matches = [c for c in curated if c["theme"] == tk]
        c_n = len(curated)
        c_pct = round(len(c_matches) / c_n * 100, 1) if c_n else 0.0
        sev_counts = Counter(c["severity"] for c in c_matches)
        india_hits = sum(1 for c in c_matches if c["country"] == "India")
        supporting_ids = [c["feedback_id"] for c in c_matches]

        # Recompute Frequency score F directly from cleaned unique keyword hits (never manual!)
        f_score = freq_score_from_clean_hits(corpus_hits)
        scores = {"F": f_score, "S": spec["S"], "M": spec["M"], "C": spec["C"], "E": spec["E"]}
        weighted = round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 2)

        rows.append({
            "opportunity_id": spec["id"],
            "potential_opportunity": spec["name"],
            "theme_key": tk,
            "keyword_clean_unique_ids": corpus_hits,
            "keyword_denominator": total_n,
            "keyword_pct": corpus_pct,
            "groq_v2_ai_hits": len(ai_matches),
            "groq_v2_denominator": ai_n,
            "groq_v2_pct": ai_pct,
            "human_verified_hits": len(c_matches),
            "human_verified_denominator": c_n,
            "human_verified_pct": c_pct,
            "human_india_count": india_hits,
            "severity_high": sev_counts.get("high", 0),
            "severity_medium": sev_counts.get("medium", 0),
            "severity_low": sev_counts.get("low", 0),
            "metric_relevance": spec["metric_relevance_label"],
            "controllability": spec["controllability_label"],
            "constraint_status": spec["constraint_status"],
            "F": scores["F"], "S": scores["S"], "M": scores["M"], "C": scores["C"], "E": scores["E"],
            "weighted_score_out_of_5": weighted,
            "validation_status": spec["validation_status"],
            "supporting_ids": ", ".join(supporting_ids),
            "sample_keyword_ids": ", ".join(matched_ids[:10]),
            "rationale": spec["rationale"],
        })

    rows.sort(key=lambda r: (r["weighted_score_out_of_5"], r["human_verified_hits"]), reverse=True)

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    payload = {
        "weights": WEIGHTS,
        "cleaning_note": (
            "Generic timer/billing/expiry words removed from coordination regex; "
            "all records tagged paywall_limits are strictly excluded from coordination counts."
        ),
        "frequency_scoring_rule": "Hits>=50: F=4 | 20-49: F=3 | 10-19: F=2 | <10: F=1 (unique IDs out of n=982)",
        "denominator_corpus": total_n,
        "denominator_groq_v2": len(groq_v2),
        "denominator_curated": len(curated),
        "paywall_unique_ids_total": len(paywall_ids),
        "opportunities": rows,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"=== CLEANED OPPORTUNITY RANKING (corpus n={total_n}, paywall_ids={len(paywall_ids)}, groq_v2 n={len(groq_v2)}, curated n={len(curated)}) ===")
    for i, r in enumerate(rows, 1):
        print(
            f"{i}. [{r['weighted_score_out_of_5']:.2f}/5] {r['potential_opportunity']} | "
            f"kw={r['keyword_clean_unique_ids']}/{r['keyword_denominator']} ({r['keyword_pct']}%) | "
            f"ai={r['groq_v2_ai_hits']}/{r['groq_v2_denominator']} ({r['groq_v2_pct']}%) | "
            f"human={r['human_verified_hits']}/{r['human_verified_denominator']} ({r['human_verified_pct']}%) | "
            f"F={r['F']} S={r['S']} M={r['M']} C={r['C']} E={r['E']}"
        )


if __name__ == "__main__":
    main()
