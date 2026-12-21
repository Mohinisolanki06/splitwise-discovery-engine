"""Module 4: Production Groq LLM structured extraction with Pydantic validation & checkpointing.

Usage:
  1. Set GROQ_API_KEY=gsk_... in .env (get a free key at https://console.groq.com)
  2. Run: python src/extract_problems.py --limit 150
     or full corpus: python src/extract_problems.py --all

Features:
- Loads Prompt A from prompts/problem_extraction.txt (H6 deliberately excluded).
- Validates every LLM JSON response with Pydantic (allowed enums + verbatim quote fidelity check).
- Checkpoints progress to data/validated/groq_extracted.jsonl so interrupted runs resume cleanly.
- Never fabricates outputs when GROQ_API_KEY is missing.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

ROOT = Path(__file__).resolve().parent.parent
CLEAN_IN = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
PROMPT_FILE = ROOT / "prompts" / "problem_extraction.txt"
OUT_JSONL = ROOT / "data" / "validated" / "groq_extracted.jsonl"
OUT_CSV = ROOT / "data" / "validated" / "groq_extracted.csv"

ThemeLiteral = Literal[
    "settlement_responsibility",
    "balance_clarity",
    "trust_accuracy",
    "payment_recording",
    "coordination",
    "expense_splitting",
    "usability",
    "payment_friction",
    "financial_availability",
    "paywall_limits",
    "other",
]

StageLiteral = Literal[
    "expense_logging",
    "balance_understanding",
    "balance_verification",
    "coordination_followup",
    "payment_execution",
    "payment_recording",
    "app_access_paywall",
    "general_or_unknown",
]


class RootCauseObj(BaseModel):
    value: str
    status: Literal["directly_stated", "inferred", "unknown"]


class ExtractionSchema(BaseModel):
    feedback_id: str
    relevant: bool
    relevance_label: Literal["relevant", "partially_relevant", "irrelevant"]
    problem_present: bool
    problem_statement: str
    theme: ThemeLiteral
    secondary_themes: list[ThemeLiteral] = Field(default_factory=list)
    journey_stage: StageLiteral
    root_cause: RootCauseObj
    feedback_type: Literal[
        "personal_experience", "feature_request", "general_opinion", "question", "hypothetical"
    ]
    sentiment: Literal["positive", "neutral", "negative"]
    severity: Literal["low", "medium", "high", "unknown"]
    user_segment: Literal[
        "friends", "flatmates", "travel", "couples", "colleagues", "family", "unknown"
    ]
    country: Literal["India", "Global/other", "Unknown"]
    metric_connection: Literal["direct", "potential", "weak", "none"]
    evidence_quote: str
    confidence: float = Field(ge=0.0, le=1.0)


def check_quote_fidelity(quote: str, source_text: str) -> bool:
    if not quote or not source_text:
        return False
    norm_q = " ".join(quote.lower().split()).strip(" .\"'")
    norm_s = " ".join(source_text.lower().split())
    return len(norm_q) >= 6 and norm_q in norm_s


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100, help="Number of analytical-ready records to process")
    parser.add_argument("--all", action="store_true", help="Process all analytical-ready records")
    parser.add_argument("--golden", action="store_true", help="Process the 20-record golden set first")
    parser.add_argument("--priority", type=int, default=0, help="Process India + settlement-relevant + diverse sample up to N records")
    parser.add_argument("--model", type=str, default=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"))
    parser.add_argument("--sleep", type=float, default=0.8, help="Delay between requests (seconds)")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        print("GROQ_API_KEY is not set in .env or environment.")
        print("Get a free key at https://console.groq.com, add GROQ_API_KEY=... to .env, then re-run:")
        print("  python src/extract_problems.py --all")
        sys.exit(2)

    from groq import Groq

    client = Groq(api_key=api_key)
    system_prompt = PROMPT_FILE.read_text(encoding="utf-8")

    # Load already-processed checkpoint IDs
    done_ids: set[str] = set()
    if OUT_JSONL.exists():
        for line in OUT_JSONL.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    done_ids.add(json.loads(line)["feedback_id"])
                except Exception:
                    continue

    with CLEAN_IN.open("r", encoding="utf-8", newline="") as f:
        all_ready = [r for r in csv.DictReader(f) if r["clean_status"] == "analytical_ready"]

    if args.golden:
        gold_path = ROOT / "evaluation" / "golden_set.csv"
        with gold_path.open("r", encoding="utf-8", newline="") as gf:
            gold_ids = {r["feedback_id"] for r in csv.DictReader(gf)}
        rows = [r for r in all_ready if r["feedback_id"] in gold_ids]
    elif args.priority > 0:
        dash = json.loads((ROOT / "web" / "src" / "data" / "dashboard_data.json").read_text(encoding="utf-8"))
        priority_ids: list[str] = []
        seen_p: set[str] = set()
        def push(cond):
            for rec in dash["records"]:
                rid = rec["id"]
                if rid not in seen_p and cond(rec):
                    seen_p.add(rid)
                    priority_ids.append(rid)
        # 1. Explicit India records, 2. Settlement-relevant records, 3. Smooth/fast praise, 4. HN forum, 5. Recent App/Play
        push(lambda r: r["country"] == "India")
        push(lambda r: r["relevance"] == "relevant")
        push(lambda r: r["mentions_fast_or_smooth"])
        push(lambda r: r["source"].startswith("Public Forum"))
        push(lambda r: r["date"] >= "2026-01-01")
        id_map = {r["feedback_id"]: r for r in all_ready}
        rows = [id_map[rid] for rid in priority_ids if rid in id_map][: args.priority]
    elif args.all:
        rows = all_ready
    else:
        rows = all_ready[: args.limit]

    todo = [r for r in rows if r["feedback_id"] not in done_ids]
    print(f"Total target={len(rows)}, already checkpointed={len(done_ids)}, remaining={len(todo)}")

    OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)
    schema_valid = 0
    quote_exact = 0
    errors = 0

    with OUT_JSONL.open("a", encoding="utf-8") as out_f:
        for i, row in enumerate(todo, start=1):
            fid = row["feedback_id"]
            full_text = f"{row['title']} {row['review_text_clean']}".strip()
            user_msg = f"feedback_id: {fid}\nSource: {row['source']}\nFeedback text:\n\"\"\"{full_text}\"\"\""
            try:
                resp = client.chat.completions.create(
                    model=args.model,
                    temperature=0.0,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_msg},
                    ],
                )
                raw_json = resp.choices[0].message.content or "{}"
                parsed = json.loads(raw_json)
                parsed["feedback_id"] = fid
                validated = ExtractionSchema.model_validate(parsed)
                fidelity = check_quote_fidelity(validated.evidence_quote, full_text)
                record = validated.model_dump()
                record["quote_exact_match"] = fidelity
                record["schema_valid"] = True
                record["model"] = args.model
                out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                out_f.flush()
                schema_valid += 1
                if fidelity:
                    quote_exact += 1
            except (ValidationError, json.JSONDecodeError) as exc:
                errors += 1
                out_f.write(json.dumps({
                    "feedback_id": fid,
                    "schema_valid": False,
                    "error": str(exc)[:300],
                    "model": args.model,
                }) + "\n")
            except Exception as exc:
                msg = str(exc)
                if "429" in msg or "rate_limit" in msg.lower():
                    print(f"  [rate limit] {fid}: sleeping 10s before retry...")
                    time.sleep(10.0)
                    try:
                        resp = client.chat.completions.create(
                            model=args.model,
                            temperature=0.0,
                            response_format={"type": "json_object"},
                            messages=[
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_msg},
                            ],
                        )
                        raw_json = resp.choices[0].message.content or "{}"
                        parsed = json.loads(raw_json)
                        parsed["feedback_id"] = fid
                        validated = ExtractionSchema.model_validate(parsed)
                        fidelity = check_quote_fidelity(validated.evidence_quote, full_text)
                        record = validated.model_dump()
                        record["quote_exact_match"] = fidelity
                        record["schema_valid"] = True
                        record["model"] = args.model
                        out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                        out_f.flush()
                        schema_valid += 1
                        if fidelity:
                            quote_exact += 1
                    except Exception as retry_exc:
                        errors += 1
                        print(f"  [retry fail] {fid}: {retry_exc}")
                else:
                    errors += 1
                    print(f"  [warn] {fid}: {msg[:180]}")
                    time.sleep(2.0)

            if i % 10 == 0 or i == len(todo):
                print(f"  Progress {i}/{len(todo)} | valid={schema_valid}, quote_exact={quote_exact}, errors={errors}")
            time.sleep(args.sleep)

    # Materialize CSV export from JSONL
    records = [json.loads(ln) for ln in OUT_JSONL.read_text(encoding="utf-8").splitlines() if ln.strip()]
    valid_recs = [r for r in records if r.get("schema_valid")]
    if valid_recs:
        cols = [
            "feedback_id", "relevant", "relevance_label", "problem_present",
            "problem_statement", "theme", "journey_stage", "feedback_type",
            "sentiment", "severity", "user_segment", "country",
            "metric_connection", "evidence_quote", "quote_exact_match", "confidence", "model",
        ]
        with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols + ["root_cause_value", "root_cause_status"])
            w.writeheader()
            for r in valid_recs:
                flat = {c: r.get(c, "") for c in cols}
                flat["root_cause_value"] = r.get("root_cause", {}).get("value", "")
                flat["root_cause_status"] = r.get("root_cause", {}).get("status", "")
                w.writerow(flat)
    print(f"Done. Valid records in {OUT_CSV}: {len(valid_recs)} / {len(records)}")


if __name__ == "__main__":
    main()
