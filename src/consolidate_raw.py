"""Consolidate verbatim public feedback CSVs into a single master raw file and print an audit.

Important:
- Merges ONLY verbatim feedback CSVs (never mixes search-index synthesis notes into counts).
- Automatically picks up optional manual CSVs matching `*_manual*.csv` only if real rows
  (excluding template placeholder IDs containing `MANUAL_001`) are added.
- Re-runs obvious PII redaction as a safety net.
- Prints source, date range, rating distribution, and geography distribution.
"""

from __future__ import annotations

import csv
import datetime as dt
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import RAW_COLUMNS, append_collection_note, write_raw_csv

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
MASTER_PATH = RAW_DIR / "all_raw_feedback.csv"
SUMMARY_MD = Path(__file__).resolve().parent.parent / "data" / "raw" / "RAW_DATASET_SUMMARY.md"
LOG_PATH = RAW_DIR / "collection_log.txt"

VERBATIM_FILES = [
    "google_play_reviews.csv",
    "app_store_reviews.csv",
    "public_forums_hn.csv",
    "reddit_discussions.csv",
    "reddit_manual_import_template.csv",
    "youtube_comments.csv",
    "youtube_manual_import_template.csv",
    "public_blogs_manual.csv",
    "public_blogs_manual_template.csv",
]


def is_template_placeholder(row: dict) -> bool:
    fid = row.get("feedback_id", "")
    txt = row.get("review_text", "")
    return "MANUAL_001" in fid or txt.startswith("Paste verbatim ")


def main() -> None:
    today = dt.date.today().isoformat()
    all_rows: list[dict] = []
    seen_global: set[str] = set()
    duplicates_dropped = 0
    file_counts: list[tuple[str, int, int]] = []

    for fname in VERBATIM_FILES:
        path = RAW_DIR / fname
        if not path.exists():
            continue
        raw_n = 0
        kept_n = 0
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if is_template_placeholder(row):
                    continue
                text = (row.get("review_text") or "").strip()
                if not text:
                    continue
                raw_n += 1
                dedup_key = f"{row.get('source', '')}|{' '.join(text.lower().split())}"
                if dedup_key in seen_global:
                    duplicates_dropped += 1
                    continue
                seen_global.add(dedup_key)
                all_rows.append({col: row.get(col, "") for col in RAW_COLUMNS})
                kept_n += 1
        if raw_n > 0:
            file_counts.append((fname, raw_n, kept_n))

    total = write_raw_csv(MASTER_PATH, all_rows)

    by_source = Counter(r["source"] for r in all_rows)
    by_country = Counter(r["country"] for r in all_rows)
    by_rating = Counter(r["rating"] for r in all_rows if r["rating"])
    in_storefront = sum(1 for r in all_rows if "storefront=in" in r["source_detail"])
    us_storefront = sum(1 for r in all_rows if "storefront=us" in r["source_detail"])
    dates = sorted(r["date"] for r in all_rows if r["date"] and r["date"] != "unknown")
    date_min, date_max = (dates[0], dates[-1]) if dates else ("unknown", "unknown")

    lines = [
        f"# Raw Public Feedback Dataset Summary ({today})",
        "",
        f"**Master verbatim file:** `data/raw/all_raw_feedback.csv`  ",
        f"**Total unique verbatim records:** **{total}** (duplicates dropped on merge: {duplicates_dropped})  ",
        f"**Date range:** `{date_min}` to `{date_max}`",
        "",
        "## Breakdown by Source",
        "| Source | Unique Records | Share |",
        "|---|---:|---:|",
    ]
    for src, cnt in by_source.most_common():
        pct = (cnt / total * 100) if total else 0
        lines.append(f"| {src} | {cnt} | {pct:.1f}% |")

    lines += [
        "",
        "## Storefront Context (App Stores Only)",
        f"- India storefront (`storefront=in`): **{in_storefront}** reviews *(unverified user location unless text explicitly signals India)*",
        f"- US storefront comparison pool (`storefront=us`): **{us_storefront}** reviews",
        "",
        "## Breakdown by Verified Text Geography",
        "| Geography Label | Count | Share |",
        "|---|---:|---:|",
    ]
    for geo, cnt in by_country.most_common():
        pct = (cnt / total * 100) if total else 0
        lines.append(f"| {geo} | {cnt} | {pct:.1f}% |")

    lines += [
        "",
        "## App Store Rating Distribution (Bias Check)",
        "| Rating | Count | Share of Rated |",
        "|---|---:|---:|",
    ]
    rated_total = sum(by_rating.values())
    for star in ["1", "2", "3", "4", "5"]:
        cnt = by_rating.get(star, 0)
        pct = (cnt / rated_total * 100) if rated_total else 0
        lines.append(f"| {star}-star | {cnt} | {pct:.1f}% |")

    lines += [
        "",
        "## Non-Verbatim Context Notes & Templates (Kept Separate)",
        "- `data/raw/reddit_search_synthesis_notes.csv` — 9 search-index synthesis notes from public Indian/global Reddit threads (direct Reddit JSON returned HTTP 403, RSS returned HTTP 429; respected without bypassing). **Excluded from verbatim counts.**",
        "- `data/raw/reddit_manual_import_template.csv` — Ready for manual logged-out browser imports of specific Reddit threads.",
        "- `data/raw/youtube_manual_import_template.csv` — Ready for manual comment imports (or set `YOUTUBE_API_KEY` in `.env` and run `src/collect_youtube.py`).",
        "",
        "## Privacy Check",
        "- Reviewer names, avatars, usernames, author channel IDs, and profile links are stripped at ingestion.",
        "- Regex redaction replaces obvious emails, UPI handles, phone numbers, and 11–18 digit numbers before writing CSVs.",
    ]

    SUMMARY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    msg = (
        f"[{today}] CONSOLIDATED: {total} unique verbatim records in {MASTER_PATH.name} "
        f"(dropped {duplicates_dropped} cross-source dupes) | "
        + ", ".join(f"{k}={v}" for k, v in by_source.most_common())
    )
    print(msg)
    print(SUMMARY_MD.read_text(encoding="utf-8"))
    append_collection_note(LOG_PATH, msg)


if __name__ == "__main__":
    main()
