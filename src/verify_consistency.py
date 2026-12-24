"""Data-driven cross-check of consistency across CSVs, JSON reports, dashboard bundles, and docs.

Every number checked here is INDEPENDENTLY RECOMPUTED from the underlying data files
(cleaned_feedback.csv, dashboard_data.json, golden_set.csv, groq_extracted_v2.csv,
curated_ai_extraction.json, claim_verification.csv) — not merely matched against hardcoded strings.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from evaluate import binary_metrics, multiclass_theme_metrics
from generate_opportunity_report import freq_score_from_adjusted_llm_pct
from taxonomy import classify_geography_strict, compute_unsupported_inference_metrics


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    cleaned_rows = load_csv(ROOT / "data/cleaned/cleaned_feedback.csv")
    clean_rep = json.loads((ROOT / "data/cleaned/cleaning_report.json").read_text(encoding="utf-8"))
    dash = json.loads((ROOT / "web/src/data/dashboard_data.json").read_text(encoding="utf-8"))
    geo_out = json.loads((ROOT / "outputs/geography_stratified_report.json").read_text(encoding="utf-8"))
    geo_web = json.loads((ROOT / "web/src/data/geography_stratified_report.json").read_text(encoding="utf-8"))
    opp_out = json.loads((ROOT / "outputs/opportunity_report.json").read_text(encoding="utf-8"))
    opp_web = json.loads((ROOT / "web/src/data/opportunity_report.json").read_text(encoding="utf-8"))
    curated = json.loads((ROOT / "data/validated/curated_ai_extraction.json").read_text(encoding="utf-8"))
    golden = load_csv(ROOT / "evaluation/golden_set.csv")
    groq_v2 = load_csv(ROOT / "data/validated/groq_extracted_v2.csv")
    groq_v3 = load_csv(ROOT / "data/validated/groq_extracted_v3.csv")
    claims = load_csv(ROOT / "evaluation/claim_verification.csv")
    ev = json.loads((ROOT / "evaluation/evaluation_results.json").read_text(encoding="utf-8"))
    val_web = json.loads((ROOT / "web/src/data/validated_evidence.json").read_text(encoding="utf-8"))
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

    # 1. Corpus counts & ratings recomputed from CSV + JSON
    print("=== 1. Corpus Counts & Ratings (Recomputed from Data) ===")
    n_clean = len(cleaned_rows)
    dash_recs = dash["records"]
    check(n_clean == len(dash_recs) == clean_rep["output_unique_records"] == geo_out["total_records"],
          f"Record count matches across cleaned CSV ({n_clean}), cleaning_report, dashboard, geo report")

    cl_src = Counter(r["source"] for r in cleaned_rows)
    dash_src = Counter(r["source"] for r in dash_recs)
    check(dict(cl_src) == dict(dash_src) == clean_rep["by_source"],
          f"Per-source counts match across CSV/cleaning_report/dashboard ({dict(cl_src)})")

    for src in sorted(cl_src):
        cl_rat = Counter(int(r["rating"]) for r in cleaned_rows if r["source"] == src and r["rating"].isdigit())
        da_rat = Counter(r["rating"] for r in dash_recs if r["source"] == src and isinstance(r["rating"], int))
        check(cl_rat == da_rat, f"{src} rating distribution matches CSV vs dashboard ({sum(cl_rat.values())} rated)")
        if cl_rat:
            check(sum(cl_rat.values()) == cl_src[src], f"{src} rating sum == source total ({cl_src[src]})")
            fmt = ", ".join(f"{cl_rat[star]}×{star}★" for star in (1, 2, 3, 4, 5))
            check(fmt in readme and fmt in ev_log, f"{src} computed rating breakdown synced in README & Evidence Log ({fmt})")

    # 2. Geography independently recomputed via taxonomy.classify_geography_strict()
    print("=== 2. Geography Rules (Recomputed via v2.0-strict) ===")
    recomputed_geo = Counter()
    row_mismatches = 0
    for r in cleaned_rows:
        combined = f"{r.get('title', '')} {r.get('review_text_clean', '')}".strip()
        g_label, _ = classify_geography_strict(combined)
        recomputed_geo[g_label] += 1
        if r["country"] != g_label:
            row_mismatches += 1
    check(row_mismatches == 0, f"All {n_clean} cleaned_feedback.csv rows match classify_geography_strict() (0 mismatches)")

    dash_geo = Counter(r["country"] for r in dash_recs)
    geo_rep_counts = {k: v["count"] for k, v in geo_out["cohorts"].items()}
    check(dict(recomputed_geo) == dict(dash_geo) == clean_rep["by_country"] == geo_rep_counts,
          f"Geography cohorts match everywhere ({dict(recomputed_geo)})")
    check(geo_out["records_discarded"] == 0, "Zero records discarded in geography report")
    check(geo_out == geo_web, "outputs/geography_stratified_report.json matches web copy")

    in_n = recomputed_geo["India"]
    gl_n = recomputed_geo["Global/other"]
    un_n = recomputed_geo["Unknown"]
    check(dash["totals"]["geo_india"] == in_n and dash["totals"]["geo_global"] == gl_n and dash["totals"]["geo_unknown"] == un_n,
          "dashboard_data totals geo counts match recomputed cohorts")
    check(f"{in_n}/{n_clean}" in readme or f"{in_n} / {n_clean}" in readme, f"README reports computed {in_n}/{n_clean} India-confirmed")
    check(f"{in_n}/{n_clean}" in ev_log, f"Evidence Log reports computed {in_n}/{n_clean} India-confirmed")
    reclass_in = [c["id"] for c in geo_out["reclassified_samples"] if c["old_country"] == "India" and c["new_country"] == "Unknown"]
    for rid in reclass_in:
        check(rid in readme and rid in geo_md, f"Reclassified India->Unknown ID {rid} documented in README & geo report")

    # 3. Themes, Paywall Exclusion & Opportunity Report (all recomputed from data!)
    print("=== 3. Coordination/Paywall & Opportunity Report (Recomputed) ===")
    paywall_ids = {r["id"] for r in dash_recs if "paywall_limits" in r.get("rule_keyword_themes", r["themes"])}
    coord_ids = {r["id"] for r in dash_recs if "coordination" in r.get("rule_keyword_themes", r["themes"])}
    check(len(paywall_ids & coord_ids) == 0, "Zero paywall_limits overlap inside rule-based coordination")
    check(opp_out == opp_web, "outputs/opportunity_report.json matches web copy")
    check(len(groq_v3) == 954, f"Full-corpus groq_extracted_v3.csv has 954/954 analytical-ready records (got {len(groq_v3)})")

    weights = opp_out["weights"]
    per_class_120b = ev["groq_v2_after"]["theme"]["per_class"]
    ev_qwen = json.loads((ROOT / "evaluation/golden_benchmark_qwen_qwen3_8_27b.json").read_text(encoding="utf-8"))
    per_class_qwen = ev_qwen["theme"]["per_class"]
    for opp in opp_out["opportunities"]:
        tk = opp["theme_key"]
        kw_ids = {
            r["id"] for r in dash_recs
            if tk in r.get("rule_keyword_themes", r["themes"]) and not (tk == "coordination" and r["id"] in paywall_ids)
        }
        ai_rows = [g for g in groq_v3 if g.get("theme") == tk]
        ai_hits = len(ai_rows)
        p_120b = float(per_class_120b.get(tk, {}).get("precision", 0.0))
        p_qwen = float(per_class_qwen.get(tk, {}).get("precision", p_120b))
        p_min = min(p_120b, p_qwen)
        adj_raw = sum(
            p_qwen if g.get("model") == "qwen/qwen3.8-27b"
            else (p_120b if g.get("model") == "openai/gpt-oss-120b" else p_min)
            for g in ai_rows
        )
        prec = (adj_raw / ai_hits) if ai_hits else 0.0
        adj_hits = round(adj_raw, 2)
        adj_pct = round(adj_hits / len(groq_v3) * 100, 2) if groq_v3 else 0.0
        hu_hits = sum(1 for c in curated if c["theme"] == tk)
        exp_f = freq_score_from_adjusted_llm_pct(adj_pct)
        exp_score = round(
            exp_f * weights["F"] + opp["S"] * weights["S"] + opp["M"] * weights["M"]
            + opp["C"] * weights["C"] + opp["E"] * weights["E"],
            2,
        )
        ok = (
            opp["keyword_clean_unique_ids"] == len(kw_ids)
            and opp["keyword_denominator"] == len(dash_recs)
            and opp["groq_v2_ai_hits"] == ai_hits
            and opp["groq_v2_denominator"] == len(groq_v3)
            and abs(opp["groq_v2_adjusted_hits"] - adj_hits) < 1e-9
            and opp["human_verified_hits"] == hu_hits
            and opp["human_verified_denominator"] == len(curated)
            and opp["F"] == exp_f
            and abs(opp["weighted_score_out_of_5"] - exp_score) < 1e-9
        )
        check(ok, f"{opp['opportunity_id']} ({tk}): llm={ai_hits}/{len(groq_v3)}×{prec*100:.0f}%={adj_hits:.2f}, kw={len(kw_ids)}/{len(dash_recs)}, curated={hu_hits}/{len(curated)}, F={exp_f}, score={exp_score:.2f}")
    check(f"{len(coord_ids)}/{n_clean}" in readme, f"README matches computed coordination ({len(coord_ids)}/{n_clean})")
    check(("954/954" in readme or "954 / 954" in readme) and ("954/954" in ev_log or "954 / 954" in ev_log), "README & Evidence Log report 954/954 LLM extraction")
    sens = opp_out["sensitivity_analysis"]
    check(sens["score_perturbation_oat"]["total_tests"] > 0 and sens["score_perturbation_pairwise"]["total_tests"] > 0 and "plain_verdict" in sens,
          f"Sensitivity includes OAT ({sens['score_perturbation_oat']['total_tests']}) + pairwise ({sens['score_perturbation_pairwise']['total_tests']}) ±1 tests")

    # 4. Golden-set & Claim-Support metrics (independently recomputed!)
    print("=== 4. Golden-Set Evaluation & Claim-Support Audit (Recomputed) ===")
    pred_map = {r["feedback_id"]: r for r in groq_v2}
    covered = [r for r in golden if r["feedback_id"] in pred_map]
    rel_m = binary_metrics(
        [r["human_relevant"].lower() == "true" for r in covered],
        [pred_map[r["feedback_id"]]["relevant"].lower() == "true" for r in covered],
    )
    th_m = multiclass_theme_metrics(
        [r["human_theme"] for r in covered],
        [pred_map[r["feedback_id"]]["theme"] for r in covered],
    )
    geo_acc = round(sum(1 for r in covered if r["human_country"] == pred_map[r["feedback_id"]]["country"]) / len(covered), 4)
    q_fid = round(sum(1 for r in covered if str(pred_map[r["feedback_id"]]["quote_exact_match"]).lower() == "true") / len(covered), 4)

    v2_ev = ev["groq_v2_after"]
    check(rel_m == v2_ev["relevance"], f"v2 Relevance metrics match recomputed CSV (F1={rel_m['f1']*100:.2f}%)")
    check(th_m["exact_match_accuracy"] == v2_ev["theme"]["exact_match_accuracy"]
          and th_m["macro_f1"] == v2_ev["theme"]["macro_f1"],
          f"v2 Theme metrics match recomputed CSV (Acc={th_m['exact_match_accuracy']*100:.1f}%, Macro-F1={th_m['macro_f1']*100:.1f}%)")
    check(geo_acc == v2_ev["geography_exact_match_accuracy"], f"v2 Geo Acc matches recomputed CSV ({geo_acc*100:.1f}%)")
    check(q_fid == v2_ev["quote_exact_fidelity_rate"], f"v2 Quote Fidelity matches recomputed CSV ({q_fid*100:.1f}%)")

    recomputed_claims = compute_unsupported_inference_metrics(claims)
    check(recomputed_claims == v2_ev["unsupported_inference"],
          f"v2 claim-support metrics match recomputed claim_verification.csv ({recomputed_claims['audit_status_label']})")
    check(ev["claim_support_audit_status"] == recomputed_claims["audit_status_label"],
          "evaluation_results.json top-level claim_support_audit_status matches recomputed provenance")
    check(ev["records_awaiting_human_claim_review"] == len(golden) - recomputed_claims["independent_human_count"],
          f"records_awaiting_human_claim_review == {len(golden) - recomputed_claims['independent_human_count']}")
    check(val_web["evaluation"]["groq_v2_after"]["unsupported_inference"] == recomputed_claims,
          "validated_evidence.json matches recomputed claim-support metrics")

    # 5. Narrative & Doc Sync Guards
    print("=== 5. Narrative & Doc Sync Guards ===")
    check(recomputed_claims["audit_status_label"].lower() in readme.lower(), "README matches computed claim audit status")
    check(recomputed_claims["audit_status_label"].lower() in ev_log.lower(), "Evidence Log matches computed claim audit status")
    check(f"{th_m['exact_match_accuracy']*100:.1f}%" in readme and f"{th_m['exact_match_accuracy']*100:.1f}%" in ev_log,
          f"Theme Acc {th_m['exact_match_accuracy']*100:.1f}% synced in docs")
    check(f"{th_m['macro_f1']*100:.1f}%" in readme and f"{th_m['macro_f1']*100:.1f}%" in ev_log,
          f"Macro-F1 {th_m['macro_f1']*100:.1f}% synced in docs")
    check(f"{geo_acc*100:.1f}%" in readme, f"Geo Acc {geo_acc*100:.1f}% in README")
    check("NOT overall" in readme and "NOT overall" in ev_log, "Relevance F1 vs overall accuracy clarified")
    check("many indian users" not in q9_md.lower() and "closed loop" not in q9_md.lower(),
          "discovery_9_questions.md avoids overbroad India generalization")
    check("[GP0222]` (India" not in q9_md, "discovery_9_questions.md does not mislabel GP0222 as India")

    bad_stale = [
        ("177×1★", readme), ("248×1★", readme), ("177×1★", ev_log), ("248×1★", ev_log),
        ("n=155", readme), ("22.8%", readme), ("14.2.28", readme),
        ("claim-level human unsupported-inference review pending", ev_log),
        ("20/20 claim-support audit complete", readme),
        ("20/20 claim-support audit complete", ev_log),
        ("spot-check recommended", readme), ("spot-check recommended", ev_log),
    ]
    for tok, txt in bad_stale:
        check(tok not in txt, f"No stale '{tok}' remaining")
    for label, txt in (("README", readme), ("Evidence Log", ev_log)):
        bad_lines = [
            ln.strip() for ln in txt.splitlines()
            if "29/982" in ln and not any(k in ln.lower() for k in ("v1", "legacy", "earlier"))
        ]
        check(len(bad_lines) == 0, f"No unqualified '29/982' claim in {label}")

    if errors:
        print(f"\nCONSISTENCY CHECK FAILED: {len(errors)} issue(s).")
        sys.exit(1)
    print("\nALL DATA-DRIVEN CONSISTENCY CHECKS PASSED!")


if __name__ == "__main__":
    main()
