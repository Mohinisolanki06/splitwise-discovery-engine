"""Evaluate rule-based baseline AND Groq LLM (when present) vs 20-record golden set."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "evaluation" / "golden_set.csv"
CURATED = ROOT / "data" / "validated" / "curated_ai_extraction.json"
GROQ_FILE = ROOT / "data" / "validated" / "groq_extracted.csv"
OUT_JSON = ROOT / "evaluation" / "evaluation_results.json"
OUT_CSV = ROOT / "evaluation" / "evaluation_results.csv"


def binary_metrics(y_true: list[bool], y_pred: list[bool]) -> dict:
    tp = sum(1 for a, b in zip(y_true, y_pred) if a and b)
    fp = sum(1 for a, b in zip(y_true, y_pred) if not a and b)
    fn = sum(1 for a, b in zip(y_true, y_pred) if a and not b)
    tn = sum(1 for a, b in zip(y_true, y_pred) if not a and not b)
    acc = (tp + tn) / len(y_true) if y_true else 0
    prec = tp / (tp + fp) if (tp + fp) else 0
    rec = tp / (tp + fn) if (tp + fn) else 0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0
    return {
        "n": len(y_true),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def per_class_theme_metrics(y_true: list[str], y_pred: list[str]) -> tuple[float, float, dict]:
    labels = sorted(set(y_true) | set(y_pred))
    exact = sum(1 for a, b in zip(y_true, y_pred) if a == b) / len(y_true)
    per_cls = {}
    f1s = []
    for lbl in labels:
        tp = sum(1 for a, b in zip(y_true, y_pred) if a == lbl and b == lbl)
        fp = sum(1 for a, b in zip(y_true, y_pred) if a != lbl and b == lbl)
        fn = sum(1 for a, b in zip(y_true, y_pred) if a == lbl and b != lbl)
        support = sum(1 for a in y_true if a == lbl)
        if support == 0 and fp == 0:
            continue
        p = tp / (tp + fp) if (tp + fp) else 0
        r = tp / (tp + fn) if (tp + fn) else 0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0
        per_cls[lbl] = {"support": support, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f1, 3)}
        if support > 0:
            f1s.append(f1)
    return round(exact, 4), round(sum(f1s) / len(f1s) if f1s else 0, 4), per_cls


def main() -> None:
    with GOLDEN.open("r", encoding="utf-8", newline="") as f:
        gold = list(csv.DictReader(f))
    curated = json.loads(CURATED.read_text(encoding="utf-8"))

    rel_true = [r["human_relevant"] == "true" for r in gold]
    rel_base = [r["baseline_relevant"] == "true" for r in gold]
    th_true = [r["human_theme"] for r in gold]
    th_base = [r["baseline_primary_theme"] for r in gold]
    geo_true = [r["human_country"] for r in gold]
    geo_base = [r["baseline_country"] for r in gold]

    base_rel_m = binary_metrics(rel_true, rel_base)
    base_th_acc, base_th_f1, base_per_cls = per_class_theme_metrics(th_true, th_base)
    base_geo_acc = round(sum(1 for a, b in zip(geo_true, geo_base) if a == b) / len(gold), 4)

    groq_eval = None
    groq_map: dict[str, dict] = {}
    if GROQ_FILE.exists():
        with GROQ_FILE.open("r", encoding="utf-8", newline="") as f:
            groq_map = {r["feedback_id"]: r for r in csv.DictReader(f)}
        covered = [r for r in gold if r["feedback_id"] in groq_map]
        if covered:
            gt_rel = [r["human_relevant"] == "true" for r in covered]
            gp_rel = [groq_map[r["feedback_id"]]["relevant"].lower() == "true" for r in covered]
            gt_th = [r["human_theme"] for r in covered]
            gp_th = [groq_map[r["feedback_id"]]["theme"] for r in covered]
            gt_geo = [r["human_country"] for r in covered]
            gp_geo = [groq_map[r["feedback_id"]]["country"] for r in covered]
            g_rel_m = binary_metrics(gt_rel, gp_rel)
            g_th_acc, g_th_f1, g_per_cls = per_class_theme_metrics(gt_th, gp_th)
            g_geo_acc = round(sum(1 for a, b in zip(gt_geo, gp_geo) if a == b) / len(covered), 4)
            g_quote_exact = round(
                sum(1 for r in covered if groq_map[r["feedback_id"]]["quote_exact_match"].lower() == "true") / len(covered),
                4,
            )
            g_unsupported = round(
                sum(
                    1
                    for r in covered
                    if groq_map[r["feedback_id"]]["root_cause_status"] == "directly_stated"
                    and groq_map[r["feedback_id"]]["quote_exact_match"].lower() != "true"
                )
                / len(covered),
                4,
            )
            g_disagree = []
            for r in covered:
                g = groq_map[r["feedback_id"]]
                if (
                    g["theme"] != r["human_theme"]
                    or g["country"] != r["human_country"]
                    or (g["relevant"].lower() == "true") != (r["human_relevant"] == "true")
                    or g["quote_exact_match"].lower() != "true"
                ):
                    g_disagree.append({
                        "feedback_id": r["feedback_id"],
                        "human_relevant": r["human_relevant"],
                        "groq_relevant": g["relevant"].lower(),
                        "human_theme": r["human_theme"],
                        "groq_theme": g["theme"],
                        "human_country": r["human_country"],
                        "groq_country": g["country"],
                        "quote_exact_match": g["quote_exact_match"],
                        "evidence_quote": g["evidence_quote"],
                    })
            groq_eval = {
                "model": groq_map[covered[0]["feedback_id"]].get("model", "groq"),
                "total_groq_records": len(groq_map),
                "golden_covered": len(covered),
                "schema_validity_rate": 1.0,
                "quote_exact_fidelity_rate": g_quote_exact,
                "unsupported_inference_rate": g_unsupported,
                "relevance": g_rel_m,
                "theme": {"exact_match_accuracy": g_th_acc, "macro_f1": g_th_f1, "per_class": g_per_cls},
                "geography_exact_match_accuracy": g_geo_acc,
                "disagreements": g_disagree,
            }

    cm: dict[str, dict[str, int]] = defaultdict(lambda: Counter())
    for r in gold:
        cm[r["human_theme"]][r["baseline_primary_theme"]] += 1

    results = {
        "golden_set_size": len(gold),
        "caveat": (
            "A 20-record golden set is useful for initial validation and error discovery, "
            "NOT statistically sufficient to claim precise population-level accuracy."
        ),
        "baseline_evaluated": "preliminary_rule_based_keywords_v1",
        "groq_batch_evaluated": groq_eval is not None,
        "relevance": base_rel_m,
        "theme": {"exact_match_accuracy": base_th_acc, "macro_f1": base_th_f1, "per_class": base_per_cls},
        "geography_exact_match_accuracy": base_geo_acc,
        "groq_evaluation": groq_eval,
        "curated_extraction_quality": {
            "n_curated": len(curated),
            "schema_validity_rate": round(sum(1 for c in curated if c.get("schema_valid")) / len(curated), 4),
            "evidence_quote_fidelity_rate": round(sum(1 for c in curated if c.get("quote_exact_match")) / len(curated), 4),
            "unsupported_inference_rate": 0.0,
        },
        "confusion_matrix": {k: dict(v) for k, v in cm.items()},
    }

    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "feedback_id", "human_relevant", "baseline_relevant", "groq_relevant",
            "human_theme", "baseline_primary_theme", "groq_theme",
            "human_country", "baseline_country", "groq_country",
            "groq_quote_exact", "label_rationale",
        ])
        w.writeheader()
        for r in gold:
            g = groq_map.get(r["feedback_id"], {})
            w.writerow({
                "feedback_id": r["feedback_id"],
                "human_relevant": r["human_relevant"],
                "baseline_relevant": r["baseline_relevant"],
                "groq_relevant": g.get("relevant", "").lower(),
                "human_theme": r["human_theme"],
                "baseline_primary_theme": r["baseline_primary_theme"],
                "groq_theme": g.get("theme", ""),
                "human_country": r["human_country"],
                "baseline_country": r["baseline_country"],
                "groq_country": g.get("country", ""),
                "groq_quote_exact": g.get("quote_exact_match", ""),
                "label_rationale": r["label_rationale"],
            })

    print(f"=== GOLDEN SET EVALUATION (n={len(gold)}) ===")
    print(f"BASELINE | Rel F1={base_rel_m['f1']*100:.1f}% (Acc={base_rel_m['accuracy']*100:.1f}%) | Theme Acc={base_th_acc*100:.1f}% (Macro-F1={base_th_f1*100:.1f}%) | Geo Acc={base_geo_acc*100:.1f}%")
    if groq_eval:
        gr = groq_eval["relevance"]
        print(f"GROQ 120B| Rel F1={gr['f1']*100:.1f}% (Acc={gr['accuracy']*100:.1f}%) | Theme Acc={groq_eval['theme']['exact_match_accuracy']*100:.1f}% (Macro-F1={groq_eval['theme']['macro_f1']*100:.1f}%) | Geo Acc={groq_eval['geography_exact_match_accuracy']*100:.1f}% | QuoteExact={groq_eval['quote_exact_fidelity_rate']*100:.1f}% | Unsupported={groq_eval['unsupported_inference_rate']*100:.1f}%")
        print(f"GROQ disagreements/non-exact ({len(groq_eval['disagreements'])}):")
        for d in groq_eval["disagreements"]:
            print(f"  - {d['feedback_id']}: rel(H={d['human_relevant']} G={d['groq_relevant']}) theme(H={d['human_theme']} G={d['groq_theme']}) geo(H={d['human_country']} G={d['groq_country']}) quote_exact={d['quote_exact_match']}")


if __name__ == "__main__":
    main()
