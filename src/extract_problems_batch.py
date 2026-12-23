"""Batched Groq LLM extractor (v2.0 prompt & schema) respecting free-tier RPD & TPM limits.

Why batching?
- Groq free tier allows ~100 req/day and 8,000 TPM per model.
- Sending the ~1,100-token v2.0 system prompt ONCE per batch of N records (instead of
  954 separate times) cuts prompt token waste by ~85% and fits all 954 analytical-ready
  records cleanly inside daily quotas while validating EVERY object with ExtractionSchemaV2.

Integrity & traceability:
- Uses the exact `prompts/problem_extraction_v2.txt` taxonomy, geography & quote rules.
- Every output record stamps its exact `model`, `prompt_version`, `taxonomy_version`,
  `dataset_version`, `schema_valid`, and continuous-substring `quote_exact_match`.
- Reads `x-ratelimit-remaining-*` headers to sleep cleanly — never bypasses limits.
- Can benchmark alternate models on the frozen golden set before rotating to them.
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
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_problems import ExtractionSchemaV2, write_flat_csv
from taxonomy import (
    DATASET_VERSION,
    PROMPT_VERSION,
    TAXONOMY_VERSION,
    check_quote_fidelity,
)

ROOT = Path(__file__).resolve().parent.parent
CLEAN_IN = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
GOLDEN_IN = ROOT / "evaluation" / "golden_set.csv"
PROMPT_FILE = ROOT / "prompts" / "problem_extraction_v2.txt"


def parse_reset_seconds(header_val: str | None) -> float:
    if not header_val:
        return 10.0
    total = 0.0
    for num, unit in re.findall(r"([0-9]+(?:\.[0-9]+)?)(ms|s|m|h)", header_val.lower()):
        v = float(num)
        if unit == "ms":
            total += v / 1000.0
        elif unit == "s":
            total += v
        elif unit == "m":
            total += v * 60.0
        elif unit == "h":
            total += v * 3600.0
    return total if total > 0 else 10.0


def call_batch(client, model: str, system_prompt: str, batch_items: list[dict], max_tokens: int = 0) -> tuple[list[dict], dict, int]:
    """Send one batch of records, return (raw_results_list, rate_headers, total_tokens)."""
    user_msg = (
        f"Analyse ALL {len(batch_items)} feedback records below INDEPENDENTLY using the exact JSON schema from the system prompt.\n"
        f"For EVERY record:\n"
        f"- Copy `feedback_id` EXACTLY as given.\n"
        f"- Copy `evidence_quote` as ONE continuous verbatim substring from THAT record's text (never use '...').\n"
        f"Return STRICT JSON ONLY in this wrapper format:\n"
        f'{{"results": [ <{len(batch_items)} objects matching the exact schema, one per input record in order> ]}}\n\n'
        f"RECORDS:\n{json.dumps(batch_items, ensure_ascii=False)}"
    )
    kwargs = {
        "model": model,
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
    }
    if max_tokens > 0:
        kwargs["max_tokens"] = max_tokens
    raw = client.chat.completions.with_raw_response.create(**kwargs)
    hdrs = {k.lower(): v for k, v in raw.headers.items() if "ratelimit" in k.lower() or "retry" in k.lower()}
    parsed_resp = raw.parse()
    tokens = getattr(parsed_resp.usage, "total_tokens", 0) or 0
    content = parsed_resp.choices[0].message.content or "{}"
    payload = json.loads(content)
    results = payload.get("results")
    if not isinstance(results, list):
        raise ValueError(f"Expected JSON key 'results' list, got keys: {list(payload.keys())}")
    return results, hdrs, tokens


def validate_batch(results: list[dict], batch_rows: list[dict], model: str) -> tuple[list[dict], list[dict]]:
    """Validate each item against ExtractionSchemaV2; return (valid_records, missing_or_failed_rows)."""
    by_id = {str(r.get("feedback_id", "")).strip(): r for r in results if isinstance(r, dict)}
    valid_records: list[dict] = []
    failed_rows: list[dict] = []

    for idx, row in enumerate(batch_rows):
        fid = row["feedback_id"]
        full_text = f"{row['title']} {row['review_text_clean']}".strip()
        cand = by_id.get(fid)
        if cand is None and idx < len(results) and isinstance(results[idx], dict):
            # Fallback only when lengths match identically
            if len(results) == len(batch_rows):
                cand = results[idx]
        if cand is None:
            failed_rows.append(row)
            continue
        try:
            cand["feedback_id"] = fid
            if cand.get("geography_evidence") is None:
                cand["geography_evidence"] = "none"
            validated = ExtractionSchemaV2.model_validate(cand)
            rec = validated.model_dump()
            rec["quote_exact_match"] = check_quote_fidelity(rec["evidence_quote"], full_text)
            rec["schema_valid"] = True
            rec["model"] = model
            rec["prompt_version"] = PROMPT_VERSION
            rec["taxonomy_version"] = TAXONOMY_VERSION
            rec["dataset_version"] = DATASET_VERSION
            valid_records.append(rec)
        except ValidationError:
            failed_rows.append(row)
    return valid_records, failed_rows


def quick_score_golden(recs: list[dict], golden_rows: list[dict]) -> dict:
    gmap = {r["feedback_id"]: r for r in golden_rows}
    cov = [r for r in recs if r["feedback_id"] in gmap]
    if not cov:
        return {"n": 0}
    rel_acc = sum(1 for r in cov if str(r["relevant"]).lower() == gmap[r["feedback_id"]]["human_relevant"].lower()) / len(cov)
    th_acc = sum(1 for r in cov if r["theme"] == gmap[r["feedback_id"]]["human_theme"]) / len(cov)
    geo_acc = sum(1 for r in cov if r["country"] == gmap[r["feedback_id"]]["human_country"]) / len(cov)
    q_fid = sum(1 for r in cov if r["quote_exact_match"]) / len(cov)
    return {
        "n": len(cov),
        "rel_acc": round(rel_acc, 4),
        "theme_acc": round(th_acc, 4),
        "geo_acc": round(geo_acc, 4),
        "quote_exact": round(q_fid, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-prefix", default="groq_extracted_v3")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=0, help="Optional max_tokens cap (e.g. 980 for 1000 OTPM models)")
    parser.add_argument("--models", default="openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b")
    parser.add_argument("--slice", default="", help="Optional index slice START:END over analytical_ready rows")
    parser.add_argument("--benchmark-golden", action="store_true", help="Benchmark listed models on n=20 golden set")
    parser.add_argument("--max-batches", type=int, default=0, help="Stop after N batches (0 = all)")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        print("GROQ_API_KEY missing in .env")
        sys.exit(2)

    from groq import Groq

    client = Groq(api_key=api_key)
    system_prompt = PROMPT_FILE.read_text(encoding="utf-8")
    models = [m.strip() for m in args.models.split(",") if m.strip()]

    with CLEAN_IN.open("r", encoding="utf-8", newline="") as f:
        all_ready = [r for r in csv.DictReader(f) if r["clean_status"] == "analytical_ready"]

    if args.benchmark_golden:
        with GOLDEN_IN.open("r", encoding="utf-8", newline="") as gf:
            gold = list(csv.DictReader(gf))
        gold_ids = {r["feedback_id"] for r in gold}
        g_rows = [r for r in all_ready if r["feedback_id"] in gold_ids]
        for m in models:
            all_valid = []
            tot_tok = 0
            t0 = time.time()
            for start in range(0, len(g_rows), 10):
                chunk = g_rows[start : start + 10]
                items = [{"feedback_id": r["feedback_id"], "source": r["source"], "text": f"{r['title']} {r['review_text_clean']}".strip()} for r in chunk]
                try:
                    res, hdrs, toks = call_batch(client, m, system_prompt, items)
                    tot_tok += toks
                    val, fail = validate_batch(res, chunk, m)
                    all_valid.extend(val)
                    rem_tok = int(hdrs.get("x-ratelimit-remaining-tokens", "8000"))
                    if start + 10 < len(g_rows) and rem_tok < 4000:
                        wait_s = parse_reset_seconds(hdrs.get("x-ratelimit-reset-tokens")) + 1.0
                        time.sleep(min(wait_s, 62.0))
                except Exception as exc:
                    print(f"  [{m}] benchmark error: {str(exc)[:180]}", flush=True)
            sc = quick_score_golden(all_valid, gold)
            print(f"BENCHMARK {m:24s} | {time.time()-t0:.1f}s | tokens={tot_tok} | {sc}", flush=True)
        return

    out_jsonl = ROOT / "data" / "validated" / f"{args.out_prefix}.jsonl"
    out_csv = ROOT / "data" / "validated" / f"{args.out_prefix}.csv"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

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

    todo = [r for r in all_ready if r["feedback_id"] not in done_ids]
    if args.slice:
        s_str, e_str = args.slice.split(":")
        s_i = int(s_str) if s_str else 0
        e_i = int(e_str) if e_str else len(all_ready)
        sliced_ids = {r["feedback_id"] for r in all_ready[s_i:e_i]}
        todo = [r for r in todo if r["feedback_id"] in sliced_ids]
    print(f"[BATCH v2.0 | size={args.batch_size}] target={len(all_ready)}, checkpointed={len(done_ids)}, remaining={len(todo)}, models={models}", flush=True)

    if not todo:
        valid_n, total_n = write_flat_csv(out_jsonl, out_csv)
        print(f"Already complete: {valid_n}/{total_n} valid in {out_csv}")
        return

    model_idx = 0
    exhausted_models: set[str] = set()
    batches_done = 0
    queue = list(todo)

    with out_jsonl.open("a", encoding="utf-8") as out_f:
        while queue:
            if args.max_batches and batches_done >= args.max_batches:
                print(f"Reached --max-batches={args.max_batches}; {len(queue)} records remain checkpointed.", flush=True)
                break
            while model_idx < len(models) and models[model_idx] in exhausted_models:
                model_idx += 1
            if model_idx >= len(models):
                print(f"All models reached daily quota limit. Saved progress safely; {len(queue)} records remain.", flush=True)
                break

            active_model = models[model_idx]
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
                res, hdrs, toks = call_batch(client, active_model, system_prompt, items, max_tokens=args.max_tokens)
                valid_recs, failed_rows = validate_batch(res, chunk, active_model)

                for rec in valid_recs:
                    out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    done_ids.add(rec["feedback_id"])
                out_f.flush()

                # Remove succeeded records from queue; send failed rows to BACK of queue so one tricky row doesn't stall progress!
                queue = queue[len(chunk):]
                if failed_rows:
                    print(f"  [partial] {active_model}: {len(valid_recs)}/{len(chunk)} valid, re-queuing {len(failed_rows)} rows to back", flush=True)
                    queue = queue + failed_rows

                batches_done += 1
                rem_req = int(hdrs.get("x-ratelimit-remaining-requests", "99"))
                rem_tok = int(hdrs.get("x-ratelimit-remaining-tokens", "8000"))
                print(
                    f"  Batch {batches_done:3d} [{active_model}] +{len(valid_recs):2d}/{len(chunk):2d} "
                    f"({time.time()-t0:.1f}s, {toks} tok) | done={len(done_ids)}/{len(all_ready)} "
                    f"| rem_req={rem_req} rem_tok={rem_tok}",
                    flush=True,
                )

                if batches_done % 5 == 0 or not queue:
                    write_flat_csv(out_jsonl, out_csv)

                if rem_req <= 2:
                    print(f"  [quota] {active_model} has {rem_req} requests left today; rotating to next model.", flush=True)
                    exhausted_models.add(active_model)
                    model_idx += 1
                elif rem_tok < 5600:
                    wait_s = max(parse_reset_seconds(hdrs.get("x-ratelimit-reset-tokens")) + 2.0, 28.0)
                    time.sleep(min(wait_s, 62.0))
                else:
                    time.sleep(2.0)

            except Exception as exc:
                msg = str(exc)
                low = msg.lower()
                if "requests per day" in low or "rpd" in low or "tokens per day" in low or "tpd" in low:
                    print(f"  [daily quota] {active_model} exhausted; rotating.", flush=True)
                    exhausted_models.add(active_model)
                    model_idx += 1
                elif "429" in msg or "rate_limit" in low:
                    m_wait = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)\s*(ms|s)", msg, re.IGNORECASE)
                    if m_wait:
                        v = float(m_wait.group(1))
                        wait_s = (v / 1000.0 if m_wait.group(2).lower() == "ms" else v) + 2.0
                    else:
                        wait_s = 30.0
                    # If wait is huge (hours/minutes), it's a daily limit -> rotate model!
                    if wait_s > 90:
                        print(f"  [quota-wait {wait_s:.0f}s] {active_model} exhausted; rotating.", flush=True)
                        exhausted_models.add(active_model)
                        model_idx += 1
                    else:
                        print(f"  [rate limit] {active_model}: sleeping {wait_s:.1f}s... | {msg[:200]}", flush=True)
                        time.sleep(wait_s)
                elif "connection" in low or "timeout" in low or "502" in low or "503" in low or "504" in low:
                    # Transient network/server glitch: sleep and retry SAME batch_size (never shrink!)
                    print(f"  [net-retry] {active_model}: {msg[:100]}; sleeping 10s", flush=True)
                    time.sleep(10.0)
                else:
                    # Shrink batch on JSON parse / schema mismatch so we never loop endlessly
                    print(f"  [warn] {active_model} (batch={len(chunk)}): {msg[:160]}", flush=True)
                    if len(chunk) > 2:
                        args.batch_size = max(2, len(chunk) // 2)
                        print(f"  [adapt] Reducing batch_size -> {args.batch_size}", flush=True)
                    else:
                        # Skip poison record after single-batch fail so we don't stall
                        out_f.write(json.dumps({"feedback_id": chunk[0]["feedback_id"], "schema_valid": False, "error": msg[:250], "model": active_model}) + "\n")
                        out_f.flush()
                        queue = queue[1:]
                    time.sleep(2.0)

    valid_n, total_n = write_flat_csv(out_jsonl, out_csv)
    all_valid = [json.loads(ln) for ln in out_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip() and json.loads(ln).get("schema_valid")]
    print(f"DONE. Valid records in {out_csv}: {valid_n} / {len(all_ready)} | Models: {dict(Counter(r['model'] for r in all_valid))}", flush=True)


if __name__ == "__main__":
    main()
