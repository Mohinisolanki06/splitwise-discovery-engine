"""Collect public Apple App Store reviews for Splitwise via Apple's public RSS JSON feed.

Feed endpoint (official, public, unauthenticated):
  https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id=458023433/sortby={sort}/json

Privacy & rigor:
- Strips author name/URI completely.
- Applies obvious PII redaction before writing CSV.
- Marks `country='India'` ONLY when text contains explicit India signals; storefront alone
  is recorded in `source_detail` and `geography_evidence`.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import append_collection_note, write_raw_csv

APP_ID = "458023433"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "app_store_reviews.csv"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

INDIA_SIGNAL_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|cred|neft|imps|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|gurugram|"
    r"goa|jaipur|ahmedabad|kochi|chandigarh|indore|lucknow|lakhs?|crores?)\b|₹)",
    re.IGNORECASE,
)
GLOBAL_SIGNAL_RE = re.compile(
    r"(?:\b(?:usd|eur|gbp|venmo|zelle|cash\s?app|revolut|paypal|monzo|uk|usa|canada|australia|"
    r"europe|dollars?|pounds?|euros?|london|new\s?york|toronto|sydney)\b|[$£€])",
    re.IGNORECASE,
)


def infer_geography(text: str, storefront: str) -> tuple[str, str]:
    in_match = INDIA_SIGNAL_RE.search(text or "")
    gl_match = GLOBAL_SIGNAL_RE.search(text or "")
    if in_match:
        return (
            "India",
            f"Explicit India signal ('{in_match.group(0)}'); App Store storefront={storefront}",
        )
    if gl_match and storefront != "in":
        return (
            "Global/other",
            f"Explicit non-India signal ('{gl_match.group(0)}'); App Store storefront={storefront}",
        )
    return (
        "Unknown",
        f"App Store storefront={storefront} (unverified user location; no explicit geo signal in text)",
    )


def fetch_page(country: str, sortby: str, page: int) -> list[dict]:
    url = (
        f"https://itunes.apple.com/{country}/rss/customerreviews/"
        f"page={page}/id={APP_ID}/sortby={sortby}/json"
    )
    resp = requests.get(url, timeout=20, headers={"User-Agent": "SplitwiseDiscoveryResearch/1.0"})
    if resp.status_code != 200:
        print(f"  [warn] HTTP {resp.status_code} for {country}/{sortby}/page={page}")
        return []
    data = resp.json()
    entries = data.get("feed", {}).get("entry", [])
    if isinstance(entries, dict):
        entries = [entries]
    # Apple's feed sometimes includes the app metadata as the first entry (no im:rating).
    return [e for e in entries if "im:rating" in e]


def main() -> None:
    today = dt.date.today().isoformat()
    seen: set[str] = set()
    rows: list[dict] = []

    plans = [
        ("in", "mostrecent", 6),
        ("in", "mosthelpful", 3),
        ("us", "mostrecent", 2),
    ]

    for country, sortby, max_pages in plans:
        for page in range(1, max_pages + 1):
            print(f"Fetching App Store ({country}, {sortby}, page {page})...")
            entries = fetch_page(country, sortby, page)
            if not entries:
                print("  -> no more entries, stopping this feed.")
                break
            added = 0
            for e in entries:
                title = (e.get("title", {}).get("label") or "").strip()
                body = (e.get("content", {}).get("label") or "").strip()
                if not body and not title:
                    continue
                dedup_key = f"{country}|{' '.join((title + ' ' + body).lower().split())}"
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)

                updated = e.get("updated", {}).get("label") or ""
                date_str = updated[:10] if len(updated) >= 10 else "unknown"
                rating = e.get("im:rating", {}).get("label") or ""
                app_version = e.get("im:version", {}).get("label") or ""
                link = f"https://apps.apple.com/{country}/app/splitwise/id{APP_ID}?see-all=reviews"

                combined_text = f"{title} {body}".strip()
                geo_label, geo_ev = infer_geography(combined_text, country)

                # Intentionally exclude author name and author uri.
                rows.append(
                    {
                        "feedback_id": f"AS{len(rows) + 1:04d}",
                        "source": "Apple App Store",
                        "source_detail": f"storefront={country}; sort={sortby}",
                        "date": date_str,
                        "collection_date": today,
                        "title": title,
                        "review_text": body,
                        "rating": rating,
                        "app_version": app_version,
                        "country": geo_label,
                        "geography_evidence": geo_ev,
                        "language": "en",
                        "public_url": link,
                        "collection_method": "public_rss_feed",
                    }
                )
                added += 1
            print(f"  -> {len(entries)} fetched, {added} new unique")
            time.sleep(0.6)

    written = write_raw_csv(OUT_PATH, rows)
    india_count = sum(1 for r in rows if r["country"] == "India")
    global_count = sum(1 for r in rows if r["country"] == "Global/other")
    unknown_count = sum(1 for r in rows if r["country"] == "Unknown")
    in_store_count = sum(1 for r in rows if "storefront=in" in r["source_detail"])

    summary = (
        f"[{today}] Apple App Store: {written} unique reviews saved to {OUT_PATH.name} | "
        f"storefront=in: {in_store_count} | geo_confirmed_India: {india_count}, "
        f"Global/other: {global_count}, Unknown: {unknown_count}"
    )
    print(summary)
    append_collection_note(LOG_PATH, summary)

    for stars in ["1", "2", "3", "4", "5"]:
        n = sum(1 for r in rows if r["rating"] == stars)
        print(f"  {stars}-star: {n}")


if __name__ == "__main__":
    main()
