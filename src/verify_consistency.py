"""Cross-check consistency across README, Evidence Log, JSON reports, CSVs, and dashboard bundles."""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    dash = json.loads((ROOT / "web/src/data/dashboard_data.json").read_text(encoding="utf-8"))
    geo = json.loads((ROOT / "outputs/geography_stratified_report.json").read_text(encoding="utf-8"))
    opp = json.loads((ROOT / "outputs/opportunity_report.json").read_text(encoding="utf-8"))
    ev = json.loads((ROOT / "evaluation/evaluation_results.json").read_text(encoding="utf-8"))
    val_web = json.loads((ROOT / "web/src/data/validated_evidence.json").read_text(encoding="utf-8"))
    claims = list(csv.DictReader((ROOT / "evaluation/claim_verification.csv").open(encoding="utf-8")))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    ev_log = (ROOT / "docs/ai_evidence_log.md").read_text(encoding="utf-8")
    q9_md = (ROOT / "outputs/discovery_9_questions.md").read_text(encoding="utf-8")
    geo_md = (ROOT / "outputs/geography_stratified_report.md").read_text(encoding="utf-8")

    errors: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if cond:
            print(f"  [PASS] {msg}")
        else:
            print(f"  [FAIL] {msg}")
            errors.append(msg)

    print("=== 1. Corpus, Ratings & Geography Consistency ===")
    total = len(dash["records"])
    check(total == 982, f"dashboard_data total_records == 982 (got {total})")
    for src, expected_n in (("Apple App Store", 513), ("Google Play", 311)):
        s_recs = [r for r in dash["records"] if r["source"] == src]
        r_counts = Counter(r["rating"] for r in s_recs if isinstance(r["rating"], int))
        check(len(s_recs) == expected_n and sum(r_counts.values()) == expected_n, f"{src} rating counts sum exactly to {expected_n}")
        fmt = ", ".join(f"{r_counts[star]}×{star}★" for star in (1, 2, 3, 4, 5))
        check(fmt in readme and fmt in ev_log, f"{src} rating breakdown synced in README & Evidence Log ({fmt})")
    check("177×1★" not in readme and "248×1★" not in readme and "177×1★" not in ev_log and "248×1★" not in ev_log, "No stale pre-dedup rating counts in README or Evidence Log")
    check(geo["total_records"] == total and geo["records_discarded"] == 0, "geo report keeps all 982 records (0 discarded)")
    in_n = sum(1 for r in dash["records"] if r["country"] == "India")
    gl_n = sum(1 for r in dash["records"] if r["country"] == "Global/other")
    un_n = sum(1 for r in dash["records"] if r["country"] == "Unknown")
    check(in_n == geo["cohorts"]["India"]["count"] == dash["totals"]["geo_india"], f"India count synced ({in_n})")
    check(gl_n == geo["cohorts"]["Global/other"]["count"] == dash["totals"]["geo_global"], f"Global count synced ({gl_n})")
    check(un_n == geo["cohorts"]["Unknown"]["count"] == dash["totals"]["geo_unknown"], f"Unknown count synced ({un_n})")
    check(f"{in_n}/982" in readme or f"{in_n} / 982" in readme, f"README reports {in_n}/982 India-confirmed")
    check(f"{in_n}/982" in ev_log, f"Evidence Log reports {in_n}/982 India-confirmed")
    check("many indian users" not in q9_md.lower() and "closed loop" not in q9_md.lower(), "discovery_9_questions.md removes overbroad 'many Indian users / closed loop' claim")
    check("a small subset of explicitly india-confirmed feedback suggests demand for clearer settlement closure and payment handoff" in q9_md.lower(), "discovery_9_questions.md uses grounded India-evidence wording")
    check("[GP0222]` (India" not in q9_md, "discovery_9_questions.md does not mislabel GP0222 as India")
    for rid in ("GP0222", "AS0061", "AS0085"):
        check(rid in readme and rid in geo_md, f"29->26 reclassification ID {rid} explained in README and geo report")

    print("=== 2. Coordination & Paywall Cleaning ===")
    coord_ids = {r["id"] for r in dash["records"] if "coordination" in r["themes"]}
    pw_ids = {r["id"] for r in dash["records"] if "paywall_limits" in r["themes"]}
    check(len(coord_ids & pw_ids) == 0, "Zero paywall_limits overlap inside coordination")
    coord_opp = next(o for o in opp["opportunities"] if o["theme_key"] == "coordination")
    check(coord_opp["keyword_clean_unique_ids"] == len(coord_ids), f"Opportunity report coordination matches dashboard ({len(coord_ids)})")
    check(f"{len(coord_ids)}/982" in readme, f"README matches cleaned coordination ({len(coord_ids)}/982)")

    print("=== 3. Claim-Support Audit Status ===")
    cl_counts = Counter(r["support_label"] for r in claims)
    agent_n = sum(1 for r in claims if "[agent-assisted" in (r.get("reviewer_note") or "").lower())
    v2_ui = ev["groq_v2_after"]["unsupported_inference"]
    expected_status = "Agent-assisted review completed; independent human review pending"
    check(len(claims) == 20 and cl_counts.get("", 0) == 0, "All 20 claim_verification rows have non-empty verdicts")
    check(agent_n == 20, f"All 20 claim_verification rows clearly tagged [agent-assisted ...] (got {agent_n})")
    check(ev["records_with_agent_assisted_claim_review"] == 20, "evaluation_results.json tracks 20 agent-assisted reviews")
    check(ev["records_with_independent_human_claim_review"] == 0, "evaluation_results.json tracks 0 independent human reviews")
    check(ev["records_awaiting_human_claim_review"] == 20, "evaluation_results.json reports 20 awaiting independent human review")
    check(ev["claim_support_audit_status"] == expected_status, "evaluation_results.json uses canonical audit status")
    check(v2_ui["status"] == "Evaluated" and v2_ui["review_provenance"] == "agent_assisted" and v2_ui["independent_human_review_status"] == "pending", "v2 unsupported_inference marks agent_assisted & independent_human_review_status=pending")
    check(v2_ui["audit_status_label"] == expected_status, "v2 audit_status_label matches canonical status")
    check(expected_status.lower() in readme.lower(), "README uses canonical audit status")
    check(expected_status.lower() in ev_log.lower(), "Evidence Log uses canonical audit status")
    check(v2_ui["unsupported"] == cl_counts["unsupported"], f"Unsupported count synced ({v2_ui['unsupported']})")
    check(v2_ui["partially_supported"] == cl_counts["partially_supported"], f"Partially supported count synced ({v2_ui['partially_supported']})")
    check(val_web["evaluation"]["groq_v2_after"]["unsupported_inference"] == v2_ui, "validated_evidence.json matches evaluation_results.json")
    check(val_web["evaluation"]["claim_support_audit_status"] == expected_status, "validated_evidence.json matches canonical audit status")

    print("=== 4. Stale Number / Text Scan ===")
    stale_tokens = [
        ("29 / 982", readme),
        ("29 / 982", ev_log),
        ("n=155", readme),
        ("22.8%", readme),
        ("14.2.28", readme),
        ("claim-level human unsupported-inference review pending", ev_log),
        ("20 awaiting human review", ev_log),
        ("20/20 claim-support audit complete", ev_log),
        ("20/20 claim-support audit complete", readme),
        ("spot-check recommended", ev_log),
        ("spot-check recommended", readme),
    ]
    for tok, txt in stale_tokens:
        check(tok not in txt, f"No stale '{tok}' remaining")
    for label, txt in (("README", readme), ("Evidence Log", ev_log)):
        bad_lines = [
            ln.strip() for ln in txt.splitlines()
            if "29/982" in ln and not any(k in ln.lower() for k in ("v1", "legacy", "earlier"))
        ]
        check(len(bad_lines) == 0, f"No unqualified '29/982' claim in {label}")

    print("=== 5. v2.0 Key Metrics Synced ===")
    v2_th = ev["groq_v2_after"]["theme"]
    check(f"{v2_th['exact_match_accuracy']*100:.1f}%" in readme and f"{v2_th['exact_match_accuracy']*100:.1f}%" in ev_log, f"Theme Acc {v2_th['exact_match_accuracy']*100:.1f}% synced")
    check(f"{v2_th['macro_f1']*100:.1f}%" in readme and f"{v2_th['macro_f1']*100:.1f}%" in ev_log, f"Macro-F1 {v2_th['macro_f1']*100:.1f}% synced")
    check(f"{ev['groq_v2_after']['geography_exact_match_accuracy']*100:.1f}%" in readme, "Geo Acc 80.0% in README")
    check("NOT overall" in readme and "NOT overall" in ev_log, "Relevance F1 vs overall accuracy clarified")

    if errors:
        print(f"\nCONSISTENCY CHECK FAILED: {len(errors)} issue(s).")
        sys.exit(1)
    print("\nALL CONSISTENCY CHECKS PASSED!")


if __name__ == "__main__":
    main()
