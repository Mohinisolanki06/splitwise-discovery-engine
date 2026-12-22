"""Module 4 (v2.0): Production Groq LLM structured extraction with Taxonomy v2.0 & strict validation.

Changes in v2.0:
- Uses prompts/problem_extraction_v2.txt (explicit inclusion/exclusion rules, ZERO golden-set leakage).
- Adds `insufficient_evidence` theme and `geography_evidence` field.
- Enforces `relevant == (relevance_label == 'relevant')` schema consistency.
- Uses strict continuous-substring quote fidelity check (no '...' stitching).
- Stamps model, prompt_version, taxonomy_version, and dataset_version on every record.
- Supports `--out-prefix` to preserve v1 outputs untouched for before/after comparison.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, model_validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import (
    DATASET_VERSION,
    PROMPT_VERSION,
    TAXONOMY_VERSION,
    check_quote_fidelity,
)

ROOT = Path(__file__).resolve().parent.parent
CLEAN_IN = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
PROMPT_FILE = ROOT / "prompts" / "problem_extraction_v2.txt"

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
    "insufficient_evidence",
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


class ExtractionSchemaV2(BaseModel):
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
    geography_evidence: str = "none"
    metric_connection: Literal["direct", "potential", "weak", "none"]
    evidence_quote: str
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def enforce_consistency(self) -> "ExtractionSchemaV2":
        expected_rel = self.relevance_label == "relevant"
        if self.relevant != expected_rel:
            # Record and normalize internal boolean contradiction deterministically
            self.relevant = expected_rel
        if not self.problem_present and self.root_cause.status == "directly_stated":
            self.root_cause.status = "unknown"
        if self.country == "Unknown" and not self.geography_evidence.strip():
            self.geography_evidence = "none"
        return self


def write_flat_csv(out_jsonl: Path, out_csv: Path) -> tuple[int, int]:
    records = [json.loads(ln) for ln in out_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    valid_recs = [r for r in records if r.get("schema_valid")]
    if valid_recs:
        cols = [
            "feedback_id", "relevant", "relevance_label", "problem_present",
            "problem_statement", "theme", "journey_stage", "feedback_type",
            "sentiment", "severity", "user_segment", "country", "geography_evidence",
            "metric_connection", "evidence_quote", "quote_exact_match", "confidence",
            "model", "prompt_version", "taxonomy_version", "dataset_version",
        ]
        with out_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols + ["root_cause_value", "root_cause_status"])
            w.writeheader()
            for r in valid_recs:
                flat = {c: r.get(c, "") for c in cols}
                flat["root_cause_value"] = r.get("root_cause", {}).get("value", "")
                flat["root_cause_status"] = r.get("root_cause", {}).get("status", "")
                w.writerow(flat)
    return len(valid_recs), len(records)


def call_with_retries(client, model: str, system_prompt: str, fid: str, source: str, full_text: str, max_attempts: int = 5):
    """Retry transient 429/5xx/connection errors with backoff (never retries schema/JSON errors here)."""
    for attempt in range(1, max_attempts + 1):
        try:
            return run_single_call(client, model, system_prompt, fid, source, full_text)
        except (ValidationError, json.JSONDecodeError):
            raise
        except Exception as exc:
            msg = str(exc)
            is_retryable = any(k in msg.lower() for k in ("429", "rate_limit", "500", "502", "503", "504", "timeout", "connection"))
            if not is_retryable or attempt == max_attempts:
                raise
            m_wait = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)\s*(ms|s)", msg, re.IGNORECASE)
            if m_wait:
                val = float(m_wait.group(1))
                wait_s = (val / 1000.0 if m_wait.group(2).lower() == "ms" else val) + 1.5
                wait_s = min(wait_s, 65.0)
            else:
                wait_s = min(8.0 * (2 ** (attempt - 1)), 60.0)
            print(f"  [retry {attempt}/{max_attempts-1}] {fid}: waiting {wait_s:.1f}s ({msg[:100]})", flush=True)
            time.sleep(wait_s)


def run_single_call(client, model: str, system_prompt: str, fid: str, source: str, full_text: str):
    user_msg = (
        f"feedback_id: {fid}\nSource: {source}\n"
        f"Feedback text (copy evidence_quote as ONE continuous exact substring — never use '...'):\n"
        f'"""{full_text}"""'
    )
    resp = client.chat.completions.create(
        model=model,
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
    if "geography_evidence" not in parsed or parsed["geography_evidence"] is None:
        parsed["geography_evidence"] = "none"
    validated = ExtractionSchemaV2.model_validate(parsed)
    fidelity = check_quote_fidelity(validated.evidence_quote, full_text)
    record = validated.model_dump()
    record["quote_exact_match"] = fidelity
    record["schema_valid"] = True
    record["model"] = model
    record["prompt_version"] = PROMPT_VERSION
    record["taxonomy_version"] = TAXONOMY_VERSION
    record["dataset_version"] = DATASET_VERSION
    return record


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--golden", action="store_true")
    parser.add_argument("--model", type=str, default=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"))
    parser.add_argument("--sleep", type=float, default=0.7)
    parser.add_argument("--out-prefix", type=str, default="groq_extracted_v2")
    parser.add_argument("--fresh", action="store_true", help="Overwrite existing output prefix JSONL")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        print("GROQ_API_KEY is not set in .env or environment.")
        sys.exit(2)

    from groq import Groq

    client = Groq(api_key=api_key)
    system_prompt = PROMPT_FILE.read_text(encoding="utf-8")

    out_jsonl = ROOT / "data" / "validated" / f"{args.out_prefix}.jsonl"
    out_csv = ROOT / "data" / "validated" / f"{args.out_prefix}.csv"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    if args.fresh and out_jsonl.exists():
        out_jsonl.unlink()

    done_ids: set[str] = set()
    if out_jsonl.exists():
        for line in out_jsonl.read_text(encoding="utf-8").splitlines():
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
    elif args.all:
        rows = all_ready
    else:
        rows = all_ready[: args.limit]

    todo = [r for r in rows if r["feedback_id"] not in done_ids]
    print(f"[{PROMPT_VERSION} | {args.model}] target={len(rows)}, checkpointed={len(done_ids)}, remaining={len(todo)}")

    schema_valid = 0
    quote_exact = 0
    errors = 0

    with out_jsonl.open("a", encoding="utf-8") as out_f:
        for i, row in enumerate(todo, start=1):
            fid = row["feedback_id"]
            full_text = f"{row['title']} {row['review_text_clean']}".strip()
            try:
                record = call_with_retries(client, args.model, system_prompt, fid, row["source"], full_text)
                out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                out_f.flush()
                schema_valid += 1
                if record["quote_exact_match"]:
                    quote_exact += 1
            except (ValidationError, json.JSONDecodeError) as exc:
                errors += 1
                out_f.write(json.dumps({
                    "feedback_id": fid,
                    "schema_valid": False,
                    "error": str(exc)[:300],
                    "model": args.model,
                    "prompt_version": PROMPT_VERSION,
                }) + "\n")
                out_f.flush()
            except Exception as exc:
                msg = str(exc)
                errors += 1
                print(f"  [warn] {fid}: {msg[:180]}", flush=True)
                time.sleep(2.0)

            if i % 25 == 0 or i == len(todo):
                print(f"  Progress {i}/{len(todo)} | valid={schema_valid}, quote_exact={quote_exact}, errors={errors}", flush=True)
            if i % 100 == 0:
                write_flat_csv(out_jsonl, out_csv)
            time.sleep(args.sleep)

    valid_n, total_n = write_flat_csv(out_jsonl, out_csv)
    print(f"Done. Valid records in {out_csv}: {valid_n} / {total_n}", flush=True)


if __name__ == "__main__":
    main()
