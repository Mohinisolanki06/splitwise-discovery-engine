"""Materialize groq_extracted_v3.csv, summarize coverage, and spot-check 30 random outputs verbatim."""

from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from check_unsupported_inference import inspect_extraction_record
from extract_problems import write_flat_csv
from taxonomy import check_quote_fidelity

V3_JSONL = ROOT / "data" / "validated" / "groq_extracted_v3.jsonl"
V3_CSV = ROOT / "data" / "validated" / "groq_extracted_v3.csv"
CLEAN_CSV = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
OUT_JSON = ROOT / "evaluation" / "llm_spot_check_30.json"
OUT_MD = ROOT / "evaluation" / "llm_spot_check_30.md"


def main() -> None:
    valid_n, total_n = write_flat_csv(V3_JSONL, V3_CSV)
    with V3_CSV.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with CLEAN_CSV.open("r", encoding="utf-8", newline="") as f:
        cl_rows = list(csv.DictReader(f))

    src_map = {
        r["feedback_id"]: {
            "source": r["source"],
            "text": f"{r['title']} {r['review_text_clean']}".strip(),
        }
        for r in cl_rows
    }
    analytical_ready = sum(1 for r in cl_rows if r["clean_status"] == "analytical_ready")
    by_model = Counter(r["model"] for r in rows)
    by_theme = Counter(r["theme"] for r in rows)
    by_country = Counter(r["country"] for r in rows)
    by_source = Counter(src_map.get(r["feedback_id"], {}).get("source", "unknown") for r in rows)
    quote_exact_all = sum(1 for r in rows if str(r["quote_exact_match"]).lower() == "true")

    # Reproducible 30-record random spot-check
    rng = random.Random(42)
    sample = rng.sample(rows, min(30, len(rows)))
    sample_exact = 0
    sample_flagged = 0
    checked_items = []
    for r in sample:
        fid = r["feedback_id"]
        src_text = src_map.get(fid, {}).get("text", "")
        quote = r.get("evidence_quote", "")
        exact = check_quote_fidelity(quote, src_text)
        flags = inspect_extraction_record(r, src_text)
        if exact:
            sample_exact += 1
        if flags:
            sample_flagged += 1
        checked_items.append({
            "feedback_id": fid,
            "source": src_map.get(fid, {}).get("source", "unknown"),
            "model": r["model"],
            "theme": r["theme"],
            "country": r["country"],
            "sentiment": r["sentiment"],
            "severity": r["severity"],
            "problem_present": r["problem_present"],
            "evidence_quote": quote,
            "quote_exact_verbatim": exact,
            "source_text_excerpt": src_text[:220],
            "risk_flags": flags,
        })

    summary = {
        "valid_llm_records": valid_n,
        "total_jsonl_lines": total_n,
        "analytical_ready_target": analytical_ready,
        "coverage_pct": round(valid_n / analytical_ready * 100, 1) if analytical_ready else 0.0,
        "remaining_records": analytical_ready - valid_n,
        "by_model": dict(by_model),
        "by_source": dict(by_source),
        "by_country": dict(by_country),
        "by_theme": dict(by_theme.most_common()),
        "overall_quote_exact_count": quote_exact_all,
        "overall_quote_exact_pct": round(quote_exact_all / len(rows) * 100, 1) if rows else 0.0,
        "spot_check_seed": 42,
        "spot_check_n": len(sample),
        "spot_check_quote_exact_count": sample_exact,
        "spot_check_quote_exact_pct": round(sample_exact / len(sample) * 100, 1) if sample else 0.0,
        "spot_check_heuristic_flagged_count": sample_flagged,
        "spot_check_note": (
            "Automated verbatim quote check + heuristic risk screen on 30 random records. "
            "Independent human review of this sample is recommended before claiming human-verified quality."
        ),
        "items": checked_items,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# 30-Record Random Verbatim Spot-Check (`groq_extracted_v3`, n={valid_n}/{analytical_ready})",
        "",
        f"**Seed:** `42` | **Sample size:** `{len(sample)}` | **Verbatim exact quotes:** **`{sample_exact}/{len(sample)} ({summary['spot_check_quote_exact_pct']}%)`** | **Heuristic risk flags:** `{sample_flagged}/{len(sample)}`",
        f"**Full v3 coverage so far:** **`{valid_n}/{analytical_ready} ({summary['coverage_pct']}%)`** — Models: {dict(by_model)} | Overall quote exact: **`{quote_exact_all}/{valid_n} ({summary['overall_quote_exact_pct']}%)`**",
        "",
        "| ID | Model | Theme | Geo | Exact Quote? | Flags | Evidence Quote |",
        "|---|---|---|---|---|---|---|",
    ]
    for it in checked_items:
        fl_txt = ", ".join(fl["rule"] for fl in it["risk_flags"]) or "none"
        q_clean = it["evidence_quote"].replace("|", "/").replace("\n", " ")[:90]
        md.append(
            f"| `{it['feedback_id']}` | `{it['model']}` | `{it['theme']}` | `{it['country']}` | "
            f"{'YES' if it['quote_exact_verbatim'] else '**NO**'} | {fl_txt} | {q_clean} |"
        )
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"V3 SUMMARY: valid={valid_n}/{analytical_ready} ({summary['coverage_pct']}%) | remaining={summary['remaining_records']}")
    print(f"  Models: {dict(by_model)}")
    print(f"  Sources: {dict(by_source)}")
    print(f"  Geography: {dict(by_country)}")
    print(f"  Overall exact quotes: {quote_exact_all}/{valid_n} ({summary['overall_quote_exact_pct']}%)")
    print(f"  Top themes: {dict(by_theme.most_common())}")
    print(f"SPOT-CHECK (n={len(sample)}, seed=42): exact={sample_exact}/{len(sample)} ({summary['spot_check_quote_exact_pct']}%) | flagged={sample_flagged}/{len(sample)}")


if __name__ == "__main__":
    main()
