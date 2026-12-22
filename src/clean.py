"""Module 2: Data cleaning, near-duplicate removal, PII redaction, and noise filtering.

Input:
  Primary:  data/raw/all_raw_feedback.csv (local raw dump, gitignored)
  Fallback: data/cleaned/cleaned_feedback.csv (committed PII-redacted dataset, used on fresh clones)
  Custom:   --input <path/to/feedback.csv>

Output:
  data/cleaned/cleaned_feedback.csv
  data/cleaned/cleaning_report.json
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import strip_obvious_pii
from taxonomy import classify_geography_strict

ROOT = Path(__file__).resolve().parent.parent
RAW_IN = ROOT / "data" / "raw" / "all_raw_feedback.csv"
CLEAN_OUT = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
REPORT_OUT = ROOT / "data" / "cleaned" / "cleaning_report.json"

CLEAN_COLUMNS = [
    "feedback_id",
    "source",
    "source_detail",
    "storefront",
    "date",
    "collection_date",
    "title",
    "review_text_clean",
    "word_count",
    "rating",
    "app_version",
    "country",
    "geography_evidence",
    "language",
    "public_url",
    "collection_method",
    "clean_status",
]

# Obvious spam / promo patterns (never drop valid complaints or praise!)
SPAM_RE = re.compile(
    r"(?:https?://\S*(?:bit\.ly|tinyurl|t\.me|wa\.me)|whatsapp\s+me\s+on|earn\s+money\s+online|crypto\s+giveaway|call\s+customer\s+care\s+\d)",
    re.IGNORECASE,
)

# Generic ultra-short reviews with no analytical signal ("good", "nice app", "ok", emojis only)
LOW_INFO_EXACT = {
    "good", "nice", "ok", "okay", "great", "best", "bad", "worst", "super",
    "awesome", "amazing", "useful", "helpful", "fine", "cool", "love it",
    "good app", "nice app", "great app", "best app", "very good", "very nice",
    "excellent", "perfect", "superb", "bakwas", "bekar", "useless", "waste",
    "trash", "garbage", "nope", "yes", "no", "1 star", "5 stars",
}

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
HINGLISH_RE = re.compile(
    r"\b(bhai|yaar|paisa|paise|baad\s+mein|nahi|nahin|bahut|bahot|accha|achha|bekar|bakwas|kar\s+do|mera|meri|mere|dunga|dedunga|hai|hain|kya|kyun|mat|wala)\b",
    re.IGNORECASE,
)


def normalize_for_dedup(text: str) -> str:
    t = text.lower()
    t = re.sub(r"[^a-z0-9\u0900-\u097F\s]+", " ", t)
    return " ".join(t.split())


def token_set(norm: str) -> set[str]:
    return {tok for tok in norm.split() if len(tok) >= 3}


def detect_language(text: str) -> str:
    if DEVANAGARI_RE.search(text):
        return "hi" if not re.search(r"[a-zA-Z]{4,}", text) else "mixed_hi_en"
    if HINGLISH_RE.search(text):
        return "en_hinglish"
    if re.search(r"[a-zA-Z]", text):
        return "en"
    return "unknown"


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def resolve_input_path(explicit: str | None = None, raw_path: Path = RAW_IN, fallback_path: Path = CLEAN_OUT) -> tuple[Path, str]:
    """Select raw CSV when available, or fall back to committed PII-redacted cleaned CSV."""
    if explicit:
        custom = Path(explicit)
        if not custom.exists():
            raise FileNotFoundError(f"Requested --input file does not exist: {custom}")
        return custom, "explicit"
    if raw_path.exists():
        return raw_path, "raw"
    if fallback_path.exists():
        return fallback_path, "committed_redacted_fallback"
    raise FileNotFoundError(
        f"Neither {raw_path} nor committed fallback {fallback_path} was found. "
        "Run collectors first or pass --input <path>."
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Clean, deduplicate, and redact Splitwise feedback.")
    parser.add_argument("--input", dest="input_path", default=None, help="Optional explicit input CSV path.")
    args = parser.parse_args(argv)

    today = dt.date.today().isoformat()
    input_path, input_mode = resolve_input_path(args.input_path)
    if input_mode == "committed_redacted_fallback":
        print(
            f"[clean.py] Notice: {RAW_IN.relative_to(ROOT)} not found (fresh clone). "
            f"Using committed PII-redacted fallback: {input_path.relative_to(ROOT)}"
        )

    raw_rows: list[dict] = []
    with input_path.open("r", encoding="utf-8", newline="") as f:
        raw_rows = list(csv.DictReader(f))

    kept: list[dict] = []
    seen_exact: set[str] = set()
    # Keep token sets grouped by first 2 length buckets for fast near-dup check
    seen_sigs: list[tuple[str, str, set[str], str]] = []  # (id, norm, tokens, source)

    dropped_empty = 0
    dropped_spam = 0
    dropped_exact_dup = 0
    dropped_near_dup = 0
    flagged_low_info = 0
    pii_redacted_records = 0
    dropped_samples: list[dict] = []

    for row in raw_rows:
        raw_title = (row.get("title") or "").strip()
        # Support both raw CSV ('review_text') and committed redacted fallback ('review_text_clean').
        raw_text = (row.get("review_text") if row.get("review_text") is not None else row.get("review_text_clean") or "").strip()
        title = strip_obvious_pii(raw_title)
        text = strip_obvious_pii(raw_text)
        if title != " ".join(raw_title.split()).strip() or text != " ".join(raw_text.split()).strip():
            pii_redacted_records += 1

        combined = f"{title} {text}".strip()
        if not combined or len(re.sub(r"[^a-zA-Z0-9\u0900-\u097F]", "", combined)) < 2:
            dropped_empty += 1
            dropped_samples.append({"id": row["feedback_id"], "reason": "empty_or_symbols_only", "text": combined[:100]})
            continue

        if SPAM_RE.search(combined):
            dropped_spam += 1
            dropped_samples.append({"id": row["feedback_id"], "reason": "spam_pattern", "text": combined[:100]})
            continue

        norm = normalize_for_dedup(combined)
        # 1. Cross-source exact normalized duplicate check
        if norm in seen_exact:
            dropped_exact_dup += 1
            dropped_samples.append({"id": row["feedback_id"], "reason": "exact_normalized_duplicate", "text": combined[:100]})
            continue

        # 2. Near-duplicate check (Jaccard >= 0.88 on reviews with >= 6 substantive tokens)
        toks = token_set(norm)
        near_match_id = None
        if len(toks) >= 6:
            for prev_id, prev_norm, prev_toks, _prev_src in seen_sigs:
                if abs(len(prev_toks) - len(toks)) > max(3, int(0.25 * len(toks))):
                    continue
                if prev_norm == norm or jaccard(toks, prev_toks) >= 0.88:
                    near_match_id = prev_id
                    break
        if near_match_id:
            dropped_near_dup += 1
            dropped_samples.append({
                "id": row["feedback_id"],
                "reason": f"near_duplicate_of_{near_match_id}",
                "text": combined[:100],
            })
            continue

        seen_exact.add(norm)
        if len(toks) >= 6:
            seen_sigs.append((row["feedback_id"], norm, toks, row["source"]))

        words = combined.split()
        is_low_info = norm in LOW_INFO_EXACT or len(words) <= 2
        if is_low_info:
            flagged_low_info += 1

        sd = row.get("source_detail") or ""
        m_sf = re.search(r"storefront=([a-z]{2})", sd)
        storefront = m_sf.group(1) if m_sf else ""
        lang = detect_language(combined)
        strict_geo, strict_ev = classify_geography_strict(combined)

        kept.append({
            "feedback_id": row["feedback_id"],
            "source": row["source"],
            "source_detail": sd,
            "storefront": storefront,
            "date": row.get("date") or "unknown",
            "collection_date": row.get("collection_date") or today,
            "title": title,
            "review_text_clean": text,
            "word_count": len(words),
            "rating": row.get("rating") or "",
            "app_version": row.get("app_version") or "",
            "country": strict_geo,
            "geography_evidence": strict_ev,
            "language": lang,
            "public_url": row.get("public_url") or "",
            "collection_method": row.get("collection_method") or "",
            "clean_status": "low_info_kept_for_rating_count" if is_low_info else "analytical_ready",
        })

    CLEAN_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CLEAN_OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CLEAN_COLUMNS)
        writer.writeheader()
        writer.writerows(kept)

    analytical_ready = sum(1 for r in kept if r["clean_status"] == "analytical_ready")
    by_source = Counter(r["source"] for r in kept)
    by_lang = Counter(r["language"] for r in kept)
    by_country = Counter(r["country"] for r in kept)

    input_label = str(input_path.relative_to(ROOT)) if input_path.is_relative_to(ROOT) else str(input_path)
    report = {
        "cleaned_at": today,
        "input_file": input_label,
        "input_mode": input_mode,
        "output_file": str(CLEAN_OUT.relative_to(ROOT)),
        "input_records": len(raw_rows),
        "output_unique_records": len(kept),
        "analytical_ready_records": analytical_ready,
        "low_info_flagged_kept": flagged_low_info,
        "removed": {
            "empty_or_symbols_only": dropped_empty,
            "spam_pattern": dropped_spam,
            "exact_normalized_duplicate": dropped_exact_dup,
            "near_duplicate_jaccard_088": dropped_near_dup,
            "total_removed": dropped_empty + dropped_spam + dropped_exact_dup + dropped_near_dup,
        },
        "pii_additional_redactions": pii_redacted_records,
        "by_source": dict(by_source),
        "by_language": dict(by_lang),
        "geography_rules_version": "2.0-strict",
        "by_country": dict(by_country),
        "dropped_samples": dropped_samples[:30],
    }
    REPORT_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"CLEANED: {len(raw_rows)} raw -> {len(kept)} unique ({analytical_ready} analytical-ready, {flagged_low_info} low-info flagged)")
    print(f"Removed: exact_dup={dropped_exact_dup}, near_dup={dropped_near_dup}, empty={dropped_empty}, spam={dropped_spam}")
    print(f"Languages: {dict(by_lang)}")
    print(f"Sources: {dict(by_source)}")
    if dropped_samples:
        print("Sample removed:")
        for s in dropped_samples[:10]:
            print(f"  - {s['id']} [{s['reason']}]: {s['text']}")


if __name__ == "__main__":
    main()
