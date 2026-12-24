"""Benchmark any Groq model on the untouched frozen n=20 golden set with OTPM-safe batching.

Saves checkpointed outputs to `data/validated/groq_golden_<slug>.{jsonl,csv}` and writes
exact metrics (Relevance F1, Theme Acc, Macro-P/R/F1, per-class precision, Geo Acc, 3x3
confusion matrix, Quote Fidelity) to `evaluation/golden_benchmark_<slug>.json`.
Does NOT modify `evaluation/golden_set.csv`.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from evaluate import binary_metrics, multiclass_theme_metrics
from extract_problems import PROMPT_FILE, write_flat_csv
from extract_problems_batch import call_batch, parse_reset_seconds, validate_batch
from taxonomy import ALLOWED_GEOGRAPHIES

CLEAN_IN = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
GOLDEN_IN = ROOT / "evaluation" / "golden_set.csv"


def slugify(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", model.lower()).strip("_")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--max-tokens", type=int, default=950)
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("GROQ_API_KEY missing in .env")

    from groq import Groq

    client = Groq(api_key=api_key)
    system_prompt = PROMPT_FILE.read_text(encoding="utf-8")
    slug = slugify(args.model)

    out_jsonl = ROOT / "data" / "validated" / f"groq_golden_{slug}.jsonl"
    out_csv = ROOT / "data" / "validated" / f"groq_golden_{slug}.csv"
    out_eval = ROOT / "evaluation" / f"golden_benchmark_{slug}.json"

    with GOLDEN_IN.open("r", encoding="utf-8", newline="") as f:
        gold = list(csv.DictReader(f))
    gold_ids = {r["feedback_id"] for r in gold}
    with CLEAN_IN.open("r", encoding="utf-8", newline="") as f:
        g_rows = [r for r in csv.DictReader(f) if r["feedback_id"] in gold_ids]

    done_ids: set[str] = set()
    if out_jsonl.exists():
        for ln in out_jsonl.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    obj = json.loads(ln)
                    if obj.get("schema_valid"):
                        done_ids.add(obj["feedback_id"])
                except Exception:
                    continue

    queue = [r for r in g_rows if r["feedback_id"] not in done_ids]
    print(f"[GOLDEN BENCHMARK] model={args.model} | done={len(done_ids)}/{len(g_rows)} | todo={len(queue)} | batch={args.batch_size} | max_tok={args.max_tokens}", flush=True)

    batch_num = 0
    with out_jsonl.open("a", encoding="utf-8") as out_f:
        while queue:
            chunk = queue[: args.batch_size]
            items = [
                {
                    "feedback_id": r["feedback_id"],
                    "source": r["source"],
                    "text": f"{r['title']} {r['review_text_clean']}".strip(),
                }
                for r in chunk
            ]
            t0 = time.time()
            try:
                res, hdrs, toks = call_batch(client, args.model, system_prompt, items, max_tokens=args.max_tokens)
                valid_recs, failed_rows = validate_batch(res, chunk, args.model)
                for rec in valid_recs:
                    out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    done_ids.add(rec["feedback_id"])
                out_f.flush()
                queue = queue[len(chunk):] + failed_rows
                batch_num += 1
                rem_req = int(hdrs.get("x-ratelimit-remaining-requests", "99"))
                rem_tok = int(hdrs.get("x-ratelimit-remaining-tokens", "8000"))
                print(
                    f"  Batch {batch_num:2d} +{len(valid_recs)}/{len(chunk)} ({time.time()-t0:.1f}s, {toks} tok) "
                    f"| done={len(done_ids)}/{len(g_rows)} | rem_req={rem_req} rem_tok={rem_tok}",
                    flush=True,
                )
                if queue:
                    # Respect OTPM/TPM smoothly
                    wait_s = max(parse_reset_seconds(hdrs.get("x-ratelimit-reset-tokens")) + 2.0, 48.0 if "qwen" in args.model.lower() else 12.0)
                    time.sleep(min(wait_s, 62.0))
            except Exception as exc:
                msg = str(exc)
                low = msg.lower()
                if "requests per day" in low or "tokens per day" in low or "tpd" in low or "rpd" in low:
                    print(f"  [daily quota] {args.model} exhausted: {msg[:180]}", flush=True)
                    break
                if "429" in msg or "rate_limit" in low:
                    m_wait = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)\s*(ms|s)", msg, re.IGNORECASE)
                    wait_s = (float(m_wait.group(1)) / (1000.0 if m_wait.group(2).lower() == "ms" else 1.0)) + 3.0 if m_wait else 50.0
                    print(f"  [rate limit] sleeping {wait_s:.1f}s | {msg[:180]}", flush=True)
                    time.sleep(min(wait_s, 65.0))
                elif "connection" in low or "timeout" in low:
                    print(f"  [net-retry] sleeping 10s | {msg[:120]}", flush=True)
                    time.sleep(10.0)
                else:
                    print(f"  [warn] batch={len(chunk)}: {msg[:180]}", flush=True)
                    if args.batch_size > 1:
                        args.batch_size = 1
                        print("  [adapt] Reducing batch_size -> 1", flush=True)
                    else:
                        queue = queue[1:]
                    time.sleep(5.0)

    valid_n, total_n = write_flat_csv(out_jsonl, out_csv)
    with out_csv.open("r", encoding="utf-8", newline="") as f:
        preds = list(csv.DictReader(f))
    pmap = {r["feedback_id"]: r for r in preds}
    cov = [g for g in gold if g["feedback_id"] in pmap]
    if not cov:
        print("No valid golden predictions produced yet.", flush=True)
        return

    rel_m = binary_metrics(
        [g["human_relevant"].lower() == "true" for g in cov],
        [pmap[g["feedback_id"]]["relevant"].lower() == "true" for g in cov],
    )
    th_m = multiclass_theme_metrics(
        [g["human_theme"] for g in cov],
        [pmap[g["feedback_id"]]["theme"] for g in cov],
    )
    geo_acc = round(sum(1 for g in cov if g["human_country"] == pmap[g["feedback_id"]]["country"]) / len(cov), 4)
    geo_cm = {a: {p: 0 for p in ALLOWED_GEOGRAPHIES} for a in ALLOWED_GEOGRAPHIES}
    for g in cov:
        a = g["human_country"] if g["human_country"] in geo_cm else "Unknown"
        p = pmap[g["feedback_id"]]["country"] if pmap[g["feedback_id"]]["country"] in geo_cm else "Unknown"
        geo_cm[a][p] += 1
    q_fid = round(sum(1 for g in cov if str(pmap[g["feedback_id"]]["quote_exact_match"]).lower() == "true") / len(cov), 4)

    result = {
        "model": args.model,
        "prompt_version": "v2.0",
        "golden_set_covered": len(cov),
        "golden_set_total": len(gold),
        "schema_validity_rate": round(valid_n / len(gold), 4) if gold else 0.0,
        "relevance": rel_m,
        "theme": th_m,
        "geography_exact_match_accuracy": geo_acc,
        "geography_confusion_matrix": geo_cm,
        "quote_exact_fidelity_rate": q_fid,
        "quote_exact_count": sum(1 for g in cov if str(pmap[g["feedback_id"]]["quote_exact_match"]).lower() == "true"),
    }
    out_eval.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"BENCHMARK SAVED -> {out_eval}")
    print(
        f"RESULT [{args.model}] n={len(cov)}/{len(gold)} | "
        f"RelAcc={rel_m['accuracy']*100:.1f}% RelF1={rel_m['f1']*100:.2f}% | "
        f"ThemeAcc={th_m['exact_match_accuracy']*100:.1f}% MacroP={th_m['macro_precision']*100:.1f}% "
        f"MacroR={th_m['macro_recall']*100:.1f}% MacroF1={th_m['macro_f1']*100:.1f}% | "
        f"GeoAcc={geo_acc*100:.1f}% | QuoteFid={q_fid*100:.1f}%"
    )


if __name__ == "__main__":
    main()
