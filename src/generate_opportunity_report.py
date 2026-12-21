"""Module 7: Generate real, evidence-backed Opportunity Comparison Report (CSV + JSON + console).

Strictly separates:
- Preliminary corpus-wide keyword count (out of n=982 unique records; caveat: 45% baseline theme acc)
- Verified curated extraction count (out of n=30 deeply read, 100%-quote-verified records)
- Severity, metric relevance, controllability (within assignment constraints), and evidence strength
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
CURATED_JSON = ROOT / "data" / "validated" / "curated_ai_extraction.json"
OUT_CSV = ROOT / "outputs" / "opportunity_report.csv"
OUT_JSON = ROOT / "outputs" / "opportunity_report.json"

OPPORTUNITY_SPECS = [
    {
        "id": "OPP1",
        "name": "Trust in balance accuracy & reconciliation",
        "theme_key": "trust_accuracy",
        "secondary_note": "Includes manual math mismatches, perceived bugs & duplicate entries",
        "metric_relevance_label": "High (direct blocker before paying)",
        "controllability_label": "High — explainable audit trail & math breakdown",
        "constraint_status": "Compliant",
        "scores": {"F": 3, "S": 5, "M": 5, "C": 5, "E": 4},
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "Users explicitly pause or distrust balances when manual math differs (AS0082), totals shift unexpectedly (GP0064), or open editing creates duplicates (AS0342). High severity + full controllability.",
    },
    {
        "id": "OPP2",
        "name": "Balance clarity & 'your share' label confusion",
        "theme_key": "balance_clarity",
        "secondary_note": "Total paid vs consumed share, per-member breakdown & post-settle history",
        "metric_relevance_label": "High (stalls agreement on final number)",
        "controllability_label": "High — clear UI labels & reconciliation summaries",
        "constraint_status": "Compliant",
        "scores": {"F": 3, "S": 4, "M": 4, "C": 5, "E": 4},
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "Distinct from math bugs: users confuse 'your share' with amount owed (AS0246), want raw spend per member (AS0265, AS0350), and feel Splitwise forces manual tallying (GP0222).",
    },
    {
        "id": "OPP3",
        "name": "Payment recording gaps (external / partial / bundled)",
        "theme_key": "payment_recording",
        "secondary_note": "Hard-to-find Record a payment, partial paybacks & item-level settling",
        "metric_relevance_label": "High (paid in real life, open in app)",
        "controllability_label": "High — pure recording UX, zero money movement",
        "constraint_status": "Compliant",
        "scores": {"F": 2, "S": 4, "M": 4, "C": 4, "E": 4},
        "validation_status": "Partially validated (needs primary interviews)",
        "rationale": "Because India/global users pay externally via UPI/Venmo/cash, unrecorded or partial payments (GP0005, GP0224, GP0265, HN0061) artificially keep expenses open past 7 days.",
    },
    {
        "id": "OPP4",
        "name": "Settlement responsibility confusion (H6 / Simplify Debts)",
        "theme_key": "settlement_responsibility",
        "secondary_note": "Indirect redirects ('pay Person C instead of B') & household pairing",
        "metric_relevance_label": "Potentially high (must verify delay link)",
        "controllability_label": "High — transparent explanation layer, no payments",
        "constraint_status": "Compliant",
        "scores": {"F": 2, "S": 4, "M": 4, "C": 5, "E": 3},
        "validation_status": "Insufficient evidence — test H6 in Part 3 interviews",
        "rationale": "Strong qualitative signal (GP0273, GP0208, AS0242), plus positive Simplify Debts praise (AS0308, AS0349). Fewer unique hits than trust/clarity — do NOT assume H6 wins before interviews.",
    },
    {
        "id": "OPP5",
        "name": "Coordination & social awkwardness (non-automated)",
        "theme_key": "coordination",
        "secondary_note": "Awkward follow-ups, call/text overhead & stalling; excludes auto-nudges",
        "metric_relevance_label": "Potentially high (note: keyword count inflated by paywall noise)",
        "controllability_label": "Medium — user-initiated summaries only (NO auto-reminders)",
        "constraint_status": "Compliant (no auto-nudges)",
        "scores": {"F": 3, "S": 4, "M": 4, "C": 3, "E": 2},
        "validation_status": "Needs de-noising + primary interviews",
        "rationale": "Real social friction exists (AS0457, AS0088), but keyword baseline (97 hits) was heavily inflated by paywall countdowns ('10 sec delay', GP0047/GP0060). Auto-reminders are prohibited.",
    },
    {
        "id": "OPP6",
        "name": "Expense splitting fairness & entry complexity",
        "theme_key": "expense_splitting",
        "secondary_note": "Veg/alcohol subsidizing, tax splits & complex currency/bifurcation UX",
        "metric_relevance_label": "Medium (upstream entry friction)",
        "controllability_label": "High — AI messy-note to fair-split parsing",
        "constraint_status": "Compliant",
        "scores": {"F": 2, "S": 3, "M": 3, "C": 4, "E": 3},
        "validation_status": "To be validated in Part 3",
        "rationale": "Unequal consumption creates silent resentment/large balances (HN0113); Indian users already try ChatGPT for messy notes (AS0326) and ask for simpler splits (GP0067, AS0309).",
    },
    {
        "id": "OPP7",
        "name": "Native UPI / in-app payment integration",
        "theme_key": "payment_friction",
        "secondary_note": "Frequent feature request (feature request ≠ root cause of delay)",
        "metric_relevance_label": "Unproven (request ≠ causal delay)",
        "controllability_label": "Low — OUT OF SCOPE under project constraints",
        "constraint_status": "Restricted / Out of Scope",
        "scores": {"F": 4, "S": 3, "M": 3, "C": 1, "E": 2},
        "validation_status": "Out of scope per assignment rules",
        "rationale": "Brief explicitly prohibits changing how payments or UPI work. Retained in comparison only to prove objective, constraint-aware PM prioritization.",
    },
]

WEIGHTS = {"F": 0.20, "S": 0.20, "M": 0.25, "C": 0.20, "E": 0.15}


def main() -> None:
    dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    theme_map = {t["key"]: t for t in dash["theme_summary"]}
    total_n = dash["totals"]["total_records"]

    rows = []
    for spec in OPPORTUNITY_SPECS:
        tk = spec["theme_key"]
        corpus_hits = theme_map.get(tk, {}).get("unique_records", 0)
        corpus_pct = round(corpus_hits / total_n * 100, 1) if total_n else 0
        c_matches = [c for c in curated if c["theme"] == tk]
        sev_counts = Counter(c["severity"] for c in c_matches)
        metric_counts = Counter(c["metric_connection"] for c in c_matches)
        india_hits = sum(1 for c in c_matches if c["country"] == "India")
        supporting_ids = [c["feedback_id"] for c in c_matches]

        sc = spec["scores"]
        weighted = round(sum(sc[k] * WEIGHTS[k] for k in WEIGHTS), 2)

        rows.append({
            "opportunity_id": spec["id"],
            "potential_opportunity": spec["name"],
            "theme_key": tk,
            "corpus_keyword_hits_n982": corpus_hits,
            "corpus_keyword_pct": corpus_pct,
            "curated_verified_count_n30": len(c_matches),
            "curated_india_count": india_hits,
            "severity_high": sev_counts.get("high", 0),
            "severity_medium": sev_counts.get("medium", 0),
            "severity_low": sev_counts.get("low", 0),
            "metric_direct_hits": metric_counts.get("direct", 0),
            "metric_potential_hits": metric_counts.get("potential", 0),
            "metric_relevance": spec["metric_relevance_label"],
            "controllability": spec["controllability_label"],
            "constraint_status": spec["constraint_status"],
            "F": sc["F"], "S": sc["S"], "M": sc["M"], "C": sc["C"], "E": sc["E"],
            "weighted_score_out_of_5": weighted,
            "validation_status": spec["validation_status"],
            "supporting_ids": ", ".join(supporting_ids),
            "rationale": spec["rationale"],
        })

    rows.sort(key=lambda r: r["weighted_score_out_of_5"], reverse=True)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    OUT_JSON.write_text(
        json.dumps({"weights": WEIGHTS, "denominator_corpus": total_n, "denominator_curated": len(curated), "opportunities": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"=== OPPORTUNITY COMPARISON REPORT (n_corpus={total_n}, n_curated={len(curated)}) ===")
    for i, r in enumerate(rows, 1):
        print(
            f"{i}. [{r['weighted_score_out_of_5']:.2f}/5] {r['potential_opportunity']} | "
            f"corpus={r['corpus_keyword_hits_n982']} ({r['corpus_keyword_pct']}%) | "
            f"curated={r['curated_verified_count_n30']} (high={r['severity_high']}, India={r['curated_india_count']}) | "
            f"F={r['F']} S={r['S']} M={r['M']} C={r['C']} E={r['E']} | {r['constraint_status']} | IDs: {r['supporting_ids']}"
        )


if __name__ == "__main__":
    main()
