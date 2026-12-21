"""Collect public Hacker News discussions mentioning Splitwise via official Algolia HN Search API.

Endpoint (official, free, public, unauthenticated):
  https://hn.algolia.com/api/v1/search?query=splitwise&tags=comment

Privacy & rigor:
- Strips `author` username completely.
- Preserves exact HTML-unescaped text, date, and public HN URL.
- Marks `country='India'` ONLY when text explicitly mentions India signals.
- Serves primarily as a global/power-user comparison pool alongside India-specific sources.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import append_collection_note, write_raw_csv

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "public_forums_hn.csv"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

INDIA_SIGNAL_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|goa)\b|₹)",
    re.IGNORECASE,
)
GLOBAL_SIGNAL_RE = re.compile(
    r"(?:\b(?:usd|eur|gbp|venmo|zelle|cash\s?app|revolut|paypal|monzo|uk|usa|us|canada|australia|europe|dollars?|euros?|pounds?)\b|[$£€])",
    re.IGNORECASE,
)
SETTLEMENT_CONTEXT_RE = re.compile(
    r"(settle|owe|simplify|debt|balance|split|pay|expense|group|trip|roommate|flatmate|"
    r"friend|couple|partner|partial|record|cash|receipt|bill|trust|confus|awkward|forget|remind)",
    re.IGNORECASE,
)


def clean_hn_html(raw: str) -> str:
    if not raw:
        return ""
    text = raw.replace("<p>", " ").replace("<br>", " ")
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return " ".join(text.split()).strip()


def infer_geo(text: str) -> tuple[str, str]:
    in_m = INDIA_SIGNAL_RE.search(text or "")
    gl_m = GLOBAL_SIGNAL_RE.search(text or "")
    if in_m:
        return "India", f"Explicit India signal ('{in_m.group(0)}')"
    if gl_m:
        return "Global/other", f"Explicit non-India signal ('{gl_m.group(0)}')"
    return "Unknown", "Public Hacker News comment (no explicit geo signal)"


def main() -> None:
    today = dt.date.today().isoformat()
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()
    rows: list[dict] = []

    for page in range(0, 4):
        print(f"Fetching HN comments for q='splitwise' (page {page})...")
        resp = requests.get(
            "https://hn.algolia.com/api/v1/search_by_date",
            params={"query": "splitwise", "tags": "comment", "hitsPerPage": 100, "page": page},
            timeout=20,
            headers={"User-Agent": "SplitwiseDiscoveryResearch/1.0"},
        )
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        print(f"  -> {len(hits)} hits")
        if not hits:
            break
        for h in hits:
            oid = str(h.get("objectID") or "")
            if not oid or oid in seen_ids:
                continue
            seen_ids.add(oid)
            text = clean_hn_html(h.get("comment_text") or "")
            if len(text) < 40:
                continue
            if "splitwise" not in text.lower() and "splitwise" not in (h.get("story_title") or "").lower():
                continue
            if not SETTLEMENT_CONTEXT_RE.search(text):
                continue
            dk = text.lower()[:200]
            if dk in seen_texts:
                continue
            seen_texts.add(dk)

            created_at = (h.get("created_at") or "")[:10] or "unknown"
            story_title = (h.get("story_title") or "").strip()
            geo, geo_ev = infer_geo(text)

            rows.append(
                {
                    "feedback_id": f"HN{len(rows) + 1:04d}",
                    "source": "Public Forum (Hacker News)",
                    "source_detail": f"story={story_title[:80]}",
                    "date": created_at,
                    "collection_date": today,
                    "title": "",
                    "review_text": text,
                    "rating": "",
                    "app_version": "",
                    "country": geo,
                    "geography_evidence": geo_ev,
                    "language": "en",
                    "public_url": f"https://news.ycombinator.com/item?id={oid}",
                    "collection_method": "hn_algolia_public_api",
                }
            )
        time.sleep(0.5)

    written = write_raw_csv(OUT_PATH, rows)
    in_n = sum(1 for r in rows if r["country"] == "India")
    gl_n = sum(1 for r in rows if r["country"] == "Global/other")
    un_n = sum(1 for r in rows if r["country"] == "Unknown")
    msg = (
        f"[{today}] Hacker News (Public Forum): {written} unique comments saved to {OUT_PATH.name} | "
        f"India: {in_n}, Global/other: {gl_n}, Unknown: {un_n}"
    )
    print(msg)
    append_collection_note(LOG_PATH, msg)


if __name__ == "__main__":
    main()
