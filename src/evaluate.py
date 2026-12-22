"""Module 6 (v2.0): Honest, comprehensive AI evaluation pipeline.

Computes:
- Relevance Accuracy, Precision, Recall, F1 (with TP/FP/FN/TN)
- Theme Exact-Match Accuracy, Macro-Precision, Macro-Recall, Macro-F1 & Confusion Matrix
- Geography Accuracy & dense 3x3 Confusion Matrix (India / Global/other / Unknown)
- Quote Fidelity (continuous exact substring match — rejects '...' stitching)
- Schema Validity (valid / total attempted from JSONL when present)
- TRUE Unsupported Inference Rate & Partially Supported Rate from human claim reviews
  in evaluation/claim_verification.csv — returns 'Not evaluated' (NEVER 0%!) when no
  human claim-support labels exist!
- Side-by-side comparison: Rule-Based Baseline vs Groq v1 vs Groq v2
- Records awaiting human review count
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import (
    ALLOWED_GEOGRAPHIES,
    DATASET_VERSION,
    GOLDEN_SET_VERSION,
    PROMPT_VERSION,
    TAXONOMY_VERSION,
    compute_confusion_matrix,
    compute_unsupported_inference_metrics,
)

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "evaluation" / "golden_set.csv"
CLAIM_VERIFY = ROOT / "evaluation" / "claim_verification.csv"
GROQ_V1_CSV = ROOT / "data" / "validated" / "groq_extracted_v1.csv"
GROQ_V2_CSV = ROOT / "data" / "validated" / "groq_extracted_v2.csv"
GROQ_V2_JSONL = ROOT / "data" / "validated" / "groq_extracted_v2.jsonl"
OUT_JSON = ROOT / "evaluation" / "evaluation_results.json"
OUT_CSV = ROOT / "evaluation" / "evaluation_results.csv"


def binary_metrics(y_true: list[bool], y_pred: list[bool]) -> dict:
    if not y_true:
        return {"n": 0, "tp": 0, "fp": 0, "fn": 0, "tn": 0, "accuracy": None, "precision": None, "recall": None, "f1": None}
    tp = sum(1 for a, b in zip(y_true, y_pred) if a and b)
    fp = sum(1 for a, b in zip(y_true, y_pred) if not a and b)
    fn = sum(1 for a, b in zip(y_true, y_pred) if a and not b)
    tn = sum(1 for a, b in zip(y_true, y_pred) if not a and not b)
    acc = (tp + tn) / len(y_true)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "n": len(y_true),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def multiclass_theme_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    if not y_true:
        return {
            "exact_match_accuracy": None,
            "macro_precision": None,
            "macro_recall": None,
            "macro_f1": None,
            "per_class": {},
        }
    labels = sorted(set(y_true) | set(y_pred))
    exact = sum(1 for a, b in zip(y_true, y_pred) if a == b) / len(y_true)
    per_cls = {}
    precs, recs, f1s = [], [], []
    for lbl in labels:
        tp = sum(1 for a, b in zip(y_true, y_pred) if a == lbl and b == lbl)
        fp = sum(1 for a, b in zip(y_true, y_pred) if a != lbl and b == lbl)
        fn = sum(1 for a, b in zip(y_true, y_pred) if a == lbl and b != lbl)
        support = sum(1 for a in y_true if a == lbl)
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        per_cls[lbl] = {
            "support": support,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
        }
        # Macro average over ground-truth classes present in golden set (standard definition)
        if support > 0:
            precs.append(p)
            recs.append(r)
            f1s.append(f1)
    denom = len(f1s) or 1
    return {
        "exact_match_accuracy": round(exact, 4),
        "macro_precision": round(sum(precs) / denom, 4),
        "macro_recall": round(sum(recs) / denom, 4),
        "macro_f1": round(sum(f1s) / denom, 4),
        "per_class": per_cls,
    }


def evaluate_predictions(
    gold: list[dict],
    pred_map: dict[str, dict],
    *,
    label: str,
    model_name: str,
    prompt_version: str,
    schema_validity_rate: float | None = None,
    quote_key: str | None = "quote_exact_match",
    rel_key: str = "relevant",
    theme_key: str = "theme",
    geo_key: str = "country",
    claim_reviews: list[dict] | None = None,
) -> dict:
    covered = [r for r in gold if r["feedback_id"] in pred_map]
    if not covered:
        return {"label": label, "status": "Not evaluated", "golden_covered": 0}

    y_rel_t = [str(r.get("human_relevant", "")).lower() == "true" for r in covered]
    y_rel_p = [str(pred_map[r["feedback_id"]].get(rel_key, "")).lower() == "true" for r in covered]
    y_th_t = [r.get("human_theme", "") for r in covered]
    y_th_p = [pred_map[r["feedback_id"]].get(theme_key, "") for r in covered]
    y_geo_t = [r.get("human_country", "Unknown") for r in covered]
    y_geo_p = [pred_map[r["feedback_id"]].get(geo_key, "Unknown") for r in covered]

    rel_m = binary_metrics(y_rel_t, y_rel_p)
    th_m = multiclass_theme_metrics(y_th_t, y_th_p)
    geo_acc = round(sum(1 for a, b in zip(y_geo_t, y_geo_p) if a == b) / len(covered), 4)
    geo_cm = compute_confusion_matrix(y_geo_t, y_geo_p, ALLOWED_GEOGRAPHIES)

    if quote_key:
        quote_exact_n = sum(
            1 for r in covered if str(pred_map[r["feedback_id"]].get(quote_key, "")).lower() == "true"
        )
        quote_fidelity = round(quote_exact_n / len(covered), 4)
    else:
        quote_fidelity = None

    # Genuine human claim-level verification ONLY — never proxied from quote matching!
    matched_reviews = [
        cv for cv in (claim_reviews or [])
        if cv.get("prompt_version") == prompt_version or prompt_version == "human_curated"
    ]
    unsupported_metrics = compute_unsupported_inference_metrics(matched_reviews)

    disagreements = []
    for r in covered:
        p = pred_map[r["feedback_id"]]
        p_rel = str(p.get(rel_key, "")).lower()
        p_th = p.get(theme_key, "")
        p_geo = p.get(geo_key, "Unknown")
        q_ok = str(p.get(quote_key, "true")).lower() if quote_key else "n/a"
        if p_rel != str(r.get("human_relevant", "")).lower() or p_th != r.get("human_theme") or p_geo != r.get("human_country") or (quote_key and q_ok != "true"):
            disagreements.append({
                "feedback_id": r["feedback_id"],
                "human_relevant": r.get("human_relevant", ""),
                "pred_relevant": p_rel,
                "human_theme": r.get("human_theme", ""),
                "pred_theme": p_th,
                "human_country": r.get("human_country", "Unknown"),
                "pred_country": p_geo,
                "geography_evidence": p.get("geography_evidence", ""),
                "quote_exact_match": q_ok,
                "evidence_quote": p.get("evidence_quote", ""),
                "confidence": p.get("confidence", ""),
                "label_rationale": r.get("label_rationale", ""),
            })

    return {
        "label": label,
        "status": "Evaluated",
        "model": model_name,
        "prompt_version": prompt_version,
        "golden_covered": len(covered),
        "schema_validity_rate": schema_validity_rate,
        "quote_exact_fidelity_rate": quote_fidelity,
        "unsupported_inference": unsupported_metrics,
        "relevance": rel_m,
        "theme": th_m,
        "geography_exact_match_accuracy": geo_acc,
        "geography_confusion_matrix": geo_cm,
        "disagreements_count": len(disagreements),
        "disagreements": disagreements,
    }


def load_csv_map(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as f:
        return {r["feedback_id"]: r for r in csv.DictReader(f) if r.get("feedback_id")}


def compute_jsonl_schema_rate(path: Path) -> float | None:
    if not path.exists():
        return None
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return None
    valid = sum(1 for ln in lines if json.loads(ln).get("schema_valid"))
    return round(valid / len(lines), 4)


def main() -> None:
    today = dt.date.today().isoformat()
    with GOLDEN.open("r", encoding="utf-8", newline="") as f:
        gold = [r for r in csv.DictReader(f) if r.get("feedback_id")]

    claim_reviews: list[dict] = []
    if CLAIM_VERIFY.exists():
        with CLAIM_VERIFY.open("r", encoding="utf-8", newline="") as f:
            claim_reviews = list(csv.DictReader(f))

    # Build baseline map straight from frozen golden_set columns
    base_map = {
        r["feedback_id"]: {
            "relevant": r["baseline_relevant"],
            "theme": r["baseline_primary_theme"],
            "country": r["baseline_country"],
        }
        for r in gold
    }

    baseline_eval = evaluate_predictions(
        gold, base_map,
        label="Rule-Based Keyword Baseline",
        model_name="regex-keywords-v1",
        prompt_version="baseline-v1",
        schema_validity_rate=1.0,
        quote_key=None,
        claim_reviews=[],
    )

    v1_map = load_csv_map(GROQ_V1_CSV)
    v1_eval = evaluate_predictions(
        gold, v1_map,
        label="Groq v1 (before fix)",
        model_name=next(iter(v1_map.values()), {}).get("model", "openai/gpt-oss-120b"),
        prompt_version="v1.0",
        schema_validity_rate=1.0 if v1_map else None,
        claim_reviews=claim_reviews,
    )

    v2_map = load_csv_map(GROQ_V2_CSV)
    v2_schema_rate = compute_jsonl_schema_rate(GROQ_V2_JSONL)
    v2_eval = evaluate_predictions(
        gold, v2_map,
        label="Groq v2 (after taxonomy & geo fix)",
        model_name=next(iter(v2_map.values()), {}).get("model", "openai/gpt-oss-120b"),
        prompt_version=PROMPT_VERSION,
        schema_validity_rate=v2_schema_rate,
        claim_reviews=claim_reviews,
    )

    valid_claim_rows = [
        r for r in claim_reviews
        if str(r.get("support_label", "")).strip().lower() in {
            "supported", "partially_supported", "unsupported", "unable_to_determine"
        }
    ]
    agent_assisted_claim_ids = {
        r.get("feedback_id") for r in valid_claim_rows
        if "[agent-assisted" in str(r.get("reviewer_note", "")).lower()
    }
    independent_human_claim_ids = {
        r.get("feedback_id") for r in valid_claim_rows
        if "[agent-assisted" not in str(r.get("reviewer_note", "")).lower()
    }
    awaiting_human_review = sum(1 for r in gold if r["feedback_id"] not in independent_human_claim_ids)
    agent_assisted_count = sum(1 for r in gold if r["feedback_id"] in agent_assisted_claim_ids)
    v2_audit_status_label = v2_eval.get("unsupported_inference", {}).get("audit_status_label", "Not evaluated")

    # Human-labelled count (golden set records with non-empty human_theme & human_relevant)
    human_labelled_count = sum(
        1 for r in gold if r.get("human_theme", "").strip() and r.get("human_relevant", "").strip()
    )

    # Mean model confidence (clearly distinguished from measured accuracy!)
    v2_confs = [
        float(v["confidence"]) for v in v2_map.values()
        if str(v.get("confidence", "")).replace(".", "", 1).isdigit()
    ]
    avg_v2_confidence = round(sum(v2_confs) / len(v2_confs), 4) if v2_confs else None

    results = {
        "evaluation_date": today,
        "dataset_version": DATASET_VERSION,
        "golden_set_version": GOLDEN_SET_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "prompt_version": PROMPT_VERSION,
        "golden_set_size": len(gold),
        "human_labelled_records": human_labelled_count,
        "claim_support_audit_status": v2_audit_status_label,
        "records_with_agent_assisted_claim_review": agent_assisted_count,
        "records_with_independent_human_claim_review": len(gold) - awaiting_human_review,
        "records_awaiting_human_claim_review": awaiting_human_review,
        "caveat": (
            "A 20-record golden set surfaces failure modes and validates pipeline design, "
            "NOT statistically sufficient to claim precise population-level accuracy."
        ),
        "unsupported_inference_methodology": (
            "Computed strictly from claim-support labels (Supported / Partially supported / "
            "Unsupported / Unable to determine) in evaluation/claim_verification.csv. "
            "Displays 'Not evaluated' when unreviewed — never a placeholder 0%. "
            "Records tagged [agent-assisted audit] are explicitly counted as agent-assisted; "
            "independent human review remains pending until a human removes that tag after verifying."
        ),
        "baseline_evaluation": baseline_eval,
        "groq_v1_before": v1_eval,
        "groq_v2_after": v2_eval,
        "model_reported_mean_confidence_v2": avg_v2_confidence,
        # Backwards-compatible summary pointers pointing to latest evaluated LLM run
        "relevance": v2_eval.get("relevance") if v2_eval["status"] == "Evaluated" else baseline_eval["relevance"],
        "theme": v2_eval.get("theme") if v2_eval["status"] == "Evaluated" else baseline_eval["theme"],
        "geography_exact_match_accuracy": (
            v2_eval.get("geography_exact_match_accuracy")
            if v2_eval["status"] == "Evaluated"
            else baseline_eval["geography_exact_match_accuracy"]
        ),
    }

    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Side-by-side CSV across all 3 systems
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "feedback_id", "human_relevant", "baseline_relevant", "v1_relevant", "v2_relevant",
            "human_theme", "baseline_theme", "v1_theme", "v2_theme",
            "human_country", "baseline_country", "v1_country", "v2_country",
            "v2_geo_evidence", "v2_quote_exact", "v2_confidence", "label_rationale",
        ])
        w.writeheader()
        for r in gold:
            fid = r["feedback_id"]
            g1 = v1_map.get(fid, {})
            g2 = v2_map.get(fid, {})
            w.writerow({
                "feedback_id": fid,
                "human_relevant": r["human_relevant"],
                "baseline_relevant": r["baseline_relevant"],
                "v1_relevant": str(g1.get("relevant", "")).lower(),
                "v2_relevant": str(g2.get("relevant", "")).lower(),
                "human_theme": r["human_theme"],
                "baseline_theme": r["baseline_primary_theme"],
                "v1_theme": g1.get("theme", ""),
                "v2_theme": g2.get("theme", ""),
                "human_country": r["human_country"],
                "baseline_country": r["baseline_country"],
                "v1_country": g1.get("country", ""),
                "v2_country": g2.get("country", ""),
                "v2_geo_evidence": g2.get("geography_evidence", ""),
                "v2_quote_exact": g2.get("quote_exact_match", ""),
                "v2_confidence": g2.get("confidence", ""),
                "label_rationale": r["label_rationale"],
            })

    def fmt(ev: dict) -> str:
        if ev["status"] != "Evaluated":
            return f"{ev['label']}: {ev['status']}"
        th = ev["theme"]
        ui = ev["unsupported_inference"]
        ui_str = ui["status"] if ui["status"] == "Not evaluated" else f"{ui['unsupported_inference_rate']*100:.1f}%"
        return (
            f"{ev['label']}: RelF1={ev['relevance']['f1']*100:.1f}% | "
            f"ThemeAcc={th['exact_match_accuracy']*100:.1f}% | "
            f"MacroP={th['macro_precision']*100:.1f}% MacroR={th['macro_recall']*100:.1f}% MacroF1={th['macro_f1']*100:.1f}% | "
            f"GeoAcc={ev['geography_exact_match_accuracy']*100:.1f}% | "
            f"QuoteExact={ev['quote_exact_fidelity_rate']*100:.1f}% if ev['quote_exact_fidelity_rate'] is not None else 'n/a' | "
            f"Unsupported={ui_str}"
        )

    print(f"=== EVALUATION REPORT ({today}) | golden={len(gold)} | awaiting_claim_review={awaiting_human_review} ===")
    for ev in (baseline_eval, v1_eval, v2_eval):
        if ev["status"] != "Evaluated":
            print(" ", ev["label"], "-> Not evaluated")
            continue
        th = ev["theme"]
        ui = ev["unsupported_inference"]
        ui_s = ui["status"] if ui["status"] == "Not evaluated" else f"{ui['unsupported_inference_rate']*100:.1f}% (n={ui['total_evaluated']})"
        qf = f"{ev['quote_exact_fidelity_rate']*100:.1f}%" if ev["quote_exact_fidelity_rate"] is not None else "n/a"
        print(
            f"  {ev['label']} | RelF1={ev['relevance']['f1']*100:.1f}% | "
            f"ThemeAcc={th['exact_match_accuracy']*100:.1f}% (MacroP={th['macro_precision']*100:.1f}%, MacroR={th['macro_recall']*100:.1f}%, MacroF1={th['macro_f1']*100:.1f}%) | "
            f"GeoAcc={ev['geography_exact_match_accuracy']*100:.1f}% | QuoteExact={qf} | Unsupported={ui_s}"
        )


if __name__ == "__main__":
    main()
