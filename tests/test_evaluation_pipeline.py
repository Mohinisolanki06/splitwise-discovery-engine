"""Automated unit tests for theme taxonomy, geography rules, unsupported inference, quote fidelity & evaluation."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

from evaluate import binary_metrics, evaluate_predictions, multiclass_theme_metrics
from taxonomy import (
    ALLOWED_GEOGRAPHIES,
    check_quote_fidelity,
    classify_geography_strict,
    compute_confusion_matrix,
    compute_unsupported_inference_metrics,
    normalize_theme,
)


class TestGeographyClassification(unittest.TestCase):
    def test_explicit_india_signals(self):
        label, ev = classify_geography_strict("It says 2700 but I calculate 2300 rs")
        self.assertEqual(label, "India")
        self.assertIn("rs", ev.lower())

        label2, _ = classify_geography_strict("Why no PhonePe or UPI payment option?")
        self.assertEqual(label2, "India")

        label3, _ = classify_geography_strict("Used this on our Goa trip with friends.")
        self.assertEqual(label3, "India")

        label4, _ = classify_geography_strict("Paid ₹999 annual subscription.")
        self.assertEqual(label4, "India")

    def test_explicit_global_signals(self):
        label, _ = classify_geography_strict("Got a $250 Venmo payment from my roommate.")
        self.assertEqual(label, "Global/other")

        label2, _ = classify_geography_strict("Travelling to Frankfurt with EUR charges.")
        self.assertEqual(label2, "Global/other")

    def test_never_infer_from_name_or_language_alone(self):
        # Person's name alone
        label_name, _ = classify_geography_strict("Abhinav: moving to another split app due to fee")
        self.assertEqual(label_name, "Unknown")

        # Hindi / Hinglish slang alone (no India currency/city/exclusive app)
        label_lang, _ = classify_geography_strict("bhai saab, make it simple, divide by number of people")
        self.assertEqual(label_lang, "Unknown")

        # English alone
        label_en, _ = classify_geography_strict("Great app for splitting dinner bills with roommates!")
        self.assertEqual(label_en, "Unknown")

    def test_ambiguous_multi_country_platforms_stay_unknown(self):
        label_gpay, ev = classify_geography_strict("Better to use the split feature in GPay.")
        self.assertEqual(label_gpay, "Unknown")
        self.assertIn("ambiguous", ev)

        label_pp, _ = classify_geography_strict("I settle via PayPal after trips.")
        self.assertEqual(label_pp, "Unknown")

    def test_conflicting_signals_stay_unknown(self):
        label, ev = classify_geography_strict("Converted ₹1000 to $12 USD while travelling.")
        self.assertEqual(label, "Unknown")
        self.assertIn("conflicting", ev)

    def test_empty_or_whitespace_is_unknown(self):
        self.assertEqual(classify_geography_strict("")[0], "Unknown")
        self.assertEqual(classify_geography_strict("   ")[0], "Unknown")


class TestThemeTaxonomyAndQuotes(unittest.TestCase):
    def test_normalize_theme_handles_empty_and_unknown(self):
        self.assertEqual(normalize_theme(""), "insufficient_evidence")
        self.assertEqual(normalize_theme(None), "insufficient_evidence")
        self.assertEqual(normalize_theme("paywall-limits"), "paywall_limits")
        self.assertEqual(normalize_theme("Balance Clarity"), "balance_clarity")
        self.assertEqual(normalize_theme("totally_invented_label"), "other")

    def test_quote_fidelity_rejects_ellipsis_stitching(self):
        src = "First sentence here. Middle sentence omitted by model. Final sentence here."
        self.assertTrue(check_quote_fidelity("Middle sentence omitted by model.", src))
        self.assertFalse(check_quote_fidelity("First sentence here. ... Final sentence here.", src))
        self.assertFalse(check_quote_fidelity("Paraphrased sentence not in source", src))
        self.assertFalse(check_quote_fidelity("", src))


class TestUnsupportedInferenceCalculation(unittest.TestCase):
    def test_no_human_reviews_returns_not_evaluated_not_zero(self):
        res = compute_unsupported_inference_metrics([])
        self.assertEqual(res["status"], "Not evaluated")
        self.assertIsNone(res["unsupported_inference_rate"])
        self.assertIsNone(res["partially_supported_rate"])
        self.assertEqual(res["total_evaluated"], 0)

    def test_blank_or_invalid_labels_ignored(self):
        rows = [{"support_label": ""}, {"support_label": "  "}, {"support_label": "invalid"}]
        res = compute_unsupported_inference_metrics(rows)
        self.assertEqual(res["status"], "Not evaluated")

    def test_formula_and_partial_separate(self):
        rows = [
            {"support_label": "supported"},
            {"support_label": "supported"},
            {"support_label": "partially_supported"},
            {"support_label": "unsupported"},
            {"support_label": "unable_to_determine"},
        ]
        res = compute_unsupported_inference_metrics(rows)
        self.assertEqual(res["status"], "Evaluated")
        self.assertEqual(res["total_evaluated"], 5)
        self.assertEqual(res["unsupported"], 1)
        self.assertEqual(res["partially_supported"], 1)
        self.assertEqual(res["unable_to_determine"], 1)
        self.assertAlmostEqual(res["unsupported_inference_rate"], 0.2, places=4)
        self.assertAlmostEqual(res["partially_supported_rate"], 0.2, places=4)

    def test_agent_assisted_provenance_flagged_as_human_pending(self):
        rows = [
            {"support_label": "supported", "reviewer_note": "[agent-assisted audit] ok"},
            {"support_label": "unsupported", "reviewer_note": "[agent-assisted audit] inflated"},
        ]
        res = compute_unsupported_inference_metrics(rows)
        self.assertEqual(res["review_provenance"], "agent_assisted")
        self.assertEqual(res["independent_human_review_status"], "pending")
        self.assertEqual(res["agent_assisted_count"], 2)
        self.assertEqual(res["independent_human_count"], 0)
        self.assertEqual(
            res["audit_status_label"],
            "Agent-assisted review completed; independent human review pending",
        )

        mixed_rows = [
            {"support_label": "supported", "reviewer_note": "[agent-assisted audit] ok"},
            {"support_label": "supported", "reviewer_note": "Checked manually against source"},
        ]
        mixed = compute_unsupported_inference_metrics(mixed_rows)
        self.assertEqual(mixed["review_provenance"], "mixed")
        self.assertEqual(mixed["independent_human_review_status"], "pending")
        self.assertEqual(mixed["agent_assisted_count"], 1)
        self.assertEqual(mixed["independent_human_count"], 1)

    def test_deterministic_unsupported_inference_screen(self):
        from check_unsupported_inference import inspect_extraction_record, run_check
        import tempfile

        # Catches bare question inflated to high severity (like AS0075)
        q_flags = inspect_extraction_record(
            {"problem_present": "true", "severity": "high", "root_cause_status": "inferred", "country": "India", "evidence_quote": "Why no UPI, credit card option to pay it"},
            "Why no UPI, credit card option to pay it",
        )
        rules = {f["rule"] for f in q_flags}
        self.assertIn("bare_question_inflated_to_problem", rules)

        # Catches hedged source labelled directly_stated (like GP0208)
        h_flags = inspect_extraction_record(
            {"problem_present": "true", "severity": "high", "root_cause_status": "directly_stated", "country": "Unknown", "evidence_quote": "I think there might be a bug"},
            "I think there might be a bug in the app.",
        )
        self.assertIn("hedged_source_labelled_directly_stated", {f["rule"] for f in h_flags})

        # Empty input returns Not evaluated (NEVER 0.0!)
        with tempfile.TemporaryDirectory() as td:
            ext = Path(td) / "ext.csv"
            cl = Path(td) / "cl.csv"
            ext.write_text("feedback_id,problem_present\n", encoding="utf-8")
            cl.write_text("feedback_id,title,review_text_clean\n", encoding="utf-8")
            empty_res = run_check(ext, cl)
            self.assertEqual(empty_res["status"], "Not evaluated")
            self.assertIsNone(empty_res["flagged_rate"])


class TestEvaluationMetricsAndPendingState(unittest.TestCase):
    def test_empty_dataset_and_missing_predictions(self):
        self.assertIsNone(binary_metrics([], [])["f1"])
        self.assertIsNone(multiclass_theme_metrics([], [])["macro_f1"])
        ev = evaluate_predictions(
            [{"feedback_id": "X1", "human_relevant": "true", "human_theme": "usability", "human_country": "Unknown"}],
            {},
            label="Pending run",
            model_name="none",
            prompt_version="v2.0",
        )
        self.assertEqual(ev["status"], "Not evaluated")
        self.assertEqual(ev["golden_covered"], 0)

    def test_macro_precision_recall_f1_exact(self):
        y_true = ["a", "a", "b", "b"]
        y_pred = ["a", "b", "b", "b"]
        # class a: TP=1 FP=0 FN=1 -> P=1.0 R=0.5 F1=0.6667
        # class b: TP=2 FP=1 FN=0 -> P=0.6667 R=1.0 F1=0.8
        m = multiclass_theme_metrics(y_true, y_pred)
        self.assertAlmostEqual(m["exact_match_accuracy"], 0.75, places=4)
        self.assertAlmostEqual(m["macro_precision"], (1.0 + 2 / 3) / 2, places=4)
        self.assertAlmostEqual(m["macro_recall"], (0.5 + 1.0) / 2, places=4)
        self.assertAlmostEqual(m["macro_f1"], (2 / 3 + 0.8) / 2, places=4)

    def test_geography_confusion_matrix_dense(self):
        cm = compute_confusion_matrix(
            ["India", "Unknown", "Global/other"],
            ["Unknown", "Unknown", "Global/other"],
            ALLOWED_GEOGRAPHIES,
        )
        self.assertEqual(cm["India"]["Unknown"], 1)
        self.assertEqual(cm["India"]["India"], 0)
        self.assertEqual(cm["Unknown"]["Unknown"], 1)
        self.assertEqual(cm["Global/other"]["Global/other"], 1)
        self.assertEqual(set(cm.keys()), set(ALLOWED_GEOGRAPHIES))

    def test_pending_claim_review_shows_not_evaluated(self):
        gold = [
            {"feedback_id": "T1", "human_relevant": "true", "human_theme": "paywall_limits", "human_country": "Unknown"}
        ]
        preds = {
            "T1": {"relevant": "true", "theme": "paywall_limits", "country": "Unknown", "quote_exact_match": "True"}
        }
        ev = evaluate_predictions(
            gold, preds,
            label="Test",
            model_name="test-model",
            prompt_version="v2.0",
            claim_reviews=[],
        )
        self.assertEqual(ev["unsupported_inference"]["status"], "Not evaluated")
        self.assertIsNone(ev["unsupported_inference"]["unsupported_inference_rate"])


class TestCoordinationPaywallExclusion(unittest.TestCase):
    def test_no_paywall_records_leak_into_coordination(self):
        import json
        root = Path(__file__).resolve().parent.parent
        dash = json.loads((root / "web/src/data/dashboard_data.json").read_text(encoding="utf-8"))
        opp = json.loads((root / "outputs/opportunity_report.json").read_text(encoding="utf-8"))

        coord_ids = {r["id"] for r in dash["records"] if "coordination" in r.get("rule_keyword_themes", r["themes"])}
        paywall_ids = {r["id"] for r in dash["records"] if "paywall_limits" in r.get("rule_keyword_themes", r["themes"])}
        self.assertEqual(coord_ids & paywall_ids, set(), "paywall_limits IDs must not appear in coordination")
        coord_llm_ids = {r["id"] for r in dash["records"] if "coordination" in r["themes"]}
        paywall_llm_ids = {r["id"] for r in dash["records"] if "paywall_limits" in r["themes"]}
        self.assertEqual(coord_llm_ids & paywall_llm_ids, set(), "LLM paywall_limits IDs must not overlap LLM coordination")
        for known_noise in ("GP0047", "GP0060", "GP0097", "GP0287", "AS0321"):
            self.assertNotIn(known_noise, coord_ids, f"{known_noise} is paywall/billing noise")
            self.assertNotIn(known_noise, coord_llm_ids, f"{known_noise} is paywall/billing noise in LLM output")

        coord_opp = next(o for o in opp["opportunities"] if o["theme_key"] == "coordination")
        self.assertEqual(coord_opp["keyword_clean_unique_ids"], len(coord_ids))
        self.assertEqual(coord_opp["groq_v2_ai_hits"], len(coord_llm_ids))
        self.assertEqual(coord_opp["keyword_denominator"], len(dash["records"]))

    def test_geography_cohorts_partition_corpus_without_discarding(self):
        import json
        root = Path(__file__).resolve().parent.parent
        dash = json.loads((root / "web/src/data/dashboard_data.json").read_text(encoding="utf-8"))
        geo = json.loads((root / "outputs/geography_stratified_report.json").read_text(encoding="utf-8"))

        total = len(dash["records"])
        in_n = sum(1 for r in dash["records"] if r["country"] == "India")
        gl_n = sum(1 for r in dash["records"] if r["country"] == "Global/other")
        un_n = sum(1 for r in dash["records"] if r["country"] == "Unknown")
        self.assertEqual(in_n + gl_n + un_n, total)
        self.assertEqual(geo["records_discarded"], 0)
        self.assertEqual(geo["cohorts"]["India"]["count"], in_n)
        self.assertEqual(geo["cohorts"]["Global/other"]["count"], gl_n)
        self.assertEqual(geo["cohorts"]["Unknown"]["count"], un_n)
        self.assertEqual(dash["totals"]["geo_india"], in_n)
        self.assertEqual(dash["totals"]["geo_global"], gl_n)
        self.assertEqual(dash["totals"]["geo_unknown"], un_n)

    def test_opportunity_rubric_provenance_evidence_and_sensitivity(self):
        import json
        root = Path(__file__).resolve().parent.parent
        opp = json.loads((root / "outputs/opportunity_report.json").read_text(encoding="utf-8"))
        web_opp = json.loads((root / "web/src/data/opportunity_report.json").read_text(encoding="utf-8"))
        self.assertEqual(opp, web_opp, "web copy must match outputs/opportunity_report.json")
        self.assertIn("scoring_provenance", opp)
        self.assertIn("not objectively measured", opp["scoring_provenance"]["score_interpretation"].lower())
        for dim in ("F", "S", "M", "C", "E"):
            self.assertEqual(set(opp["scoring_rubric"][dim]["levels"].keys()), {"1", "2", "3", "4", "5"})
        for item in opp["opportunities"]:
            sj = item["score_justifications"]
            for dim in ("F", "S", "M", "C", "E"):
                self.assertIn(dim, sj)
                self.assertGreater(len(sj[dim]["evidence_ids"]), 0)
                self.assertGreater(len(sj[dim]["reason"]), 15)
            for dim in ("S", "M", "C", "E"):
                self.assertIn("JUDGEMENT", sj[dim]["judgement_label"])
            self.assertEqual(item["F_basis"], "programmatic_precision_adjusted_llm")
            expected_adj = round(item["groq_v2_ai_hits"] * item["groq_v2_measured_precision"], 2)
            self.assertAlmostEqual(item["groq_v2_adjusted_hits"], expected_adj, places=2)
        sens = opp["sensitivity_analysis"]
        self.assertEqual(len(sens["scenarios"]), 6)
        self.assertFalse(sens["top_1_consistent_across_all"])
        self.assertEqual(sens["unique_top_1_ids"], ["OPP1", "OPP4"])
        self.assertEqual(sens["score_perturbation_oat"]["total_tests"], 61)
        self.assertTrue(sens["score_perturbation_oat"]["top_1_changes"])
        self.assertEqual(sens["score_perturbation_pairwise"]["total_tests"], 120)
        self.assertTrue(sens["score_perturbation_pairwise"]["top_1_changes"])
        self.assertIn("OPP1", sens["plain_verdict"])
        self.assertEqual(opp["denominator_groq_v2"], 954)

    def test_clean_pipeline_fresh_clone_fallback_and_env_example(self):
        import tempfile
        from clean import resolve_input_path
        root = Path(__file__).resolve().parent.parent
        env_ex = root / ".env.example"
        self.assertTrue(env_ex.exists(), "Root .env.example must exist")
        env_text = env_ex.read_text(encoding="utf-8")
        self.assertIn("GROQ_API_KEY=", env_text)
        self.assertNotIn("gsk_", env_text)

        with tempfile.TemporaryDirectory() as td:
            missing_raw = Path(td) / "all_raw_feedback.csv"
            fb = Path(td) / "cleaned_feedback.csv"
            fb.write_text("feedback_id,review_text_clean\nX1,hello world\n", encoding="utf-8")
            chosen, mode = resolve_input_path(None, raw_path=missing_raw, fallback_path=fb)
            self.assertEqual(chosen, fb)
            self.assertEqual(mode, "committed_redacted_fallback")

    def test_cleaned_feedback_matches_v2_geography_everywhere(self):
        import csv
        import json
        from collections import Counter
        root = Path(__file__).resolve().parent.parent
        with (root / "data/cleaned/cleaned_feedback.csv").open(encoding="utf-8") as f:
            cl_rows = list(csv.DictReader(f))
        cl_rep = json.loads((root / "data/cleaned/cleaning_report.json").read_text(encoding="utf-8"))
        dash = json.loads((root / "web/src/data/dashboard_data.json").read_text(encoding="utf-8"))
        geo = json.loads((root / "outputs/geography_stratified_report.json").read_text(encoding="utf-8"))

        cl_geo = Counter(r["country"] for r in cl_rows)
        dash_geo = Counter(r["country"] for r in dash["records"])
        self.assertEqual(cl_geo, dash_geo, "cleaned_feedback.csv and dashboard_data.json geography must match")
        self.assertEqual(cl_rep["by_country"], dict(cl_geo))
        self.assertEqual(cl_rep["geography_rules_version"], "2.0-strict")
        self.assertEqual(cl_geo["India"], geo["cohorts"]["India"]["count"])
        self.assertEqual(cl_geo["Global/other"], geo["cohorts"]["Global/other"]["count"])
        self.assertEqual(cl_geo["Unknown"], geo["cohorts"]["Unknown"]["count"])


if __name__ == "__main__":
    unittest.main()
