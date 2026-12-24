"""Module 7: Generate clean, de-duplicated, evidence-separated Opportunity Comparison Report.

Separates THREE distinct evidence pools with explicit denominators beside every percentage:
1. Full-corpus Groq LLM v2.0-prompt classifications (`groq_extracted_v3.csv`, n=954 analytical-ready
   records), adjusted by measured per-class precision from `evaluation_results.json` (`hits * precision`).
   (Uses 3 Groq models transparently stamped per row: qwen/qwen3.8-27b, openai/gpt-oss-120b, openai/gpt-oss-20b.)
2. Cleaned corpus keyword hits (unique feedback IDs out of n=982 via preserved `rule_keyword_themes`;
   paywall records strictly excluded from coordination!)
3. Curated full-text reads (out of n=30)

Computes frequency score (F) programmatically from precision-adjusted full-corpus LLM share (`hits * precision / n_llm`):
  adj_pct >= 2.5% -> F=5 | >= 2.0% -> F=4 | >= 1.5% -> F=3 | >= 1.0% -> F=2 | < 1.0% -> F=1
  (Calibrated for full corpus n=954 where paywall_limits ~36% and usability ~34% dominate total volume.)
WARNING: Per-class precision `P` is measured on the frozen n=20 golden set (small sample); raw unadjusted
`n=954` counts are also reported side-by-side so reviewers can compare both!

Marks S, M, C, E explicitly as structured PM judgement (agent-assisted draft; independent
Fellow calibration pending) and runs BOTH:
- 6 weight-scenario sensitivity checks
- ±1 score perturbation checks (one-at-a-time AND pairwise #1 -1 vs runner-up +1)
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
CURATED_JSON = ROOT / "data" / "validated" / "curated_ai_extraction.json"
GROQ_V2_CSV = ROOT / "data" / "validated" / "groq_extracted_v3.csv"
EVAL_JSON = ROOT / "evaluation" / "evaluation_results.json"
EVAL_QWEN_JSON = ROOT / "evaluation" / "golden_benchmark_qwen_qwen3_8_27b.json"
OUT_CSV = ROOT / "outputs" / "opportunity_report.csv"
OUT_JSON = ROOT / "outputs" / "opportunity_report.json"
WEB_OUT_JSON = ROOT / "web" / "src" / "data" / "opportunity_report.json"
OUT_SENS_MD = ROOT / "outputs" / "opportunity_sensitivity_report.md"

WEIGHTS = {"F": 0.20, "S": 0.20, "M": 0.25, "C": 0.20, "E": 0.15}

SCORING_PROVENANCE = {
    "frequency_F": (
        "Programmatic — computed from FULL-CORPUS Groq v2.0-prompt LLM counts (n=954 analytical-ready "
        "records in groq_extracted_v3.csv) using ROW-LEVEL MODEL-MATCHED PRECISION from the frozen "
        "n=20 golden set (P_qwen for 590 qwen/qwen3.8-27b rows, P_120b for 360 openai/gpt-oss-120b rows, "
        "and conservative min(P_120b, P_qwen) for 4 openai/gpt-oss-20b rows). Raw unadjusted n=954 counts "
        "are displayed right beside adjusted counts."
    ),
    "other_dimensions_SMCE": (
        "JUDGEMENT — Initial structured PM judgement drafted with AI assistance and confirmed as-is by the Fellow "
        "(single-rater calibration; not blind multi-rater scored; re-check after Part 3 interviews)."
    ),
    "score_interpretation": (
        "Weighted scores (e.g., 4.20/5) are structured prioritisation judgements — NOT objectively measured "
        "probabilities of success or proven causal impact."
    ),
    "rubric_doc": "docs/opportunity_scoring_rubric.md",
}

SCORING_RUBRIC = {
    "F": {
        "name": "Frequency (programmatic, precision-adjusted full-corpus LLM share: hits × precision / n_llm)",
        "method": "programmatic",
        "levels": {
            "5": ">=2.5% precision-adjusted share of analytical-ready corpus (n=954; paywall/usability excluded from opportunities).",
            "4": "2.0%–2.49% precision-adjusted share of n=954.",
            "3": "1.5%–1.99% precision-adjusted share of n=954.",
            "2": "1.0%–1.49% precision-adjusted share of n=954.",
            "1": "<1.0% precision-adjusted share of n=954.",
        },
    },
    "S": {
        "name": "Severity (user impact on completing settlement)",
        "method": "structured_pm_judgement",
        "levels": {
            "5": ">=3 curated high-severity cases AND >=50% high-severity share; stops or invalidates settlement itself.",
            "4": ">=1 curated high-severity case OR multiple medium cases describing stalled settlement / manual rework / awkward follow-up.",
            "3": "Mostly medium/low severity; workaround exists without blocking agreement.",
            "2": "Mostly low severity / minor inconvenience or clarity preference.",
            "1": "Cosmetic / negligible user impact.",
        },
    },
    "M": {
        "name": "7-Day Metric Relevance (plausible causal mechanism — hypothesis, not proven)",
        "method": "structured_pm_judgement",
        "levels": {
            "5": "Direct pre-payment gatekeeper: users pause, dispute, or halt settlement right at payout decision.",
            "4": "Strong settlement-cycle link: plausibly stalls agreement, leaves off-app payments unrecorded, or slows follow-up past 7 days.",
            "3": "Indirect / upstream or unproven link (feature request != proven delay root cause).",
            "2": "Weak / tangential link to 7-day full settlement.",
            "1": "Unrelated to 7-day full settlement.",
        },
    },
    "C": {
        "name": "Controllability (feasibility within hard assignment constraints)",
        "method": "structured_pm_judgement",
        "levels": {
            "5": "Fully controllable pure read/explain/label/audit UI; zero payment, reminder, incentive, or contact changes.",
            "4": "Mostly controllable in-app recording or parsing UX; minor edge cases; constraint-safe.",
            "3": "Partially controllable: user-initiated summaries only (automated debtor reminders prohibited).",
            "2": "Low controllability: depends mainly on external banks, apps, or user liquidity.",
            "1": "Out of Scope / Prohibited (UPI/payment integration, moving money, credentials, auto-nudges, incentives).",
        },
    },
    "E": {
        "name": "Evidence Strength (multi-pool triangulation, India markers & counter-evidence)",
        "method": "structured_pm_judgement",
        "levels": {
            "5": "Multi-source public evidence + India-specific proof + primary interviews/behavioral data (reserved — none qualify yet).",
            "4": "Corroborated across all 3 pools (n=954 Groq v2.0-prompt LLM, n=982 keyword, n=30 curated) with >=4 curated reads or >=20 clean hits.",
            "3": "Moderate qualitative clarity (2-3 curated reads) OR notable positive counter-evidence / thin clean hit count.",
            "2": "Weak/ambiguous evidence (mostly feature requests or <2 curated reads; no delay proof).",
            "1": "Anecdotal single mention or unverified assumption.",
        },
    },
}

SENSITIVITY_SCENARIOS = [
    {"id": "default", "label": "Default Balanced", "weights": {"F": 0.20, "S": 0.20, "M": 0.25, "C": 0.20, "E": 0.15}},
    {"id": "equal", "label": "Equal Weights", "weights": {"F": 0.20, "S": 0.20, "M": 0.20, "C": 0.20, "E": 0.20}},
    {"id": "freq_heavy", "label": "Frequency-Heavy", "weights": {"F": 0.50, "S": 0.15, "M": 0.15, "C": 0.10, "E": 0.10}},
    {"id": "evidence_first", "label": "Evidence-First", "weights": {"F": 0.10, "S": 0.15, "M": 0.15, "C": 0.20, "E": 0.40}},
    {"id": "controllability_first", "label": "Strict Controllability", "weights": {"F": 0.10, "S": 0.15, "M": 0.20, "C": 0.45, "E": 0.10}},
    {"id": "impact_first", "label": "Impact / Metric-First", "weights": {"F": 0.10, "S": 0.35, "M": 0.40, "C": 0.10, "E": 0.05}},
]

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
        "score_justifications": {
            "S": {"evidence_ids": ["GP0273", "AS0082", "GP0064", "AS0342"], "reason": "Meets rubric tier 5: 3/4 curated reads (75%) are high-severity (GP0273, AS0082, GP0064) plus 1 medium (AS0342); users explicitly distrust/stop settling when math appears wrong."},
            "M": {"evidence_ids": ["AS0082", "GP0273", "GP0064"], "reason": "Judgement 5 (hypothesis): distrusting the displayed total acts as a direct pre-payment gatekeeper — users hesitate to pay until numbers reconcile. Must still validate actual 7-day delay in Part 3 interviews."},
            "C": {"evidence_ids": ["AS0082", "AS0342", "GP0273"], "reason": "Rubric tier 5: solvable via read-only math breakdown, edit history, and transparent calculation trace — zero payment, reminder, incentive, or contact changes."},
            "E": {"evidence_ids": ["GP0273", "AS0082", "GP0064", "AS0342"], "reason": "Rubric tier 4 (NOT 5): corroborated across all 3 pools (17/954 LLM, 26/982 clean keyword, 4/30 curated), including 1 strict-India hit (AS0082). Capped at 4 until primary interviews confirm causal impact."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["AS0246", "GP0222", "AS0163", "AS0265", "AS0350"], "reason": "Rubric tier 4: 1 high-severity (AS0246) + 3 medium (GP0222, AS0163, AS0265) + 2 low (AS0350, AS0500); creates confusion/rework without every user refusing to pay."},
            "M": {"evidence_ids": ["AS0246", "AS0163", "AS0500"], "reason": "Judgement 4 (hypothesis): label confusion and missing settled history stall agreement on what is owed; note counter-evidence AS0500 shows couples intentionally batch >7 days."},
            "C": {"evidence_ids": ["AS0246", "AS0265", "AS0350"], "reason": "Rubric tier 5: pure UI label, breakdown, and read-only history clarity — fully inside Splitwise control and constraint-safe."},
            "E": {"evidence_ids": ["AS0246", "GP0222", "AS0163", "AS0265", "AS0350", "AS0500"], "reason": "Rubric tier 4: largest curated theme (6/30), 24/954 LLM, 14/982 clean keyword. Caveat: GP0222 is Unknown under strict v2 geo rules (standalone GPay), though historical curated JSON keeps v1 India tag."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["GP0208", "AS0242"], "reason": "Rubric tier 4: 1 high-severity (GP0208 — wrong-person debt redirection) + 1 low (AS0242 — household grouping nuance). Qualitatively sharp when triggered."},
            "M": {"evidence_ids": ["GP0208", "GP0273"], "reason": "Judgement 4 (hypothesis H6): if users don't understand why Simplify Debts redirects payments to Person B instead of A, settlement can stall — unconfirmed causally."},
            "C": {"evidence_ids": ["GP0208", "AS0242"], "reason": "Rubric tier 5: explainable 'why you pay X' diagram / toggle explanation requires zero payment, reminder, or incentive changes."},
            "E": {"evidence_ids": ["GP0208", "AS0242", "AS0308", "AS0349"], "reason": "Rubric tier 3 (honestly penalized): only 2/30 curated reads, 11/954 LLM (smallest settlement theme), 18/982 keyword hits, PLUS positive counter-evidence praising Simplify Debts (AS0308, AS0349)."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["GP0005", "GP0224", "GP0265", "HN0061", "AS0322"], "reason": "Rubric tier 4: 4 medium-severity + 1 low-severity friction cases where real-world payments fail to map cleanly into Splitwise balances."},
            "M": {"evidence_ids": ["GP0224", "GP0265", "HN0061"], "reason": "Judgement 4 (hypothesis): directly causes 'settled in real life, still open in Splitwise' — hurting measured 7-day full settlement rate."},
            "C": {"evidence_ids": ["GP0005", "GP0224", "GP0265"], "reason": "Rubric tier 4 (not 5): pure recording UX with zero money movement, though partial/item-level reconciliation adds edge-case state complexity."},
            "E": {"evidence_ids": ["GP0005", "GP0224", "GP0265", "HN0061", "AS0322"], "reason": "Rubric tier 4: #1 in-scope settlement theme in full-corpus LLM (28/954) and 5/30 curated reads across Play Store, App Store, and HN; low keyword hits (5/982) prove regex missed phrasing variety."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["AS0088", "AS0457"], "reason": "Rubric tier 4: 1 high (AS0088) + 1 medium (AS0457 — social awkwardness asking friends to pay)."},
            "M": {"evidence_ids": ["AS0457", "AS0088"], "reason": "Judgement 4 (hypothesis): delaying asks due to awkwardness plausibly pushes settlement past 7 days — needs primary interview evidence."},
            "C": {"evidence_ids": ["AS0457"], "reason": "Rubric tier 3: hard constraint prohibits automated reminders/nudges or contacting group members; only user-initiated copyable summaries are allowed."},
            "E": {"evidence_ids": ["AS0088", "AS0457"], "reason": "Rubric tier 3: after stripping paywall contamination, only 8/982 clean keyword hits (0.8%), 16/954 LLM, and 2/30 curated reads remain."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["HN0113", "GP0067", "AS0309"], "reason": "Rubric tier 3 (moderate): 1 high-severity fairness resentment (HN0113), 1 medium (GP0067), 1 low (AS0309); workarounds like equal split or notepad exist."},
            "M": {"evidence_ids": ["HN0113", "AS0326"], "reason": "Judgement 3: upstream entry/fairness friction can delay logging or breed resentment, but indirect vs final payout decision."},
            "C": {"evidence_ids": ["AS0326", "GP0067", "AS0309"], "reason": "Rubric tier 4: AI-assisted messy-note parsing / clearer equal-vs-itemized split UX is controllable and constraint-safe, with modest accuracy edge-case effort."},
            "E": {"evidence_ids": ["HN0113", "GP0067", "AS0309", "AS0326"], "reason": "Rubric tier 3: 3/30 curated reads, 21/954 LLM, 17/982 clean keyword hits (1.7%) across all 3 platforms including 1 strict-India (GP0067 under v1 tag/Hinglish)."},
        },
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
        "score_justifications": {
            "S": {"evidence_ids": ["AS0075"], "reason": "Rubric tier 3: convenience complaint / feature ask — users still pay via external UPI/cash apps."},
            "M": {"evidence_ids": ["AS0075"], "reason": "Judgement 3 (unproven): asking for in-app UPI is NOT proof that lack of UPI integration causes 7-day settlement delays."},
            "C": {"evidence_ids": ["AS0075"], "reason": "Rubric tier 1: EXPLICITLY OUT OF SCOPE under hard project rules (no payment/UPI changes, no moving money or credentials)."},
            "E": {"evidence_ids": ["AS0075"], "reason": "Rubric tier 2: high raw keyword requests (63/982) but only 1/30 curated read (AS0075, bare question with severity=unknown and flagged unsupported in Groq v2 audit)."},
        },
    },
]


def freq_score_from_adjusted_llm_pct(adj_pct: float) -> int:
    """Deterministic mapping from precision-adjusted full-corpus LLM share (hits * precision / n_llm * 100) to 1-5.

    Calibrated for n=954 analytical-ready records where paywall_limits (~36%) and usability (~34%)
    dominate total review volume and individual settlement-journey themes span ~0.8%-3.0%.
    """
    if adj_pct >= 2.5:
        return 5
    if adj_pct >= 2.0:
        return 4
    if adj_pct >= 1.5:
        return 3
    if adj_pct >= 1.0:
        return 2
    return 1


def _rank_rows_with_scores(rows: list[dict], score_overrides: dict[str, dict[str, int]], w: dict[str, float]) -> list[dict]:
    scored = []
    for r in rows:
        ov = score_overrides.get(r["opportunity_id"], {})
        vals = {k: ov.get(k, r[k]) for k in ("F", "S", "M", "C", "E")}
        s = round(sum(vals[k] * w[k] for k in ("F", "S", "M", "C", "E")), 2)
        scored.append({
            "opportunity_id": r["opportunity_id"],
            "potential_opportunity": r["potential_opportunity"],
            "theme_key": r["theme_key"],
            "score": s,
            "human_verified_hits": r["human_verified_hits"],
            "constraint_status": r["constraint_status"],
        })
    scored.sort(key=lambda x: (x["score"], x["human_verified_hits"]), reverse=True)
    for idx, item in enumerate(scored, 1):
        item["rank"] = idx
    return scored


def run_sensitivity_analysis(rows: list[dict]) -> dict:
    """Test how rankings change across:
    1) 6 distinct weighting profiles
    2) One-at-a-time (OAT) ±1 score perturbations on EVERY opportunity & dimension (clamped to [1, 5])
    3) Pairwise ±1 score perturbations (#1 gets -1 on a dimension while a runner-up gets +1 on a dimension)
    """
    scenario_results = []
    rank_tracker: dict[str, list[int]] = {r["opportunity_id"]: [] for r in rows}
    weight_top_1_ids = set()

    for sc in SENSITIVITY_SCENARIOS:
        scored = _rank_rows_with_scores(rows, {}, sc["weights"])
        for item in scored:
            rank_tracker[item["opportunity_id"]].append(item["rank"])
        weight_top_1_ids.add(scored[0]["opportunity_id"])
        scenario_results.append({
            "id": sc["id"],
            "label": sc["label"],
            "weights": sc["weights"],
            "top_1_id": scored[0]["opportunity_id"],
            "top_1_name": scored[0]["potential_opportunity"],
            "top_1_score": scored[0]["score"],
            "ranking": scored,
        })

    stability = []
    for r in rows:
        ranks = rank_tracker[r["opportunity_id"]]
        stability.append({
            "opportunity_id": r["opportunity_id"],
            "potential_opportunity": r["potential_opportunity"],
            "min_rank": min(ranks),
            "max_rank": max(ranks),
            "rank_spread": max(ranks) - min(ranks),
            "ranks_by_scenario": {
                SENSITIVITY_SCENARIOS[i]["id"]: ranks[i] for i in range(len(ranks))
            },
        })

    # 2) One-at-a-time ±1 perturbation (clamped to [1, 5]) under default weights
    base_top_1 = rows[0]
    oat_flips = []
    oat_total_tests = 0
    for r in rows:
        oid = r["opportunity_id"]
        for dim in ("F", "S", "M", "C", "E"):
            for delta in (-1, 1):
                new_val = max(1, min(5, r[dim] + delta))
                if new_val == r[dim]:
                    continue
                oat_total_tests += 1
                res = _rank_rows_with_scores(rows, {oid: {dim: new_val}}, WEIGHTS)
                if res[0]["opportunity_id"] != base_top_1["opportunity_id"]:
                    oat_flips.append({
                        "change": f"{oid} {dim}: {r[dim]}->{new_val} ({delta:+d})",
                        "new_top_1_id": res[0]["opportunity_id"],
                        "new_top_1_name": res[0]["potential_opportunity"],
                        "new_top_1_score": res[0]["score"],
                        "old_top_1_new_score": next(x["score"] for x in res if x["opportunity_id"] == base_top_1["opportunity_id"]),
                    })

    # 3) Pairwise ±1 perturbation (#1 loses -1 on one dim AND a runner-up gains +1 on one dim)
    pairwise_flips = []
    pairwise_total_tests = 0
    for dim_a in ("F", "S", "M", "C", "E"):
        new_a = max(1, min(5, base_top_1[dim_a] - 1))
        if new_a == base_top_1[dim_a]:
            continue
        for r in rows[1:]:
            oid = r["opportunity_id"]
            for dim_b in ("F", "S", "M", "C", "E"):
                new_b = max(1, min(5, r[dim_b] + 1))
                if new_b == r[dim_b]:
                    continue
                pairwise_total_tests += 1
                res = _rank_rows_with_scores(
                    rows,
                    {base_top_1["opportunity_id"]: {dim_a: new_a}, oid: {dim_b: new_b}},
                    WEIGHTS,
                )
                if res[0]["opportunity_id"] != base_top_1["opportunity_id"]:
                    pairwise_flips.append({
                        "change": f"{base_top_1['opportunity_id']} {dim_a} -1 ({base_top_1[dim_a]}->{new_a}) AND {oid} {dim_b} +1 ({r[dim_b]}->{new_b})",
                        "new_top_1_id": res[0]["opportunity_id"],
                        "new_top_1_name": res[0]["potential_opportunity"],
                        "new_top_1_score": res[0]["score"],
                        "old_top_1_new_score": next(x["score"] for x in res if x["opportunity_id"] == base_top_1["opportunity_id"]),
                    })

    # Compute per-opportunity score range under OAT ±1 on all dimensions
    oat_score_ranges = []
    for r in rows:
        lo_vals = {k: max(1, r[k] - 1) for k in ("F", "S", "M", "C", "E")}
        hi_vals = {k: min(5, r[k] + 1) for k in ("F", "S", "M", "C", "E")}
        lo_s = round(sum(lo_vals[k] * WEIGHTS[k] for k in WEIGHTS), 2)
        hi_s = round(sum(hi_vals[k] * WEIGHTS[k] for k in WEIGHTS), 2)
        oat_score_ranges.append({
            "opportunity_id": r["opportunity_id"],
            "potential_opportunity": r["potential_opportunity"],
            "base_score": r["weighted_score_out_of_5"],
            "all_minus_1_score": lo_s,
            "all_plus_1_score": hi_s,
        })

    weight_kept_count = sum(1 for sc in scenario_results if sc["top_1_id"] == base_top_1["opportunity_id"])
    weight_flip_desc = [
        f"{sc['label']} -> {sc['top_1_id']} ({sc['top_1_score']:.2f}/5)"
        for sc in scenario_results if sc["top_1_id"] != base_top_1["opportunity_id"]
    ]
    weight_part = (
        f"NO under weight changes alone ({weight_kept_count}/{len(scenario_results)} scenarios keep {base_top_1['opportunity_id']} #1)"
        if not weight_flip_desc
        else f"YES under weight changes ({weight_kept_count}/{len(scenario_results)} keep {base_top_1['opportunity_id']} #1; flipped by: {', '.join(weight_flip_desc)})"
    )
    first_pw = pairwise_flips[0] if pairwise_flips else None
    pw_example = (
        f", e.g., {first_pw['change']} -> {first_pw['new_top_1_id']} wins {first_pw['new_top_1_score']:.2f} vs {first_pw['old_top_1_new_score']:.2f}"
        if first_pw
        else ""
    )
    oat_example = (
        f", e.g., {oat_flips[0]['change']} -> {oat_flips[0]['new_top_1_id']}"
        if oat_flips
        else ""
    )
    plain_verdict = (
        f"Does #1 ({base_top_1['opportunity_id']}) change? "
        f"{weight_part}; "
        f"{'YES' if oat_flips else 'NO'} under single-score ±1 changes ({len(oat_flips)}/{oat_total_tests} OAT tests flip #1{oat_example}); "
        f"{'YES' if pairwise_flips else 'NO'} under pairwise ±1 judgement shifts ({len(pairwise_flips)}/{pairwise_total_tests} combinations flip #1{pw_example})."
    )

    return {
        "scenarios": scenario_results,
        "stability": stability,
        "top_1_consistent_across_all": len(weight_top_1_ids) == 1,
        "unique_top_1_ids": sorted(weight_top_1_ids),
        "score_perturbation_oat": {
            "total_tests": oat_total_tests,
            "top_1_changes_count": len(oat_flips),
            "top_1_changes": len(oat_flips) > 0,
            "flips": oat_flips,
        },
        "score_perturbation_pairwise": {
            "total_tests": pairwise_total_tests,
            "top_1_changes_count": len(pairwise_flips),
            "top_1_changes": len(pairwise_flips) > 0,
            "flips": pairwise_flips,
        },
        "score_ranges_all_pm1": oat_score_ranges,
        "plain_verdict": plain_verdict,
    }


def main() -> None:
    dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    eval_data = json.loads(EVAL_JSON.read_text(encoding="utf-8"))
    per_class_120b = eval_data["groq_v2_after"]["theme"]["per_class"]
    eval_qwen = json.loads(EVAL_QWEN_JSON.read_text(encoding="utf-8")) if EVAL_QWEN_JSON.exists() else {}
    per_class_qwen = eval_qwen.get("theme", {}).get("per_class", per_class_120b)
    groq_v2 = list(csv.DictReader(GROQ_V2_CSV.open("r", encoding="utf-8", newline=""))) if GROQ_V2_CSV.exists() else []

    records = dash["records"]
    total_n = len(records)
    paywall_ids = {
        r["id"]
        for r in records
        if "paywall_limits" in r.get("rule_keyword_themes", r["themes"])
    }

    rows = []
    for spec in OPPORTUNITY_SPECS:
        tk = spec["theme_key"]
        # Unique rule-based keyword IDs matching theme; for coordination, DOUBLE-GUARANTEE zero paywall overlap.
        matched_ids = sorted({
            r["id"]
            for r in records
            if tk in r.get("rule_keyword_themes", r["themes"])
            and not (tk == "coordination" and r["id"] in paywall_ids)
        })
        corpus_hits = len(matched_ids)
        corpus_pct = round(corpus_hits / total_n * 100, 1) if total_n else 0.0

        # Groq v2.0-prompt FULL-CORPUS LLM hits adjusted by ROW-LEVEL MODEL-MATCHED precision!
        ai_matches = [g for g in groq_v2 if g.get("theme") == tk]
        ai_hits = len(ai_matches)
        ai_n = len(groq_v2)
        ai_pct = round(ai_hits / ai_n * 100, 2) if ai_n else 0.0
        p_120b = float(per_class_120b.get(tk, {}).get("precision", 0.0))
        p_qwen = float(per_class_qwen.get(tk, {}).get("precision", p_120b))
        p_min = min(p_120b, p_qwen)
        adj_raw = sum(
            p_qwen if g.get("model") == "qwen/qwen3.8-27b"
            else (p_120b if g.get("model") == "openai/gpt-oss-120b" else p_min)
            for g in ai_matches
        )
        measured_precision = (adj_raw / ai_hits) if ai_hits else 0.0
        adj_llm_count = round(adj_raw, 2)
        adj_llm_pct = round((adj_llm_count / ai_n * 100), 2) if ai_n else 0.0

        # Curated full-text reads (n=30)
        c_matches = [c for c in curated if c["theme"] == tk]
        c_n = len(curated)
        c_pct = round(len(c_matches) / c_n * 100, 1) if c_n else 0.0
        sev_counts = Counter(c["severity"] for c in c_matches)
        india_hits = sum(1 for c in c_matches if c["country"] == "India")
        supporting_ids = [c["feedback_id"] for c in c_matches]

        # Recompute Frequency score F directly from precision-adjusted LLM share (never manual!)
        f_score = freq_score_from_adjusted_llm_pct(adj_llm_pct)
        scores = {"F": f_score, "S": spec["S"], "M": spec["M"], "C": spec["C"], "E": spec["E"]}
        weighted = round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 2)

        justifications = {
            "F": {
                "score": f_score,
                "method": "programmatic",
                "judgement_label": "Programmatic (precision-adjusted LLM count)",
                "evidence_ids": [g["feedback_id"] for g in ai_matches[:12]],
                "reason": (
                    f"Full-corpus Groq v2.0-prompt raw hits={ai_hits}/{ai_n} ({ai_pct:.2f}%) × model-matched "
                    f"precision {measured_precision*100:.1f}% (120b={p_120b*100:.1f}%, qwen={p_qwen*100:.1f}%) "
                    f"= {adj_llm_count:.2f}/{ai_n} ({adj_llm_pct:.2f}%). Precision P comes from n=20 golden set."
                ),
            },
        }
        for dim in ("S", "M", "C", "E"):
            j = spec["score_justifications"][dim]
            justifications[dim] = {
                "score": scores[dim],
                "method": "structured_pm_judgement",
                "judgement_label": "JUDGEMENT (agent-assisted PM draft; independent Fellow calibration pending)",
                "evidence_ids": j["evidence_ids"],
                "reason": j["reason"],
            }

        rows.append({
            "opportunity_id": spec["id"],
            "potential_opportunity": spec["name"],
            "theme_key": tk,
            "keyword_clean_unique_ids": corpus_hits,
            "keyword_denominator": total_n,
            "keyword_pct": corpus_pct,
            "groq_v2_ai_hits": ai_hits,
            "groq_v2_denominator": ai_n,
            "groq_v2_pct": ai_pct,
            "groq_v2_measured_precision": round(measured_precision, 4),
            "groq_v2_adjusted_hits": adj_llm_count,
            "groq_v2_adjusted_pct": adj_llm_pct,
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
            "F_basis": "programmatic_precision_adjusted_llm",
            "SMCE_basis": "structured_pm_judgement_agent_assisted",
            "weighted_score_out_of_5": weighted,
            "validation_status": spec["validation_status"],
            "supporting_ids": ", ".join(supporting_ids),
            "sample_keyword_ids": ", ".join(matched_ids[:10]),
            "rationale": spec["rationale"],
            "score_justifications": justifications,
        })

    rows.sort(key=lambda r: (r["weighted_score_out_of_5"], r["human_verified_hits"]), reverse=True)
    sensitivity = run_sensitivity_analysis(rows)

    csv_fields = [k for k in rows[0].keys() if k != "score_justifications"]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in csv_fields})

    payload = {
        "weights": WEIGHTS,
        "scoring_provenance": SCORING_PROVENANCE,
        "scoring_rubric": SCORING_RUBRIC,
        "cleaning_note": (
            "Generic timer/billing/expiry words removed from coordination regex; "
            "all records tagged paywall_limits are strictly excluded from coordination counts."
        ),
        "frequency_scoring_rule": (
            "Precision-adjusted full-corpus Groq v2.0-prompt LLM share (hits × measured_precision / n_llm): "
            ">=2.5%: F=5 | >=2.0%: F=4 | >=1.5%: F=3 | >=1.0%: F=2 | <1.0%: F=1"
        ),
        "llm_extraction_source": "data/validated/groq_extracted_v3.csv (n=954 analytical-ready; 3 Groq models stamped per row)",
        "denominator_corpus": total_n,
        "denominator_groq_v2": len(groq_v2),
        "denominator_curated": len(curated),
        "paywall_unique_ids_total": len(paywall_ids),
        "sensitivity_analysis": sensitivity,
        "opportunities": rows,
    }
    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    OUT_JSON.write_text(serialized, encoding="utf-8")
    WEB_OUT_JSON.write_text(serialized, encoding="utf-8")

    # Write Markdown sensitivity summary for reviewers
    md_lines = [
        "# Opportunity Ranking Sensitivity Analysis (Weights + ±1 Score Perturbations)",
        "",
        "> **Interpretation Guardrail:** Scores are **structured prioritisation judgements** (`F` programmatic from precision-adjusted full-corpus Groq `v2.0`-prompt counts on `n=954` — with precision `P` measured on the frozen `n=20` golden set; `S/M/C/E` **JUDGEMENT** — AI-assisted PM draft confirmed as-is by Fellow, single-rater) — **NOT** objectively measured probabilities of success.",
        "",
        f"## Plain Verdict: Does `#1` Change?",
        f"**{sensitivity['plain_verdict']}**",
        "",
        "## 1. Weight-Scenario Sensitivity (6 Profiles)",
        "",
        "| Opportunity | Default | Equal | Freq-Heavy | Evidence-First | Controllability | Impact-First | Min–Max Rank |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for st in sensitivity["stability"]:
        rk = st["ranks_by_scenario"]
        md_lines.append(
            f"| **{st['opportunity_id']}** {st['potential_opportunity']} | "
            f"#{rk['default']} | #{rk['equal']} | #{rk['freq_heavy']} | #{rk['evidence_first']} | "
            f"#{rk['controllability_first']} | #{rk['impact_first']} | #{st['min_rank']}–#{st['max_rank']} |"
        )
    md_lines += [
        "",
        "## 2. One-at-a-Time (OAT) `±1` Score Perturbations (Clamped to `[1, 5]`)",
        f"- **Tests run:** `{sensitivity['score_perturbation_oat']['total_tests']}`",
        f"- **#1 flips:** **`{sensitivity['score_perturbation_oat']['top_1_changes_count']}`** (`changes #1? {'YES' if sensitivity['score_perturbation_oat']['top_1_changes'] else 'NO'}`)",
    ]
    for fl in sensitivity["score_perturbation_oat"]["flips"]:
        md_lines.append(f"  - `{fl['change']}` → **`{fl['new_top_1_id']}`** ({fl['new_top_1_score']:.2f} vs {fl['old_top_1_new_score']:.2f})")

    md_lines += [
        "",
        "## 3. Pairwise `±1` Judgement Shifts (`#1` `-1` AND Runner-Up `+1`)",
        f"- **Tests run:** `{sensitivity['score_perturbation_pairwise']['total_tests']}`",
        f"- **#1 flips:** **`{sensitivity['score_perturbation_pairwise']['top_1_changes_count']}`** (`changes #1? {'YES' if sensitivity['score_perturbation_pairwise']['top_1_changes'] else 'NO'}`)",
    ]
    for fl in sensitivity["score_perturbation_pairwise"]["flips"][:15]:
        md_lines.append(f"  - `{fl['change']}` → **`{fl['new_top_1_id']}`** ({fl['new_top_1_score']:.2f} vs {fl['old_top_1_new_score']:.2f})")

    md_lines += [
        "",
        "## 4. All-Dimensions `±1` Score Band (Default Weights)",
        "",
        "| Opportunity | All `−1` | Base | All `+1` |",
        "|---|---:|---:|---:|",
    ]
    for sr in sensitivity["score_ranges_all_pm1"]:
        md_lines.append(f"| **{sr['opportunity_id']}** {sr['potential_opportunity']} | {sr['all_minus_1_score']:.2f} | **{sr['base_score']:.2f}** | {sr['all_plus_1_score']:.2f} |")

    OUT_SENS_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"=== PRECISION-ADJUSTED OPPORTUNITY RANKING (groq_v2 n={len(groq_v2)}, corpus kw n={total_n}, curated n={len(curated)}) ===")
    for i, r in enumerate(rows, 1):
        print(
            f"{i}. [{r['weighted_score_out_of_5']:.2f}/5] {r['potential_opportunity']} | "
            f"llm={r['groq_v2_ai_hits']}/{r['groq_v2_denominator']}×{r['groq_v2_measured_precision']*100:.0f}%="
            f"{r['groq_v2_adjusted_hits']:.2f} ({r['groq_v2_adjusted_pct']}%) | "
            f"kw={r['keyword_clean_unique_ids']}/{r['keyword_denominator']} | "
            f"F={r['F']} S={r['S']} M={r['M']} C={r['C']} E={r['E']}"
        )
    print("\nPLAIN VERDICT:", sensitivity["plain_verdict"])


if __name__ == "__main__":
    main()
